from __future__ import annotations

import asyncio

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore


@pytest.mark.integration
@pytest.mark.asyncio
async def test_lock_crash_restart_semantics_stale_token_cannot_release_new_lease() -> None:
    store = InMemoryStateStore()
    first = await store.acquire_lock_lease("critical-lock", "worker-a", ttl_ms=150)
    assert first.acquired is True
    assert first.token

    # Simulate crash: no explicit release, wait until lease expires.
    await asyncio.sleep(0.35)
    second = await store.acquire_lock_lease("critical-lock", "worker-b", ttl_ms=500)
    assert second.acquired is True
    assert second.token
    assert second.token != first.token

    # Old token cannot release new lock holder lease.
    assert await store.release_lock_lease("critical-lock", first.token) is False
    assert await store.release_lock_lease("critical-lock", second.token) is True
