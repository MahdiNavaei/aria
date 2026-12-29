import asyncio

import pytest

from aria.events.bus.inmemory import InMemoryEventBus
from aria.models.events import EventEnvelope, EventType


@pytest.mark.asyncio
async def test_inmemory_event_bus_publish_subscribe() -> None:
    bus = InMemoryEventBus()
    await bus.connect()

    received: list[EventEnvelope] = []

    async def handler(event: EventEnvelope) -> None:
        received.append(event)

    await bus.subscribe([EventType.AGENT_COMMAND.value], handler)

    event = EventEnvelope(
        event_type=EventType.AGENT_COMMAND,
        session_id="sess",
        trace_id="trace",
        payload={"command": "start"},
        metadata={},
    )

    await bus.publish(event)
    await asyncio.sleep(0.05)

    assert received
    assert received[0].event_type == EventType.AGENT_COMMAND

    await bus.disconnect()
