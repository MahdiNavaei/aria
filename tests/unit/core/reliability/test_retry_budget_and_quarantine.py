from __future__ import annotations

import pytest

import aria.core.reliability.dlq_router as dlq_module
import aria.core.reliability.idempotency as idmp_module
from aria.adapters.kafka.consumer import EventConsumer
from aria.adapters.redis.state_store import InMemoryStateStore
from aria.core.reliability.dlq_router import RunQuarantineManager
from aria.models.events import EventEnvelope, EventType


class _FakeBus:
    def __init__(self) -> None:
        self.published: list[tuple[str, EventEnvelope]] = []

    async def publish_to_topic(self, topic: str, event: EventEnvelope) -> None:
        self.published.append((topic, event))


@pytest.mark.asyncio
async def test_retry_exhaustion_records_quarantine_and_routes_dlq(monkeypatch: pytest.MonkeyPatch) -> None:
    store = InMemoryStateStore()
    fake_bus = _FakeBus()

    async def _store() -> InMemoryStateStore:
        return store

    async def _bus() -> _FakeBus:
        return fake_bus

    monkeypatch.setattr(idmp_module, "get_state_store", _store)
    monkeypatch.setattr(dlq_module, "get_state_store", _store)
    monkeypatch.setattr("aria.adapters.kafka.consumer.get_event_bus", _bus)

    async def _handler(_event: EventEnvelope) -> None:
        raise TimeoutError("dependency timeout")

    consumer = EventConsumer(topics=["hand.execution.v1"], handler=_handler, max_retries=1)
    consumer._quarantine = RunQuarantineManager(failure_threshold=1, ttl_seconds=120)  # noqa: SLF001

    event = EventEnvelope(
        event_type=EventType.HAND_EXECUTION_STARTED,
        session_id="sess-budget",
        trace_id="trace-budget",
        run_id="run-budget",
        step_id="step-budget",
        payload={"action_id": "act-budget", "capability_id": "web.click"},
        metadata={"tenant_id": "tenant-1"},
    )
    await consumer._handle_message(event)

    assert await consumer._quarantine.is_quarantined("run-budget") is True  # noqa: SLF001
    assert len(fake_bus.published) == 1
    failure = fake_bus.published[0][1].payload["failure"]
    assert failure["reason_code"] == "timeout"
    assert failure["failure_class"] in {"TIMEOUT", "TRANSIENT_DEP"}
