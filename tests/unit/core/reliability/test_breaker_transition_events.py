from __future__ import annotations

import time

from aria.adapters.kafka.consumer import EventConsumer
from aria.core.reliability.metrics import breaker_state_changes_total
from aria.models.events import EventEnvelope


async def _noop(_event: EventEnvelope) -> None:
    return None


def _counter_value(dependency: str, from_state: str, to_state: str) -> float:
    metric = breaker_state_changes_total.labels(
        dependency=dependency,
        from_state=from_state,
        to_state=to_state,
    )
    return float(metric._value.get())  # noqa: SLF001


def test_phase3_breaker_transition_events_and_metrics_emitted() -> None:
    consumer = EventConsumer(topics=["hand.execution.v1"], handler=_noop)
    dependency = "dep-phase3"
    before = _counter_value(dependency, "CLOSED", "OPEN")
    consumer._record_breaker_transition(  # noqa: SLF001
        dependency=dependency,
        state_before="CLOSED",
        state_after="OPEN",
    )
    assert _counter_value(dependency, "CLOSED", "OPEN") == before + 1.0
    assert dependency in consumer._breaker_open_started_at  # noqa: SLF001

    time.sleep(0.01)
    consumer._record_breaker_transition(  # noqa: SLF001
        dependency=dependency,
        state_before="OPEN",
        state_after="HALF_OPEN",
    )
    consumer._record_breaker_transition(  # noqa: SLF001
        dependency=dependency,
        state_before="HALF_OPEN",
        state_after="CLOSED",
    )
    assert dependency not in consumer._breaker_open_started_at  # noqa: SLF001

