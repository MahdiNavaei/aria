"""Redis Streams event bus implementation."""

from __future__ import annotations

import asyncio
from typing import Awaitable, Callable

from aria.config import get_settings
from aria.events.bus.interface import EventBus
from aria.models.events import EventEnvelope
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class RedisStreamsEventBus(EventBus):
    """Redis Streams event bus (persistent)."""

    def __init__(self) -> None:
        self._settings = get_settings()
        self._redis = None
        self._tasks: list[asyncio.Task] = []
        self._running = False

    async def connect(self) -> None:
        if self._redis is not None:
            return
        try:
            import redis.asyncio as redis  # type: ignore
        except ImportError as exc:  # noqa: BLE001
            raise RuntimeError("redis asyncio client not installed") from exc

        self._redis = redis.Redis(
            host=self._settings.redis.host,
            port=self._settings.redis.port,
            db=self._settings.redis.db,
            password=self._settings.redis.password,
            decode_responses=True,
        )
        self._running = True

    async def disconnect(self) -> None:
        self._running = False
        for task in self._tasks:
            task.cancel()
        self._tasks.clear()
        if self._redis is not None:
            await self._redis.close()
            self._redis = None

    async def publish(self, event: EventEnvelope, retries: int = 3) -> None:
        if self._redis is None:
            await self.connect()
        stream = self._settings.event_bus.redis_stream
        payload = {
            "event_type": event.event_type.value,
            "event": event.model_dump_json(),
        }

        attempt = 0
        while attempt < retries:
            try:
                await self._redis.xadd(stream, payload)
                return
            except Exception as exc:  # noqa: BLE001
                attempt += 1
                logger.warning("Redis publish failed", attempt=attempt, error=str(exc))
                if attempt >= retries:
                    raise
                await asyncio.sleep(0.5 * attempt)

    async def subscribe(
        self,
        topics: list[str],
        handler: Callable[[EventEnvelope], Awaitable[None]],
        group_id: str | None = None,
    ) -> None:
        if self._redis is None:
            await self.connect()
        stream = self._settings.event_bus.redis_stream
        group = group_id or self._settings.event_bus.redis_group
        consumer = self._settings.event_bus.redis_consumer
        await self._ensure_group(stream, group)

        task = asyncio.create_task(self._consume(stream, group, consumer, topics, handler))
        self._tasks.append(task)

    async def _ensure_group(self, stream: str, group: str) -> None:
        try:
            await self._redis.xgroup_create(stream, group, id="0", mkstream=True)
        except Exception as exc:  # noqa: BLE001
            if "BUSYGROUP" not in str(exc):
                raise

    async def _consume(
        self,
        stream: str,
        group: str,
        consumer: str,
        topics: list[str],
        handler: Callable[[EventEnvelope], Awaitable[None]],
    ) -> None:
        while self._running:
            try:
                results = await self._redis.xreadgroup(
                    group,
                    consumer,
                    {stream: ">"},
                    count=10,
                    block=1000,
                )
                if not results:
                    continue
                for _, messages in results:
                    for message_id, fields in messages:
                        event_type = fields.get("event_type")
                        if topics and event_type not in topics:
                            await self._redis.xack(stream, group, message_id)
                            continue
                        raw = fields.get("event")
                        if not raw:
                            await self._redis.xack(stream, group, message_id)
                            continue
                        try:
                            event = EventEnvelope.model_validate_json(raw)
                            await handler(event)
                            await self._redis.xack(stream, group, message_id)
                        except Exception as exc:  # noqa: BLE001
                            logger.warning("Redis handler error", error=str(exc))
                            await self._send_to_dlq(fields, str(exc))
                            await self._redis.xack(stream, group, message_id)
            except asyncio.CancelledError:
                break
            except Exception as exc:  # noqa: BLE001
                logger.error("Redis consumer error", error=str(exc))
                await asyncio.sleep(1)

    async def _send_to_dlq(self, fields: dict[str, str], error: str) -> None:
        stream = self._settings.event_bus.dlq_stream
        payload = dict(fields)
        payload["error"] = error
        try:
            await self._redis.xadd(stream, payload)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to write to DLQ", error=str(exc))
