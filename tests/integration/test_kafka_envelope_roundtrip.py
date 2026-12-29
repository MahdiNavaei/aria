from __future__ import annotations

import asyncio
from contextlib import suppress
import time

import pytest

from aria.adapters.kafka.event_bus import EventBus
from aria.models.events import EventEnvelope, EventType


@pytest.mark.integration
@pytest.mark.asyncio
async def test_kafka_envelope_roundtrip(event_bus: EventBus, test_topic: str) -> None:
    received: asyncio.Queue[EventEnvelope] = asyncio.Queue()

    async def handler(event: EventEnvelope) -> None:
        await received.put(event)

    consumer_task = asyncio.create_task(
        event_bus.subscribe([test_topic], handler, group_id="phase0-envelope-roundtrip"),
    )
    event = EventEnvelope(
        event_type=EventType.HAND_EXECUTION_STARTED,
        session_id="sess-rt",
        trace_id="trace-rt",
        run_id="run-rt",
        correlation_id="trace-rt",
        causation_id="evt-root",
        producer="tests.integration",
        retry_count=0,
        payload={"action": "navigate"},
    )
    await event_bus.publish_to_topic(test_topic, event)
    deadline = time.monotonic() + 10.0
    consumed = None
    while time.monotonic() < deadline:
        candidate = await asyncio.wait_for(received.get(), timeout=max(0.1, deadline - time.monotonic()))
        if candidate.event_id == event.event_id:
            consumed = candidate
            break
    assert consumed is not None
    assert consumed.event_id == event.event_id
    assert consumed.trace_context.traceparent
    assert consumed.run_id == "run-rt"
    assert consumed.correlation_id == "trace-rt"
    assert consumed.producer == "tests.integration"

    consumer_task.cancel()
    with suppress(asyncio.CancelledError):
        await consumer_task
