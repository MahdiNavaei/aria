"""In-memory event bus implementation."""

from __future__ import annotations

import asyncio
from typing import Awaitable, Callable

from aria.events.bus.interface import EventBus
from aria.models.events import EventEnvelope
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class InMemoryEventBus(EventBus):
    """Simple in-memory event bus for tests."""

    def __init__(self) -> None:
        self._queues: dict[str, asyncio.Queue[EventEnvelope]] = {}
        self._subscribers: dict[str, list[Callable[[EventEnvelope], Awaitable[None]]]] = {}
        self._tasks: list[asyncio.Task] = []
        self._running = False

    async def connect(self) -> None:
        self._running = True

    async def disconnect(self) -> None:
        self._running = False
        for task in self._tasks:
            task.cancel()
        self._tasks.clear()

    async def publish(self, event: EventEnvelope, retries: int = 3) -> None:
        _ = retries
        topic = event.event_type.value
        if topic not in self._queues:
            self._queues[topic] = asyncio.Queue()
        await self._queues[topic].put(event)

    async def subscribe(
        self,
        topics: list[str],
        handler: Callable[[EventEnvelope], Awaitable[None]],
        group_id: str | None = None,
    ) -> None:
        _ = group_id
        for topic in topics:
            self._subscribers.setdefault(topic, []).append(handler)
            if topic not in self._queues:
                self._queues[topic] = asyncio.Queue()

            task = asyncio.create_task(self._drain(topic, handler))
            self._tasks.append(task)

    async def _drain(
        self,
        topic: str,
        handler: Callable[[EventEnvelope], Awaitable[None]],
    ) -> None:
        queue = self._queues[topic]
        while self._running:
            try:
                event = await queue.get()
                await handler(event)
            except asyncio.CancelledError:
                break
            except Exception as exc:  # noqa: BLE001
                logger.warning("InMemory handler error", topic=topic, error=str(exc))
