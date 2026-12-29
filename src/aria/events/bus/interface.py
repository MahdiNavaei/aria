"""Event bus interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from aria.models.events import EventEnvelope


class EventBus(ABC):
    """Abstract event bus interface."""

    @abstractmethod
    async def connect(self) -> None:
        """Connect to backend."""

    @abstractmethod
    async def disconnect(self) -> None:
        """Disconnect from backend."""

    @abstractmethod
    async def publish(self, event: EventEnvelope, retries: int = 3) -> None:
        """Publish an event."""

    @abstractmethod
    async def subscribe(
        self,
        topics: list[str],
        handler: Callable[[EventEnvelope], Awaitable[None]],
        group_id: str | None = None,
    ) -> None:
        """Subscribe to topics with handler."""
