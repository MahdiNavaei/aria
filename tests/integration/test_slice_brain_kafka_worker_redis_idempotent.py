from __future__ import annotations

import pytest

import aria.core.reliability.dlq_router as dlq_module
import aria.core.reliability.idempotency as idmp_module
from aria.adapters.kafka.consumer import EventConsumer
from aria.adapters.redis.state_store import InMemoryStateStore
from aria.models.events import EventEnvelope, EventType


@pytest.mark.integration
@pytest.mark.asyncio
async def test_slice_brain_kafka_worker_redis_idempotent(monkeypatch: pytest.MonkeyPatch) -> None:
    store = InMemoryStateStore()

    async def _store() -> InMemoryStateStore:
        return store

    monkeypatch.setattr(idmp_module, "get_state_store", _store)
    monkeypatch.setattr(dlq_module, "get_state_store", _store)

    side_effect_counter = {"count": 0}

    async def _handler(_event: EventEnvelope) -> None:
        side_effect_counter["count"] += 1

    consumer = EventConsumer(
        topics=["hand.execution.v1"],
        handler=_handler,
        max_retries=3,
    )

    event = EventEnvelope(
        event_type=EventType.HAND_EXECUTION_STARTED,
        session_id="sess-idmp",
        trace_id="trace-idmp",
        run_id="run-idmp",
        step_id="step-1",
        event_key="evt-key-1",
        payload={"action_id": "click-1", "capability_id": "web.click"},
        metadata={"tenant_id": "tenant-1", "user_id": "u-1"},
    )

    # Duplicate delivery simulation (at-least-once).
    await consumer._handle_message(event)
    await consumer._handle_message(event)
    assert side_effect_counter["count"] == 1

