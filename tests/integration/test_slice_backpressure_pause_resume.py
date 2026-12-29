from __future__ import annotations

import asyncio
from dataclasses import dataclass

import pytest

from aria.adapters.kafka.consumer import EventConsumer
from aria.models.events import EventEnvelope, EventType


@dataclass
class _Message:
    value: EventEnvelope


class _FakeConsumer:
    def __init__(self, messages: list[_Message]) -> None:
        self._messages = messages
        self._pause_calls = 0
        self._resume_calls = 0
        self._running = True

    def assignment(self) -> tuple[str, ...]:
        return ("topic-0",)

    def pause(self, *args: object) -> None:  # noqa: ARG002
        self._pause_calls += 1

    def resume(self, *args: object) -> None:  # noqa: ARG002
        self._resume_calls += 1

    async def stop(self) -> None:
        self._running = False

    def __aiter__(self) -> _FakeConsumer:
        return self

    async def __anext__(self) -> _Message:
        if not self._messages:
            raise StopAsyncIteration
        await asyncio.sleep(0)
        return self._messages.pop(0)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_slice_backpressure_pause_resume(monkeypatch: pytest.MonkeyPatch) -> None:
    events = [
        _Message(
            EventEnvelope(
                event_type=EventType.HAND_EXECUTION_STARTED,
                session_id="sess-bp",
                trace_id=f"trace-{idx}",
                run_id="run-bp",
                step_id=f"step-{idx}",
                payload={"action_id": f"act-{idx}", "capability_id": "web.click"},
            ),
        )
        for idx in range(8)
    ]
    fake_consumer = _FakeConsumer(events)

    async def _handler(_event: EventEnvelope) -> None:
        await asyncio.sleep(0.05)

    consumer = EventConsumer(topics=["hand.execution.v1"], handler=_handler, max_retries=1)
    monkeypatch.setenv("ARIA_CONSUMER_MAX_INFLIGHT", "2")
    consumer._consumer = fake_consumer  # noqa: SLF001
    consumer._running = True  # noqa: SLF001
    consumer._max_inflight = 2  # noqa: SLF001

    await consumer.run()
    assert fake_consumer._pause_calls >= 1
    assert fake_consumer._resume_calls >= 1

