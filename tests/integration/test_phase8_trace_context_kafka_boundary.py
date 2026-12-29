from __future__ import annotations

import asyncio
from contextlib import suppress
import uuid

import pytest

from aria.models.events import EventEnvelope, EventType


@pytest.mark.integration
@pytest.mark.asyncio
async def test_phase8_trace_context_propagates_across_kafka_boundary(event_bus, test_topic: str) -> None:  # noqa: ANN001
    event_bus.settings.auto_offset_reset = "latest"
    event_bus.settings.envelope_strict_mode = True
    event_bus.settings.allow_legacy_envelope = False

    received: asyncio.Queue[EventEnvelope] = asyncio.Queue()

    async def handler(event: EventEnvelope) -> None:
        await received.put(event)

    consumer_task = asyncio.create_task(
        event_bus.subscribe([test_topic], handler, group_id=f"phase8-trace-prop-{uuid.uuid4().hex}"),
    )
    await asyncio.sleep(0.2)

    event = EventEnvelope(
        event_type=EventType.HAND_EXECUTION_STARTED,
        session_id="sess-phase8-trace",
        trace_id="trace-phase8-trace",
        run_id="run-phase8-trace",
        step_id="step-phase8-trace",
        payload={"capability": "web.navigate"},
        producer="tests.integration.phase8",
    )
    event.trace_context.traceparent = "00-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-bbbbbbbbbbbbbbbb-01"
    event.trace_context.tracestate = "vendor=state"
    event.trace_context.baggage = {"tenant_id": "tenant-1"}

    await event_bus.publish_to_topic(test_topic, event)
    consumed = await asyncio.wait_for(received.get(), timeout=10)

    assert consumed.event_id == event.event_id
    assert consumed.trace_context.traceparent == "00-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-bbbbbbbbbbbbbbbb-01"
    assert consumed.trace_context.baggage.get("tenant_id") == "tenant-1"
    assert consumed.run_id == "run-phase8-trace"
    assert consumed.step_id == "step-phase8-trace"

    consumer_task.cancel()
    with suppress(asyncio.CancelledError):
        await consumer_task
