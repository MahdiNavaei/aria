from __future__ import annotations

import time

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore, StateStore


@pytest.mark.asyncio
async def test_state_store_get_server_time_uses_redis_time_tuple() -> None:
    store = StateStore()

    async def _fake_execute(method: str, *args, **kwargs):  # noqa: ANN001, ANN202
        _ = args, kwargs
        assert method == "time"
        return ["1700000000", "250000"]

    store._execute = _fake_execute  # type: ignore[method-assign]
    now_ts = await store.get_server_time()
    assert now_ts == pytest.approx(1700000000.25)


@pytest.mark.asyncio
async def test_inmemory_store_get_server_time_fallback() -> None:
    store = InMemoryStateStore()
    before = time.time()
    now_ts = await store.get_server_time()
    after = time.time()
    assert before <= now_ts <= after
