from __future__ import annotations

from typing import Any

import pytest

from aria.adapters.redis.state_store import StateStore
from aria.core.brain.graph import Brain
from aria.core.brain.state import TaskStatus
from aria.core.llm.base import LLMResponse


class _FakeLLM:
    async def generate(self, messages: list[Any], role: Any = None, **kwargs: Any) -> LLMResponse:  # noqa: ANN401
        _ = messages
        _ = role
        _ = kwargs
        return LLMResponse(content="READY_PHASE1", model="phase1-fake", tokens_used=1, finish_reason="stop")


class _FailingGraph:
    async def astream(self, *_args: Any, **_kwargs: Any):  # noqa: ANN401
        raise RuntimeError("phase1_forced_error")
        yield  # pragma: no cover


@pytest.mark.integration
@pytest.mark.asyncio
async def test_phase01_respond_only_invariants(monkeypatch: pytest.MonkeyPatch) -> None:
    events: list[dict[str, Any]] = []

    async def _capture_emit(event_type: Any, payload: dict[str, Any]) -> str:
        events.append({"event_type": str(getattr(event_type, "value", event_type)), "payload": dict(payload)})
        return "evt-id"

    async def _infra_ok() -> dict[str, Any]:
        return {"ok": True}

    async def _fake_state_store() -> StateStore:
        return StateStore()

    monkeypatch.setattr("aria.core.resilience.preflight.ensure_infrastructure_ready", _infra_ok)
    monkeypatch.setattr("aria.adapters.redis.state_store.get_state_store", _fake_state_store)
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", _capture_emit)
    monkeypatch.setattr("aria.core.llm.get_llm_client", lambda: _FakeLLM())

    brain = Brain()
    result = await brain.run(
        goal="فقط یک کلمه بگو: READY_PHASE1",
        domain="generic",
        session_id="phase1-int-respond",
        user_id="phase1",
    )

    started = [item for item in events if item["event_type"] == "session.started"]
    assistant_messages = [item for item in events if item["event_type"] == "assistant.message"]
    ended = [item for item in events if item["event_type"] == "session.ended"]
    assert len(started) == 1
    assert len(assistant_messages) >= 1
    assert len(ended) == 1
    assert ended[0]["payload"]["status"] == TaskStatus.COMPLETED
    assert str(ended[0]["payload"].get("last_response") or "").strip() != ""
    assert events.index(assistant_messages[-1]) < events.index(ended[0])
    assert events[-1]["event_type"] == "session.ended"
    assert result["task_status"] == TaskStatus.COMPLETED


@pytest.mark.integration
@pytest.mark.asyncio
async def test_phase01_execution_error_invariants(monkeypatch: pytest.MonkeyPatch) -> None:
    events: list[dict[str, Any]] = []

    async def _capture_emit(event_type: Any, payload: dict[str, Any]) -> str:
        events.append({"event_type": str(getattr(event_type, "value", event_type)), "payload": dict(payload)})
        return "evt-id"

    async def _infra_ok() -> dict[str, Any]:
        return {"ok": True}

    async def _fake_state_store() -> StateStore:
        return StateStore()

    monkeypatch.setattr("aria.core.resilience.preflight.ensure_infrastructure_ready", _infra_ok)
    monkeypatch.setattr("aria.adapters.redis.state_store.get_state_store", _fake_state_store)
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", _capture_emit)

    brain = Brain()
    brain.graph = _FailingGraph()  # type: ignore[assignment]
    result = await brain.run(
        goal="force execution failure",
        domain="job_apply",
        session_id="phase1-int-failure",
        user_id="phase1",
    )

    started = [item for item in events if item["event_type"] == "session.started"]
    ended = [item for item in events if item["event_type"] == "session.ended"]
    assert len(started) == 1
    assert len(ended) == 1
    assert ended[0]["payload"]["status"] == TaskStatus.FAILED
    assert events[-1]["event_type"] == "session.ended"
    assert result["task_status"] == TaskStatus.FAILED
