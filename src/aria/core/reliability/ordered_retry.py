"""Ordered retry barrier to preserve key-level event order."""

from __future__ import annotations

from dataclasses import dataclass

from aria.adapters.redis.state_store import get_state_store
from aria.core.reliability.metrics import record_ordered_retry_barrier_event


@dataclass(frozen=True)
class OrderedRetryDecision:
    """Decision for order-key handling in retry flow."""

    redirect_to_retry: bool
    reason: str


class OrderedRetryBarrier:
    """Redis-backed ordered retry marker and pending queue."""

    def __init__(
        self,
        *,
        marker_ttl_seconds: int = 600,
        max_pending_events: int = 256,
    ) -> None:
        self._marker_ttl_seconds = max(30, int(marker_ttl_seconds))
        self._max_pending_events = max(8, int(max_pending_events))

    async def mark_in_retry(self, *, order_key: str, event_id: str) -> None:
        """Mark order key as retrying and append pending event."""
        store = await get_state_store()
        await store.mark_order_key_in_retry(order_key, ttl_seconds=self._marker_ttl_seconds)
        await store.append_order_key_pending_event(
            order_key,
            event_id,
            max_items=self._max_pending_events,
        )

    async def should_redirect(self, *, order_key: str) -> OrderedRetryDecision:
        """Return whether same order-key event must be routed to retry."""
        if not order_key:
            return OrderedRetryDecision(False, "missing_order_key")
        store = await get_state_store()
        in_retry = await store.is_order_key_in_retry(order_key)
        if in_retry:
            return OrderedRetryDecision(True, "order_key_in_retry")
        return OrderedRetryDecision(False, "order_key_not_marked")

    async def clear_if_drained(self, *, order_key: str) -> bool:
        """Clear marker when queue is empty."""
        store = await get_state_store()
        pending_count = await store.order_key_pending_count(order_key)
        if pending_count > 0:
            return False
        await store.clear_order_key_retry(order_key)
        record_ordered_retry_barrier_event(action="clear_if_drained")
        return True

    async def ack_processed(self, *, order_key: str, event_id: str) -> bool:
        """Ack one processed event and clear marker if queue drains."""
        store = await get_state_store()
        await store.remove_order_key_pending_event(order_key, event_id)
        record_ordered_retry_barrier_event(action="ack_processed")
        return await self.clear_if_drained(order_key=order_key)
