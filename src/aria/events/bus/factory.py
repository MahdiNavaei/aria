"""Event bus factory."""

from __future__ import annotations

import asyncio
from typing import Any

from aria.config import get_settings
from aria.core.resilience.infra_autostart import ensure_infra_services
from aria.events.bus.inmemory import InMemoryEventBus
from aria.events.bus.interface import EventBus
from aria.events.bus.redis_streams import RedisStreamsEventBus


class KafkaEventBusAdapter(EventBus):
    """Adapter for existing Kafka event bus."""

    def __init__(self, kafka_bus: Any) -> None:  # noqa: ANN401
        self._bus = kafka_bus

    async def connect(self) -> None:
        await self._bus.connect()

    async def disconnect(self) -> None:
        await self._bus.disconnect()

    async def publish(self, event, retries: int = 3) -> None:  # noqa: ANN001
        await self._bus.publish(event, retries=retries)

    async def subscribe(self, topics, handler, group_id: str | None = None) -> None:  # noqa: ANN001
        await self._bus.subscribe(topics, handler, group_id=group_id)


_event_bus: EventBus | None = None
_event_bus_loop: asyncio.AbstractEventLoop | None = None


async def create_event_bus() -> EventBus:
    """Create event bus based on configuration."""
    settings = get_settings().event_bus
    backend = settings.backend.lower()

    if backend == "inmemory":
        bus = InMemoryEventBus()
        await bus.connect()
        return bus

    if backend == "redis":
        bus = RedisStreamsEventBus()
        try:
            await bus.connect()
        except Exception:
            restarted = await ensure_infra_services(["redis"])
            if not restarted:
                raise
            await bus.connect()
        return bus

    from aria.adapters.kafka.event_bus import get_event_bus as get_kafka_bus

    kafka_bus = await get_kafka_bus()
    return KafkaEventBusAdapter(kafka_bus)


async def get_event_bus() -> EventBus:
    """Return singleton event bus instance."""
    global _event_bus, _event_bus_loop  # noqa: PLW0603
    current_loop = asyncio.get_running_loop()
    if _event_bus is not None and _event_bus_loop is not current_loop:
        await close_event_bus()
    if _event_bus is None:
        _event_bus = await create_event_bus()
        _event_bus_loop = current_loop
    return _event_bus


async def close_event_bus() -> None:
    """Close singleton event bus if initialized."""
    global _event_bus, _event_bus_loop  # noqa: PLW0603
    if _event_bus is None:
        return
    try:
        await _event_bus.disconnect()
    except RuntimeError as exc:
        if "Event loop is closed" not in str(exc):
            raise
    finally:
        _event_bus = None
        _event_bus_loop = None
