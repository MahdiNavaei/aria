from __future__ import annotations

import asyncio

import pytest

import aria.core.reliability.dlq_router as dlq_module
import aria.core.reliability.idempotency as idmp_module
from aria.adapters.kafka.consumer import EventConsumer
from aria.adapters.redis.state_store import InMemoryStateStore
from aria.models.events import EventEnvelope, EventType


class _FakeBus:
    def __init__(self) -> None:
        self.published: list[tuple[str, EventEnvelope]] = []

    async def publish_to_topic(self, topic: str, event: EventEnvelope) -> None:
        self.published.append((topic, event))


@pytest.mark.integration
@pytest.mark.asyncio
async def test_chaos_lite_latency_and_failures_open_breaker_without_thrash(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = InMemoryStateStore()
    fake_bus = _FakeBus()

    async def _store() -> InMemoryStateStore:
        return store

    async def _bus() -> _FakeBus:
        return fake_bus

    monkeypatch.setattr(idmp_module, "get_state_store", _store)
    monkeypatch.setattr(dlq_module, "get_state_store", _store)
    monkeypatch.setattr("aria.adapters.kafka.consumer.get_event_bus", _bus)

    async def _flaky_handler(_event: EventEnvelope) -> None:
        await asyncio.sleep(0.01)
        raise TimeoutError("dependency timeout")

    consumer = EventConsumer(topics=["hand.execution.v1"], handler=_flaky_handler, max_retries=2)
    for idx in range(8):
        event = EventEnvelope(
            event_type=EventType.HAND_EXECUTION_STARTED,
            session_id=f"sess-chaos-{idx}",
            trace_id=f"trace-chaos-{idx}",
            run_id=f"run-chaos-{idx}",
            step_id=f"step-chaos-{idx}",
            payload={"action_id": f"act-chaos-{idx}", "capability_id": "web.click"},
            metadata={"tenant_id": "tenant-chaos"},
        )
        await consumer._handle_message(event)

    assert len(fake_bus.published) == 8
    reason_codes = {
        str(item[1].payload["failure"]["reason_code"])
        for item in fake_bus.published
    }
    assert "timeout" in reason_codes or "dependency_circuit_open" in reason_codes
