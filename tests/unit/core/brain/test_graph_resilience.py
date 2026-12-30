from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from aria.adapters.redis.state_store import StateStore
from aria.core.brain.graph import (
    Brain,
    _guarded_after_reasoner,
    _guarded_should_continue,
    should_continue,
)
from aria.core.brain.state import TaskStatus
from aria.core.resilience.checkpoint import get_checkpoint_manager
from aria.models.events.envelope import EventType

pytestmark = pytest.mark.usefixtures("isolated_checkpoint_home")


class _FailingGraph:
    async def astream(self, *_args, **_kwargs):  # noqa: ANN002, ANN003
        raise RuntimeError("boom")
        yield  # pragma: no cover


@pytest.mark.asyncio
async def test_brain_run_returns_failed_state_on_unhandled_exception(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    brain = Brain()
    brain.graph = _FailingGraph()  # type: ignore[assignment]
    emitted: list[tuple[str, dict[str, Any]]] = []

    async def _infra_ok() -> dict[str, Any]:
        return {"ok": True}

    async def _fake_state_store() -> StateStore:
        return StateStore()

    async def _capture_emit(event_type: Any, payload: dict[str, Any]) -> None:
        emitted.append((getattr(event_type, "value", str(event_type)), dict(payload)))

    monkeypatch.setattr("aria.core.resilience.preflight.ensure_infrastructure_ready", _infra_ok)
    monkeypatch.setattr("aria.adapters.redis.state_store.get_state_store", _fake_state_store)
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", _capture_emit)

    result = await brain.run(
        goal="test",
        domain="job_apply",
        session_id="session-1",
        user_id="default",
    )

    assert result["task_status"] == TaskStatus.FAILED
    assert "boom" in (result.get("error") or "")
    started = [payload for event, payload in emitted if event == EventType.SESSION_STARTED.value]
    ended = [payload for event, payload in emitted if event == EventType.SESSION_ENDED.value]
    assert started, "SESSION_STARTED must be emitted before graph execution"
    assert ended, "SESSION_ENDED must be emitted on unhandled failure path"
    assert ended[-1].get("status") == TaskStatus.FAILED


@pytest.mark.asyncio
async def test_state_store_requirement_failure_emits_session_ended(monkeypatch: pytest.MonkeyPatch) -> None:
    """State-store preflight failures must still emit terminal SESSION_ENDED."""
    emitted: list[tuple[str, dict[str, Any]]] = []

    async def _infra_ok() -> dict[str, Any]:
        return {"ok": True}

    async def _broken_state_store() -> StateStore:
        raise RuntimeError("redis unavailable")

    async def _capture_emit(event_type: Any, payload: dict[str, Any]) -> None:
        emitted.append((getattr(event_type, "value", str(event_type)), dict(payload)))

    monkeypatch.setattr("aria.core.resilience.preflight.ensure_infrastructure_ready", _infra_ok)
    monkeypatch.setattr("aria.adapters.redis.state_store.get_state_store", _broken_state_store)
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", _capture_emit)

    brain = Brain()
    result = await brain.run(
        goal="test",
        domain="job_apply",
        session_id="session-infra-fail",
        user_id="default",
    )

    assert result["task_status"] == TaskStatus.FAILED
    assert result.get("error") == "infrastructure_failure"
    ended = [payload for event, payload in emitted if event == EventType.SESSION_ENDED.value]
    assert ended, "SESSION_ENDED must be emitted on infra failure path"
    assert len(ended) == 1, "SESSION_ENDED must be emitted exactly once"
    assert ended[-1].get("status") == TaskStatus.FAILED
    assert ended[-1].get("error_code") == "infrastructure_failure"


@pytest.mark.asyncio
async def test_infrastructure_preflight_failure_short_circuits_graph(monkeypatch: pytest.MonkeyPatch) -> None:
    """Infra preflight failure must stop before SESSION_STARTED and emit one terminal event."""
    emitted: list[tuple[str, dict[str, Any]]] = []

    async def _infra_fail() -> dict[str, Any]:
        return {"ok": False, "redis": "down"}

    async def _capture_emit(event_type: Any, payload: dict[str, Any]) -> None:
        emitted.append((getattr(event_type, "value", str(event_type)), dict(payload)))

    monkeypatch.setattr("aria.core.resilience.preflight.ensure_infrastructure_ready", _infra_fail)
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", _capture_emit)

    brain = Brain()
    result = await brain.run(
        goal="test",
        domain="job_apply",
        session_id="session-preflight-fail",
        user_id="default",
    )

    assert result["task_status"] == TaskStatus.FAILED
    assert result.get("error_code") == "infrastructure_failure"
    started = [payload for event, payload in emitted if event == EventType.SESSION_STARTED.value]
    ended = [payload for event, payload in emitted if event == EventType.SESSION_ENDED.value]
    assert not started, "SESSION_STARTED must not be emitted when infra preflight fails"
    assert len(ended) == 1, "SESSION_ENDED must be emitted exactly once"
    assert ended[0].get("status") == TaskStatus.FAILED


def test_guarded_should_continue_falls_back_for_unknown_route() -> None:
    state = {
        "task_status": TaskStatus.EXECUTING,
        "plan": object(),
        "current_observation": {"elements": []},
        "execution_history": [],
    }
    route = _guarded_should_continue(
        state,  # type: ignore[arg-type]
        allowed={"planner", "observer"},
        fallback="planner",
    )
    assert route == "planner"


def test_guarded_after_reasoner_falls_back_for_unknown_route() -> None:
    state = {
        "task_status": "reasoner",
        "plan": object(),
    }
    route = _guarded_after_reasoner(
        state,  # type: ignore[arg-type]
        allowed={"executor", "planner"},
        fallback="executor",
    )
    assert route == "executor"


def test_should_continue_routes_directly_to_executor_on_resume_directive() -> None:
    class _Plan:
        is_complete = False

    state = {
        "task_status": TaskStatus.EXECUTING,
        "automation_mode": False,
        "hitl_request": None,
        "plan": _Plan(),
        "current_observation": {"state": "ready"},
        "resume_directive": {"target": "executor", "step_id": "s1", "capability": "web.navigate"},
    }
    assert should_continue(state) == "executor"


@pytest.mark.asyncio
async def test_respond_only_reaches_session_ended(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Respond-only path must emit SESSION_ENDED and return completed status."""
    from aria.adapters.redis.state_store import StateStore
    from aria.core.llm.base import LLMResponse

    observed_events: list[str] = []
    session_ended_payload: dict[str, Any] = {}
    assistant_payload: dict[str, Any] = {}

    async def _capturing_emit(event_type: Any, payload: dict[str, Any]) -> None:
        nonlocal assistant_payload, session_ended_payload
        value = getattr(event_type, "value", event_type)
        observed_events.append(str(value))
        if value == EventType.ASSISTANT_MESSAGE.value:
            assistant_payload = dict(payload)
        if value == EventType.SESSION_ENDED.value:
            session_ended_payload = dict(payload)

    class _FakeLLM:
        async def generate(self, messages: list, role=None, **kwargs):  # noqa: ANN001, ANN002
            _ = messages
            _ = role
            _ = kwargs
            return LLMResponse(content="آماده", model="fake", tokens_used=1, finish_reason="stop")

    async def _infra_ok() -> dict[str, Any]:
        return {"ok": True}

    async def _fake_state_store() -> StateStore:
        return StateStore()

    monkeypatch.setattr("aria.core.resilience.preflight.ensure_infrastructure_ready", _infra_ok)
    monkeypatch.setattr("aria.adapters.redis.state_store.get_state_store", _fake_state_store)
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", _capturing_emit)
    monkeypatch.setattr("aria.core.llm.get_llm_client", lambda: _FakeLLM())

    brain = Brain()
    result = await brain.run(
        goal="سلام. فقط یک کلمه بگو: آماده",
        domain="generic",
        session_id="sess-respond-only",
        user_id="user-1",
    )

    assert result["task_status"] == TaskStatus.COMPLETED
    assert EventType.SESSION_STARTED.value in observed_events
    assert EventType.ASSISTANT_MESSAGE.value in observed_events
    assert EventType.SESSION_ENDED.value in observed_events
    assert observed_events.index(EventType.SESSION_STARTED.value) < observed_events.index(EventType.ASSISTANT_MESSAGE.value)
    assert observed_events.index(EventType.ASSISTANT_MESSAGE.value) < observed_events.index(EventType.SESSION_ENDED.value)
    assert session_ended_payload.get("status") == TaskStatus.COMPLETED
    assert "last_response" in session_ended_payload, "SESSION_ENDED must include last_response"
    assert session_ended_payload.get("last_response") == "آماده", (
        "last_response must match assistant reply"
    )
    assert assistant_payload.get("message") == "آماده"


@pytest.mark.asyncio
async def test_session_ended_includes_last_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """SESSION_ENDED payload must include last_response for respond-only flow."""
    from aria.adapters.redis.state_store import StateStore
    from aria.core.llm.base import LLMResponse

    captured_payload: dict[str, Any] = {}

    async def _capture_emit(event_type: Any, payload: dict[str, Any]) -> None:
        if getattr(event_type, "value", event_type) == EventType.SESSION_ENDED.value:
            captured_payload.update(payload)

    async def _infra_ok() -> dict[str, Any]:
        return {"ok": True}

    async def _fake_state_store() -> StateStore:
        return StateStore()

    class _FakeLLM:
        async def generate(self, messages: list, role=None, **kwargs):  # noqa: ANN001, ANN002
            return LLMResponse(content="آماده", model="fake", tokens_used=1, finish_reason="stop")

    monkeypatch.setattr("aria.core.resilience.preflight.ensure_infrastructure_ready", _infra_ok)
    monkeypatch.setattr("aria.adapters.redis.state_store.get_state_store", _fake_state_store)
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", _capture_emit)
    monkeypatch.setattr("aria.core.llm.get_llm_client", lambda: _FakeLLM())

    brain = Brain()
    await brain.run(
        goal="سلام. فقط یک کلمه بگو: آماده",
        domain="generic",
        session_id="sess-payload-test",
        user_id="user-1",
    )

    assert "last_response" in captured_payload, "SESSION_ENDED must include last_response"
    assert captured_payload["last_response"] == "آماده", "last_response must match assistant reply"


@pytest.mark.asyncio
async def test_memory_cleanup_happens_after_session_ended(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Run-memory cleanup must happen after terminal SESSION_ENDED emit."""
    from aria.adapters.redis.state_store import StateStore
    from aria.core.llm.base import LLMResponse

    sequence: list[str] = []

    async def _capture_emit(event_type: Any, _payload: dict[str, Any]) -> None:
        value = getattr(event_type, "value", event_type)
        if value in {EventType.SESSION_STARTED.value, EventType.SESSION_ENDED.value}:
            sequence.append(f"event:{value}")

    async def _infra_ok() -> dict[str, Any]:
        return {"ok": True}

    async def _fake_state_store() -> StateStore:
        return StateStore()

    class _FakeLLM:
        async def generate(self, messages: list, role=None, **kwargs):  # noqa: ANN001, ANN002
            _ = messages
            _ = role
            _ = kwargs
            return LLMResponse(content="آماده", model="fake", tokens_used=1, finish_reason="stop")

    class _FakeMemoryManager:
        def __init__(self, **_kwargs) -> None:  # noqa: ANN003
            return

        async def clear_run_memory(self) -> None:
            sequence.append("memory:clear_run_memory")

    monkeypatch.setattr("aria.core.resilience.preflight.ensure_infrastructure_ready", _infra_ok)
    monkeypatch.setattr("aria.adapters.redis.state_store.get_state_store", _fake_state_store)
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", _capture_emit)
    monkeypatch.setattr("aria.core.llm.get_llm_client", lambda: _FakeLLM())
    monkeypatch.setattr("aria.core.memory.MemoryManager", _FakeMemoryManager)

    brain = Brain()
    result = await brain.run(
        goal="سلام. فقط یک کلمه بگو: آماده",
        domain="generic",
        session_id="sess-memory-order",
        user_id="user-1",
    )

    assert result["task_status"] == TaskStatus.COMPLETED
    assert "event:session.ended" in sequence
    assert "memory:clear_run_memory" in sequence
    assert sequence.index("event:session.ended") < sequence.index("memory:clear_run_memory")


def test_terminal_event_response_redacts_pii_and_internal_evidence() -> None:
    from aria.core.brain.graph import _terminal_event_response
    from aria.core.events.validator import EventValidator

    path = "/tmp/evidence/run-1798588148/manifest.json"
    text = f"Title: QA\nEvidence: {path}\nEmail: qa@example.com\nCall 09123456789\nKey sk-1234567890abcdefghijklmnopqrstuvwxyz"
    state = {"last_response": text, "demo_result": {"evidence": path}}
    safe = _terminal_event_response(state)  # type: ignore[arg-type]
    assert "Title: QA" in safe and "evidence available in task result" in safe
    assert path not in safe and "qa@example.com" not in safe and "09123456789" not in safe
    assert "sk-1234567890abcdefghijklmnopqrstuvwxyz" not in safe
    assert EventValidator().check_pii_exclusion({"message": safe})[0]
    assert state["last_response"] == text


def test_checkpoints_are_isolated_from_real_home(isolated_checkpoint_home: Path) -> None:
    manager = get_checkpoint_manager()
    checkpoint = manager.save({"fixture": True})
    actual = isolated_checkpoint_home / ".aria" / "checkpoints" / f"{checkpoint.checkpoint_id}.json"
    assert Path.home() == isolated_checkpoint_home
    assert actual.is_file()
    assert manager.load_latest() == checkpoint
