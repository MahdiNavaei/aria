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
async def test_consumer_rebalance_duplicate_after_commit_boundary_dedupes_side_effect(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Simulate rebalance/restart duplicate delivery and verify side-effect executes once."""
    store = InMemoryStateStore()

    async def _store() -> InMemoryStateStore:
        return store

    fake_bus = _FakeBus()

    async def _bus() -> _FakeBus:
        return fake_bus

    monkeypatch.setattr(idmp_module, "get_state_store", _store)
    monkeypatch.setattr(dlq_module, "get_state_store", _store)
    monkeypatch.setattr("aria.adapters.kafka.consumer.get_event_bus", _bus)
    _breakers.clear()

    side_effect_counter = {"count": 0}

    async def _handler(_event: EventEnvelope) -> None:
        side_effect_counter["count"] += 1

    consumer_a = EventConsumer(topics=["hand.execution.v1"], handler=_handler, group_id="cg-rebalance", max_retries=2)
    consumer_b = EventConsumer(topics=["hand.execution.v1"], handler=_handler, group_id="cg-rebalance", max_retries=2)

    event = EventEnvelope(
        event_type=EventType.HAND_EXECUTION_STARTED,
        session_id="sess-rebalance",
        trace_id="trace-rebalance",
        run_id="run-rebalance",
        step_id="step-rebalance",
        payload={"action_id": "act-rebalance", "capability_id": "web.click"},
        metadata={"tenant_id": "tenant-rebalance"},
    )

    # Worker A handles the message before rebalance.
    await consumer_a._handle_message(event)
    # Rebalance/restart: worker B receives the same message again.
    await consumer_b._handle_message(event.model_copy(deep=True))

    assert side_effect_counter["count"] == 1
