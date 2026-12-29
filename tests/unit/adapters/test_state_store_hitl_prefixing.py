from __future__ import annotations

import pytest

from aria.adapters.redis.state_store import StateStore


@pytest.mark.asyncio
async def test_hitl_pending_keys_respect_configured_prefix() -> None:
    store = StateStore()
    store._prefixes["hitl"] = "tenant-a:hitl"
    store.settings.hitl_pending_legacy_fallback = False
    calls: list[tuple[str, tuple]] = []

    async def _fake_execute(method: str, *args, **kwargs):  # noqa: ANN001, ANN202
        _ = kwargs
        calls.append((method, args))
        if method in {"zrangebyscore", "zrevrange", "smembers", "zcard", "scard"}:
            return []
        return 1

    store._execute = _fake_execute  # type: ignore[method-assign]

    await store.hitl_pending_add("sess-1", expires_at=101.0)
    await store.hitl_pending_due(200.0, limit=10)
    await store.hitl_pending_latest(limit=1)
    await store.hitl_pending_count()

    all_args = " ".join(" ".join(str(item) for item in args) for _, args in calls)
    assert "tenant-a:hitl:pending" in all_args
    assert "tenant-a:hitl:pending_by_expiry" in all_args
    assert "aria:hitl:pending" not in all_args
    assert "aria:hitl:pending_by_expiry" not in all_args


@pytest.mark.asyncio
async def test_hitl_pending_due_can_read_legacy_alias_when_enabled() -> None:
    store = StateStore()
    store._prefixes["hitl"] = "tenant-b:hitl"
    store.settings.hitl_pending_legacy_fallback = True

    async def _fake_execute(method: str, *args, **kwargs):  # noqa: ANN001, ANN202
        _ = kwargs
        if method == "zrangebyscore":
            key = str(args[0])
            if key == "tenant-b:hitl:pending_by_expiry":
                return []
            if key == "aria:hitl:pending_by_expiry":
                return ["legacy-sess"]
        if method in {"smembers", "zrevrange", "zcard", "scard"}:
            return []
        return 1

    store._execute = _fake_execute  # type: ignore[method-assign]
    due = await store.hitl_pending_due(200.0, limit=5)
    assert due == ["legacy-sess"]


@pytest.mark.asyncio
async def test_hitl_pending_prefix_isolation_between_environments() -> None:
    store_a = StateStore()
    store_b = StateStore()
    store_a._prefixes["hitl"] = "env-a:hitl"
    store_b._prefixes["hitl"] = "env-b:hitl"
    store_a.settings.hitl_pending_legacy_fallback = False
    store_b.settings.hitl_pending_legacy_fallback = False
    calls_a: list[tuple[str, tuple]] = []
    calls_b: list[tuple[str, tuple]] = []

    async def _fake_execute_a(method: str, *args, **kwargs):  # noqa: ANN001, ANN202
        _ = kwargs
        calls_a.append((method, args))
        return 1

    async def _fake_execute_b(method: str, *args, **kwargs):  # noqa: ANN001, ANN202
        _ = kwargs
        calls_b.append((method, args))
        return 1

    store_a._execute = _fake_execute_a  # type: ignore[method-assign]
    store_b._execute = _fake_execute_b  # type: ignore[method-assign]

    await store_a.hitl_pending_add("same-session-id", expires_at=10.0)
    await store_b.hitl_pending_add("same-session-id", expires_at=10.0)

    assert any("env-a:hitl:pending" in str(args[0]) for _, args in calls_a)
    assert any("env-b:hitl:pending" in str(args[0]) for _, args in calls_b)
