from __future__ import annotations

import pytest

import aria.core.reliability.ordered_retry as ordered_retry_module
from aria.adapters.redis.state_store import InMemoryStateStore
from aria.core.reliability.ordered_retry import OrderedRetryBarrier


@pytest.mark.asyncio
async def test_phase3_ordered_retry_barrier_marks_redirects_and_clears(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = InMemoryStateStore()

    async def _store() -> InMemoryStateStore:
        return store

    monkeypatch.setattr(ordered_retry_module, "get_state_store", _store)
    barrier = OrderedRetryBarrier(marker_ttl_seconds=120, max_pending_events=32)

    decision = await barrier.should_redirect(order_key="order-1")
    assert decision.redirect_to_retry is False

    await barrier.mark_in_retry(order_key="order-1", event_id="evt-1")
    redirected = await barrier.should_redirect(order_key="order-1")
    assert redirected.redirect_to_retry is True
    assert await store.order_key_pending_count("order-1") == 1

    cleared = await barrier.ack_processed(order_key="order-1", event_id="evt-1")
    assert cleared is True
    assert await store.is_order_key_in_retry("order-1") is False
    assert await store.order_key_pending_count("order-1") == 0

