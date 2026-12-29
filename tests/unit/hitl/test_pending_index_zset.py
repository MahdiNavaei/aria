from __future__ import annotations

import pytest

from aria.adapters.redis.state_store import StateStore


@pytest.mark.asyncio
async def test_hitl_pending_due_prefers_zset_without_full_scan() -> None:
    store = StateStore()
    calls: list[str] = []

    async def _fake_execute(method: str, *args, **kwargs):  # noqa: ANN001, ANN202
        calls.append(method)
        if method == "zrangebyscore":
            return ["sess-1"]
        if method == "smembers":
            raise AssertionError("smembers full scan should not run when zset has due entries")
        return []

    store._execute = _fake_execute  # type: ignore[method-assign]
    due = await store.hitl_pending_due(now_ts=123.0, limit=10)

    assert due == ["sess-1"]
    assert "zrangebyscore" in calls
    assert "smembers" not in calls


@pytest.mark.asyncio
async def test_hitl_pending_latest_prefers_zset_deterministically() -> None:
    store = StateStore()
    calls: list[str] = []

    async def _fake_execute(method: str, *args, **kwargs):  # noqa: ANN001, ANN202
        calls.append(method)
        if method == "zrevrange":
            return ["sess-latest", "sess-older"]
        return []

    store._execute = _fake_execute  # type: ignore[method-assign]
    latest = await store.hitl_pending_latest(limit=1)
    assert latest == ["sess-latest"]
    assert calls[0] == "zrevrange"
