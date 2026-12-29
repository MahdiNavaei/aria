from __future__ import annotations

import asyncio
from contextlib import suppress
import uuid

import pytest
from aiokafka import AIOKafkaProducer

from aria.adapters.kafka.event_bus import EventBus
from aria.models.events import EventEnvelope, EventType


async def _produce_raw_message(
    *,
    bus: EventBus,
    topic: str,
    payload_bytes: bytes,
    headers: list[tuple[str, bytes]],
) -> None:
    producer = AIOKafkaProducer(
        bootstrap_servers=bus.settings.bootstrap_servers,
        value_serializer=lambda value: value,
    )
    await producer.start()
    try:
        await producer.send_and_wait(
            topic,
            payload_bytes,
            key=f"k-{uuid.uuid4().hex}".encode("utf-8"),
            headers=headers,
        )
    finally:
        await producer.stop()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_kafka_boundary_policy_filters_baggage(event_bus: EventBus, test_topic: str) -> None:
    event_bus.settings.auto_offset_reset = "latest"
    event_bus.settings.envelope_strict_mode = True
    event_bus.settings.allow_legacy_envelope = False
    received: asyncio.Queue[EventEnvelope] = asyncio.Queue()

    async def handler(event: EventEnvelope) -> None:
        await received.put(event)

    consumer_task = asyncio.create_task(
        event_bus.subscribe([test_topic], handler, group_id=f"phase0-trace-baggage-{uuid.uuid4().hex}"),
    )
    await asyncio.sleep(0.2)

    event = EventEnvelope(
        event_type=EventType.HAND_EXECUTION_STARTED,
        session_id="sess-baggage",
        trace_id="trace-baggage",
        payload={"action": "navigate"},
        producer="tests.integration",
    )
    event.trace_context.traceparent = "00-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa-bbbbbbbbbbbbbbbb-01"
    event.trace_context.baggage = {"tenant_id": "t1", "secret": "do-not-propagate"}

    await event_bus.publish_to_topic(test_topic, event)
    consumed = await asyncio.wait_for(received.get(), timeout=10)
    assert consumed.event_id == event.event_id
    assert consumed.trace_context.baggage == {"tenant_id": "t1"}

    consumer_task.cancel()
    with suppress(asyncio.CancelledError):
        await consumer_task


@pytest.mark.integration
@pytest.mark.asyncio
async def test_invalid_traceparent_and_tracestate_rejected_in_strict_mode(
    event_bus: EventBus,
    test_topic: str,
) -> None:
    event_bus.settings.auto_offset_reset = "latest"
    event_bus.settings.envelope_strict_mode = True
    event_bus.settings.allow_legacy_envelope = False
    received: asyncio.Queue[EventEnvelope] = asyncio.Queue()

    async def handler(event: EventEnvelope) -> None:
        await received.put(event)

    consumer_task = asyncio.create_task(
        event_bus.subscribe([test_topic], handler, group_id=f"phase0-trace-strict-{uuid.uuid4().hex}"),
    )
    await asyncio.sleep(0.2)

    event = EventEnvelope(
        event_type=EventType.AGENT_ERROR,
        session_id="sess-strict",
        trace_id="trace-strict",
        payload={"error": "strict"},
        producer="tests.integration",
    )
    event.trace_context.traceparent = "00-00000000000000000000000000000000-bbbbbbbbbbbbbbbb-01"
    event.trace_context.tracestate = "vendor=state"

    await _produce_raw_message(
        bus=event_bus,
        topic=test_topic,
        payload_bytes=event.to_kafka_message(),
        headers=[
            ("traceparent", b"00-00000000000000000000000000000000-bbbbbbbbbbbbbbbb-01"),
            ("tracestate", b"vendor=state"),
        ],
    )

    with pytest.raises(asyncio.TimeoutError):
        await asyncio.wait_for(received.get(), timeout=2.0)

    consumer_task.cancel()
    with suppress(asyncio.CancelledError):
        await consumer_task


@pytest.mark.integration
@pytest.mark.asyncio
async def test_invalid_traceparent_is_sanitized_and_accepted_in_lenient_mode(
    event_bus: EventBus,
    test_topic: str,
) -> None:
    event_bus.settings.auto_offset_reset = "latest"
    event_bus.settings.envelope_strict_mode = False
    event_bus.settings.allow_legacy_envelope = True
    received: asyncio.Queue[EventEnvelope] = asyncio.Queue()

    async def handler(event: EventEnvelope) -> None:
        await received.put(event)

    consumer_task = asyncio.create_task(
        event_bus.subscribe([test_topic], handler, group_id=f"phase0-trace-lenient-{uuid.uuid4().hex}"),
    )
    await asyncio.sleep(0.2)

    event = EventEnvelope(
        event_type=EventType.AGENT_ERROR,
        session_id="sess-lenient",
        trace_id="trace-lenient",
        payload={"error": "lenient"},
        producer="tests.integration",
    )
    event.trace_context.traceparent = "00-AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA-BBBBBBBBBBBBBBBB-01"
    event.trace_context.tracestate = "vendor=state"

    await _produce_raw_message(
        bus=event_bus,
        topic=test_topic,
        payload_bytes=event.to_kafka_message(),
        headers=[
            ("traceparent", b"00-AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA-BBBBBBBBBBBBBBBB-01"),
            ("tracestate", b"vendor=state"),
        ],
    )

    consumed = await asyncio.wait_for(received.get(), timeout=10)
    assert consumed.event_id == event.event_id
    assert consumed.trace_context.traceparent is None
    assert consumed.trace_context.tracestate is None

    consumer_task.cancel()
    with suppress(asyncio.CancelledError):
        await consumer_task
