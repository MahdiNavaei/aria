from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest

import aria.core.reliability.dlq_router as dlq_module
import aria.core.reliability.idempotency as idmp_module
from aria.adapters.kafka.consumer import EventConsumer
from aria.adapters.redis.state_store import InMemoryStateStore
from aria.core.reliability.retry_policy import ErrorClass, RetryDecision
from aria.core.teacher_judge.kafka_contracts import KafkaHeaderMap, KafkaTopicMap
from aria.models.events import EventEnvelope, EventType


@dataclass
class _PublishedRecord:
    topic: str
    event: Any
    headers: dict[str, str]


class _FakeBus:
    def __init__(self) -> None:
        self.published: list[_PublishedRecord] = []

    async def publish_to_topic(self, topic: str, event: Any, *args: Any, **kwargs: Any) -> None:  # noqa: ANN401
        _ = args
        headers = dict(kwargs.get("extra_headers") or {})
        self.published.append(_PublishedRecord(topic=topic, event=event, headers=headers))

    async def publish_tombstone(self, *args: Any, **kwargs: Any) -> None:  # noqa: ANN401
        _ = args, kwargs


def _event() -> EventEnvelope:
    return EventEnvelope(
        event_type=EventType.HAND_EXECUTION_STARTED,
        session_id="sess-1",
        trace_id="trace-1",
        run_id="run-1",
        step_id="step-1",
        payload={"action_id": "act-1", "capability_id": "web.click"},
        metadata={"tenant_id": "tenant-1"},
    )


@pytest.mark.integration
@pytest.mark.asyncio
async def test_phase3_retry_stream_routes_transient_and_poison_to_dlq(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = InMemoryStateStore()
    bus = _FakeBus()

    async def _store() -> InMemoryStateStore:
        return store

    async def _bus() -> _FakeBus:
        return bus

    monkeypatch.setattr(idmp_module, "get_state_store", _store)
    monkeypatch.setattr(dlq_module, "get_state_store", _store)
    monkeypatch.setattr("aria.adapters.kafka.consumer.get_event_bus", _bus)

    async def _handler_fail(_e: EventEnvelope) -> None:
        raise RuntimeError("dependency timeout")

    transient_consumer = EventConsumer(topics=["hand.execution.v1"], handler=_handler_fail, max_retries=2)
    transient_consumer._retry_engine.decide = lambda **kwargs: RetryDecision(  # type: ignore[assignment]
        should_retry=True,
        delay_seconds=0.0,
        reason="transient",
        error_class=ErrorClass.TRANSIENT,
    )
    await transient_consumer._handle_message(  # noqa: SLF001
        _event(),
        message_meta={"topic": "hand.execution.v1", "headers": {}},
    )
    retry_record = bus.published[-1]
    assert retry_record.topic == KafkaTopicMap.RETRY_T1
    assert retry_record.headers[KafkaHeaderMap.RETRY_TIER] == "1"
    assert retry_record.headers[KafkaHeaderMap.RETRY_ATTEMPT] == "1"

    poison_consumer = EventConsumer(topics=["hand.execution.v1"], handler=_handler_fail, max_retries=1)
    poison_consumer._retry_engine.decide = lambda **kwargs: RetryDecision(  # type: ignore[assignment]
        should_retry=False,
        delay_seconds=0.0,
        reason="invalid_envelope",
        error_class=ErrorClass.PERMANENT,
    )
    await poison_consumer._handle_message(  # noqa: SLF001
        _event().model_copy(deep=True),
        message_meta={"topic": "hand.execution.v1", "headers": {}},
    )
    assert any(item.topic == "dlq.v1" for item in bus.published)

