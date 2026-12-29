from __future__ import annotations

import pytest

import aria.core.reliability.dlq_router as dlq_module
import aria.core.reliability.idempotency as idmp_module
from aria.adapters.kafka.consumer import EventConsumer
from aria.adapters.redis.state_store import InMemoryStateStore
from aria.core.resilience.circuit_breaker import _breakers
from aria.models.events import EventEnvelope, EventType


class _FakeBus:
    def __init__(self) -> None:
        self.published: list[tuple[str, EventEnvelope]] = []

    async def publish_to_topic(self, topic: str, event: EventEnvelope) -> None:
        self.published.append((topic, event))


@pytest.mark.integration
@pytest.mark.asyncio
async def test_slice_dlq_replay_no_double_effect(monkeypatch: pytest.MonkeyPatch) -> None:
    _breakers.clear()
    store = InMemoryStateStore()
    fake_bus = _FakeBus()

    async def _store() -> InMemoryStateStore:
        return store

    async def _bus() -> _FakeBus:
        return fake_bus

    monkeypatch.setattr(idmp_module, "get_state_store", _store)
    monkeypatch.setattr(dlq_module, "get_state_store", _store)
    monkeypatch.setattr("aria.adapters.kafka.consumer.get_event_bus", _bus)

    state = {"should_fail": True, "effects": 0}

    async def _handler(event: EventEnvelope) -> None:
        if state["should_fail"]:
            raise RuntimeError("temporary downstream failure")
        state["effects"] += 1

    consumer = EventConsumer(
        topics=["hand.execution.v1"],
        handler=_handler,
        max_retries=2,
    )
    event = EventEnvelope(
        event_type=EventType.HAND_EXECUTION_STARTED,
        session_id="sess-dlq",
        trace_id="trace-dlq",
        run_id="run-dlq",
        step_id="step-dlq",
        payload={"action_id": "apply-1", "capability_id": "web.click"},
        metadata={"tenant_id": "tenant-1"},
    )

    await consumer._handle_message(event)
    assert len(fake_bus.published) == 1

    dlq_event = fake_bus.published[0][1]
    original_payload = dlq_event.payload["original_event"]
    replay_event = EventEnvelope.model_validate(original_payload)

    state["should_fail"] = False
    await consumer._handle_message(replay_event)
    await consumer._handle_message(replay_event)
    assert state["effects"] == 1
