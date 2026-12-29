from __future__ import annotations

import pytest

from aria.adapters.kafka.event_bus import EventBus
from aria.models.events import EventEnvelope, EventType


class _NeverCalledProducer:
    async def send_and_wait(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        msg = "producer should not be called for invalid envelope"
        raise AssertionError(msg)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_invalid_envelope_rejected_before_publish() -> None:
    bus = EventBus()
    bus._producer = _NeverCalledProducer()  # type: ignore[assignment]
    bus.settings.envelope_strict_mode = True
    bus.settings.allow_legacy_envelope = False

    event = EventEnvelope(
        event_type=EventType.AGENT_ERROR,
        session_id="sess-invalid",
        trace_id="trace-invalid",
        payload={"error": "x"},
    )
    event.trace_context.traceparent = "invalid-traceparent"

    with pytest.raises(ValueError):
        await bus.publish_to_topic("agent.error.v1", event, retries=1)
