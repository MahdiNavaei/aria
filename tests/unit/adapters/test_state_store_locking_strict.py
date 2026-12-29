from __future__ import annotations

import asyncio
import json

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore, StateStore


@pytest.mark.asyncio
async def test_tokenized_lock_lease_renew_release_with_mismatch_rejection() -> None:
    store = InMemoryStateStore()
    lease = await store.acquire_lock_lease("leader", "worker-a", ttl_ms=2_000)
    assert lease.acquired is True
    assert lease.token
    assert lease.fencing_token > 0

    contended = await store.acquire_lock_lease("leader", "worker-b", ttl_ms=2_000, max_attempts=1)
    assert contended.acquired is False

    assert await store.renew_lock_lease("leader", "wrong-token", ttl_ms=2_000) is False
    assert await store.renew_lock_lease("leader", lease.token, ttl_ms=2_000) is True
    assert await store.release_lock_lease("leader", "wrong-token") is False
    assert await store.release_lock_lease("leader", lease.token) is True


@pytest.mark.asyncio
async def test_lock_acquire_backoff_is_bounded(monkeypatch: pytest.MonkeyPatch) -> None:
    store = StateStore()
    calls = {"count": 0}
    sleeps: list[float] = []

    async def _fake_execute(method: str, *args, **kwargs):  # noqa: ANN001, ANN202
        _ = method, args, kwargs
        calls["count"] += 1
        if calls["count"] < 3:
            return json.dumps({"acquired": False, "reason": "contended"})
        return json.dumps({"acquired": True, "fencing": 7})

    async def _fake_sleep(delay: float) -> None:
        sleeps.append(float(delay))

    store._execute = _fake_execute  # type: ignore[method-assign]
    monkeypatch.setattr(asyncio, "sleep", _fake_sleep)

    lease = await store.acquire_lock_lease(
        "critical-resource",
        "worker-a",
        ttl_ms=3_000,
        max_attempts=3,
    )
    assert lease.acquired is True
    assert calls["count"] == 3
    assert len(sleeps) == 2
    assert max(sleeps) <= 0.25
