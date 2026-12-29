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


async def _infra_ok() -> dict[str, Any]:
    return {"ok": True}


async def _fake_state_store() -> StateStore:
    return StateStore()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_phase01_double_terminalization_attempt_emits_session_ended_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    events: list[dict[str, Any]] = []

    async def _capture_emit(event_type: Any, payload: dict[str, Any]) -> str:
        events.append({"event_type": str(getattr(event_type, "value", event_type)), "payload": dict(payload)})
        return "evt-id"

    monkeypatch.setenv("ARIA_QA_FORCE_DOUBLE_TERMINAL_EMIT", "1")
    monkeypatch.delenv("ARIA_QA_FORCE_TERMINAL_EMIT_RACE", raising=False)
    monkeypatch.setattr("aria.core.resilience.preflight.ensure_infrastructure_ready", _infra_ok)
    monkeypatch.setattr("aria.adapters.redis.state_store.get_state_store", _fake_state_store)
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", _capture_emit)
    monkeypatch.setattr("aria.core.llm.get_llm_client", lambda: _FakeLLM())

    brain = Brain()
    result = await brain.run(
        goal="فقط یک کلمه بگو: READY_PHASE1",
        domain="generic",
        session_id="phase1-adversarial-double",
        user_id="phase1",
    )

    ended = [item for item in events if item["event_type"] == "session.ended"]
    assistant = [item for item in events if item["event_type"] == "assistant.message"]
    assert result["task_status"] == TaskStatus.COMPLETED
    assert len(ended) == 1
    assert len(assistant) == 1
    assert events[-1]["event_type"] == "session.ended"


@pytest.mark.integration
@pytest.mark.asyncio
async def test_phase01_race_like_terminal_emit_attempt_emits_session_ended_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    events: list[dict[str, Any]] = []

    async def _capture_emit(event_type: Any, payload: dict[str, Any]) -> str:
        events.append({"event_type": str(getattr(event_type, "value", event_type)), "payload": dict(payload)})
        return "evt-id"

    monkeypatch.setenv("ARIA_QA_FORCE_TERMINAL_EMIT_RACE", "1")
    monkeypatch.delenv("ARIA_QA_FORCE_DOUBLE_TERMINAL_EMIT", raising=False)
    monkeypatch.setattr("aria.core.resilience.preflight.ensure_infrastructure_ready", _infra_ok)
    monkeypatch.setattr("aria.adapters.redis.state_store.get_state_store", _fake_state_store)
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", _capture_emit)
    monkeypatch.setattr("aria.core.llm.get_llm_client", lambda: _FakeLLM())

    brain = Brain()
    result = await brain.run(
        goal="فقط یک کلمه بگو: READY_PHASE1",
        domain="generic",
        session_id="phase1-adversarial-race",
        user_id="phase1",
    )

    ended = [item for item in events if item["event_type"] == "session.ended"]
    assistant = [item for item in events if item["event_type"] == "assistant.message"]
    assert result["task_status"] == TaskStatus.COMPLETED
    assert len(ended) == 1
    assert len(assistant) == 1
    assert events[-1]["event_type"] == "session.ended"

