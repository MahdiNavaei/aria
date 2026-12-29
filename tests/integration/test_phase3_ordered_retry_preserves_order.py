from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest

import aria.core.reliability.dlq_router as dlq_module
import aria.core.reliability.idempotency as idmp_module
import aria.core.reliability.ordered_retry as ordered_retry_module
from aria.adapters.kafka.consumer import EventConsumer
from aria.adapters.redis.state_store import InMemoryStateStore
from aria.config.settings import get_settings
from aria.core.reliability.retry_policy import ErrorClass, RetryDecision
from aria.core.teacher_judge.kafka_contracts import KafkaTopicMap
from aria.models.events import EventEnvelope, EventType


@dataclass
class _Published:
    topic: str
    event: EventEnvelope
    headers: dict[str, str]


class _Bus:
    def __init__(self) -> None:
        self.published: list[_Published] = []

    async def publish_to_topic(self, topic: str, event: EventEnvelope, *args: Any, **kwargs: Any) -> None:
        _ = args
        headers = dict(kwargs.get("extra_headers") or {})
        self.published.append(_Published(topic=topic, event=event.model_copy(deep=True), headers=headers))

    async def publish_tombstone(self, *args: Any, **kwargs: Any) -> None:
        _ = args, kwargs


def _event(event_id: str, order_key: str) -> EventEnvelope:
    return EventEnvelope(
        event_type=EventType.HAND_EXECUTION_STARTED,
        event_id=event_id,
        session_id="sess-1",
        trace_id="trace-1",
        run_id="run-1",
        step_id=event_id,
        payload={"action_id": event_id, "capability_id": "web.click", "order_key": order_key},
        metadata={"tenant_id": "tenant-1", "order_key": order_key},
    )


@pytest.mark.integration
@pytest.mark.asyncio
async def test_phase3_ordered_retry_preserves_order(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RETRY_ORDERED_ENABLED", "1")
    get_settings.cache_clear()

    store = InMemoryStateStore()
    bus = _Bus()

    async def _store() -> InMemoryStateStore:
        return store

    async def _bus() -> _Bus:
        return bus

    monkeypatch.setattr(idmp_module, "get_state_store", _store)
    monkeypatch.setattr(dlq_module, "get_state_store", _store)
    monkeypatch.setattr(ordered_retry_module, "get_state_store", _store)
    monkeypatch.setattr("aria.adapters.kafka.consumer.get_event_bus", _bus)

    first_fail_once = {"pending": True}
    applied_order: list[str] = []

    async def _handler(event: EventEnvelope) -> None:
        if event.event_id == "evt-1" and first_fail_once["pending"]:
            first_fail_once["pending"] = False
            raise RuntimeError("temporary failure")
        applied_order.append(str(event.event_id))

    consumer = EventConsumer(topics=["hand.execution.v1"], handler=_handler, max_retries=2)
    consumer._retry_engine.decide = lambda **kwargs: RetryDecision(  # type: ignore[assignment]
        should_retry=True,
        delay_seconds=0.0,
        reason="transient",
        error_class=ErrorClass.TRANSIENT,
    )

    event1 = _event("evt-1", "order-1")
    event2 = _event("evt-2", "order-1")

    await consumer._handle_message(event1, message_meta={"topic": "hand.execution.v1", "headers": {}})  # noqa: SLF001
    await consumer._handle_message(event2, message_meta={"topic": "hand.execution.v1", "headers": {}})  # noqa: SLF001

    retry_batch = [item for item in bus.published if item.topic == KafkaTopicMap.RETRY_T1]
    assert len(retry_batch) >= 2
    assert applied_order == []

    for item in retry_batch:
        await consumer._handle_message(  # noqa: SLF001
            item.event.model_copy(deep=True),
            message_meta={"topic": item.topic, "headers": item.headers},
        )

    assert applied_order == ["evt-1", "evt-2"]
    get_settings.cache_clear()

