import asyncio

import pytest
from aiokafka.errors import KafkaError

import aria.adapters.kafka.event_bus as kafka_module
from aria.adapters.kafka.event_bus import EventBus
from aria.adapters.kafka.topics import AGENT_ERROR_TOPIC, HAND_EXECUTION_TOPIC, HUMAN_ACTION_TOPIC, SESSION_LIFECYCLE_TOPIC
from aria.models.events import EventEnvelope, EventType


class FakeProducer:
    def __init__(self, fail_first: bool = False, timeout_first: bool = False) -> None:
        self.fail_first = fail_first
        self.timeout_first = timeout_first
        self.calls: list[tuple[str, EventEnvelope, bytes | None, list[tuple[str, bytes]] | None]] = []
        self.attempts = 0

    async def send_and_wait(
        self,
        topic: str,
        event: EventEnvelope,
        key: bytes | None = None,
        headers: list[tuple[str, bytes]] | None = None,
    ) -> None:
        self.attempts += 1
        if self.fail_first and self.attempts == 1:
            msg = "boom"
            raise KafkaError(msg)
        if self.timeout_first and self.attempts == 1:
            msg = "publish timeout"
            raise asyncio.TimeoutError(msg)
        self.calls.append((topic, event, key, headers))


@pytest.mark.asyncio
async def test_publish_to_topic_retries() -> None:
    bus = EventBus()
    producer = FakeProducer(fail_first=True)
    bus._producer = producer

    event = EventEnvelope(
        event_type=EventType.HAND_EXECUTION,
        session_id="sess-1",
        trace_id="trace-1",
        payload={"action": "click"},
    )

    await bus.publish_to_topic(HAND_EXECUTION_TOPIC, event, retries=2)

    assert producer.attempts == 2
    assert producer.calls[0][0] == HAND_EXECUTION_TOPIC


@pytest.mark.asyncio
async def test_publish_to_topic_retries_on_timeout() -> None:
    bus = EventBus()
    producer = FakeProducer(timeout_first=True)
    bus._producer = producer

    event = EventEnvelope(
        event_type=EventType.HAND_EXECUTION,
        session_id="sess-timeout",
        trace_id="trace-timeout",
        payload={"action": "click"},
    )

    await bus.publish_to_topic(HAND_EXECUTION_TOPIC, event, retries=2)

    assert producer.attempts == 2
    assert len(producer.calls) == 1


@pytest.mark.asyncio
async def test_publish_to_topic_is_idempotent_by_event_key() -> None:
    bus = EventBus()
    producer = FakeProducer()
    bus._producer = producer

    event = EventEnvelope(
        event_type=EventType.HAND_EXECUTION,
        session_id="sess-k1",
        trace_id="trace-k1",
        event_key="user:run:step:abcd",
        agent_role="tool",
        payload={"action": "click"},
    )

    await bus.publish_to_topic(HAND_EXECUTION_TOPIC, event, retries=2)
    await bus.publish_to_topic(HAND_EXECUTION_TOPIC, event, retries=2)

    assert len(producer.calls) == 1
    assert producer.calls[0][2] == b"user:run:step:abcd"
    assert producer.calls[0][3] is not None


def test_get_topic_for_event() -> None:
    bus = EventBus()
    assert bus._get_topic_for_event(EventType.HAND_EXECUTION) == HAND_EXECUTION_TOPIC
    assert bus._get_topic_for_event(EventType.AGENT_ERROR) == AGENT_ERROR_TOPIC
    assert bus._get_topic_for_event(EventType.HITL_EXPIRED) == HUMAN_ACTION_TOPIC
    assert bus._get_topic_for_event(EventType.ASSISTANT_MESSAGE) == SESSION_LIFECYCLE_TOPIC


@pytest.mark.asyncio
async def test_singleton_event_bus_recreated_when_loop_changes() -> None:
    class FakeBus:
        def __init__(self) -> None:
            self.connected = False
            self.disconnected = False

        async def connect(self) -> None:
            self.connected = True

        async def disconnect(self) -> None:
            self.disconnected = True

    original_bus = kafka_module._event_bus
    original_loop = kafka_module._event_bus_loop
    original_lock = kafka_module._event_bus_lock
    original_lock_loop = kafka_module._event_bus_lock_loop
    original_cls = kafka_module.EventBus

    try:
        kafka_module._event_bus = None
        kafka_module._event_bus_loop = None
        kafka_module._event_bus_lock = None
        kafka_module._event_bus_lock_loop = None
        kafka_module.EventBus = FakeBus  # type: ignore[assignment]

        first = await kafka_module.get_event_bus()
        assert isinstance(first, FakeBus)
        assert first.connected is True

        kafka_module._event_bus_loop = object()  # type: ignore[assignment]
        second = await kafka_module.get_event_bus()

        assert isinstance(second, FakeBus)
        assert second is not first
        assert first.disconnected is True
        assert second.connected is True
    finally:
        kafka_module._event_bus = original_bus
        kafka_module._event_bus_loop = original_loop
        kafka_module._event_bus_lock = original_lock
        kafka_module._event_bus_lock_loop = original_lock_loop
        kafka_module.EventBus = original_cls


@pytest.mark.asyncio
async def test_get_event_bus_recovers_after_infra_autostart() -> None:
    class FlakyBus:
        connect_calls = 0

        def __init__(self) -> None:
            self.connected = False

        async def connect(self) -> None:
            FlakyBus.connect_calls += 1
            if FlakyBus.connect_calls == 1:
                msg = "broker unavailable"
                raise RuntimeError(msg)
            self.connected = True

        async def disconnect(self) -> None:
            self.connected = False

    calls = {"ensure": 0}

    async def fake_ensure(services: list[str], **_kwargs: object) -> bool:
        calls["ensure"] += 1
        assert services == ["kafka"]
        return True

    original_bus = kafka_module._event_bus
    original_loop = kafka_module._event_bus_loop
    original_lock = kafka_module._event_bus_lock
    original_lock_loop = kafka_module._event_bus_lock_loop
    original_cls = kafka_module.EventBus
    original_ensure = kafka_module.ensure_infra_services

    try:
        kafka_module._event_bus = None
        kafka_module._event_bus_loop = None
        kafka_module._event_bus_lock = None
        kafka_module._event_bus_lock_loop = None
        kafka_module.EventBus = FlakyBus  # type: ignore[assignment]
        kafka_module.ensure_infra_services = fake_ensure  # type: ignore[assignment]

        bus = await kafka_module.get_event_bus()
        assert isinstance(bus, FlakyBus)
        assert bus.connected is True
        assert FlakyBus.connect_calls == 2
        assert calls["ensure"] == 1
    finally:
        kafka_module._event_bus = original_bus
        kafka_module._event_bus_loop = original_loop
        kafka_module._event_bus_lock = original_lock
        kafka_module._event_bus_lock_loop = original_lock_loop
        kafka_module.EventBus = original_cls
        kafka_module.ensure_infra_services = original_ensure  # type: ignore[assignment]
