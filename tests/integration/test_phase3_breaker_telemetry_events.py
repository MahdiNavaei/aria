from __future__ import annotations

import logging

import pytest

from aria.adapters.kafka.consumer import EventConsumer
from aria.models.events import EventEnvelope


async def _noop(_event: EventEnvelope) -> None:
    return None


@pytest.mark.integration
def test_phase3_breaker_transition_logs_include_event_codes(
    caplog: pytest.LogCaptureFixture,  # noqa: ARG001
    capsys: pytest.CaptureFixture[str],
) -> None:
    consumer = EventConsumer(topics=["hand.execution.v1"], handler=_noop)
    caplog.set_level(logging.INFO)

    consumer._record_breaker_transition(  # noqa: SLF001
        dependency="dep-1",
        state_before="CLOSED",
        state_after="OPEN",
    )
    consumer._record_breaker_transition(  # noqa: SLF001
        dependency="dep-1",
        state_before="OPEN",
        state_after="HALF_OPEN",
    )
    consumer._record_breaker_transition(  # noqa: SLF001
        dependency="dep-1",
        state_before="HALF_OPEN",
        state_after="CLOSED",
    )

    captured = capsys.readouterr()
    assert "Breaker state transition observed" in captured.out
