import asyncio

import pytest
from redis.exceptions import RedisError

import aria.adapters.redis.state_store as state_store_module
from aria.adapters.redis.state_store import InMemoryStateStore, StateStore, get_state_store


class FakeRedis:
    def __init__(self) -> None:
        self.calls = 0
        self.fail_first = False
        self.fail_with: Exception | None = None

    async def get(self, key: str) -> str:
        _ = key
        self.calls += 1
        if self.fail_with is not None:
            raise self.fail_with
        if self.fail_first and self.calls == 1:
            msg = "boom"
            raise RedisError(msg)
        return "value"


class FakeRedisClientDown:
    async def ping(self) -> None:
        msg = "redis down"
        raise RuntimeError(msg)


class FakeRedisClientHealthy:
    async def ping(self) -> None:
        return None


@pytest.mark.asyncio
async def test_execute_retries_on_redis_error(monkeypatch: pytest.MonkeyPatch) -> None:
    store = StateStore()
    fake = FakeRedis()
    fake.fail_first = True
    store._client = fake

    async def fake_sleep(_: float) -> None:
        return None

    monkeypatch.setattr(asyncio, "sleep", fake_sleep)

    result = await store._execute("get", "key")

    assert result == "value"
    assert fake.calls == 2


@pytest.mark.asyncio
async def test_execute_raises_on_unexpected_error() -> None:
    store = StateStore()
    fake = FakeRedis()
    fake.fail_with = RuntimeError("nope")
    store._client = fake

    with pytest.raises(RuntimeError):
        await store._execute("get", "key")

    assert fake.calls == 1


@pytest.mark.asyncio
async def test_execute_disconnects_on_terminal_redis_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = StateStore()
    fake = FakeRedis()
    fake.fail_with = RedisError("down")
    store._client = fake
    disconnected = {"called": False}

    async def _fake_disconnect() -> None:
        disconnected["called"] = True
        store._client = None

    monkeypatch.setattr(store, "disconnect", _fake_disconnect)

    with pytest.raises(RedisError):
        await store._execute("get", "key", retries=1)

    assert disconnected["called"] is True


def test_prefix_and_ttl_resolution() -> None:
    store = StateStore()
    store._prefixes = {"session": "sess"}
    store._ttls = {"session_state": 11}

    assert store._prefix("session", "abc") == "sess:abc"
    assert store._ttl("session_state", 5) == 11
    assert store._ttl("missing", 7) == 7


@pytest.mark.asyncio
async def test_get_state_store_falls_back_to_inmemory(monkeypatch: pytest.MonkeyPatch) -> None:
    async def failing_connect(self) -> None:
        raise RuntimeError("redis down")

    async def no_autostart(_services: list[str], **_kwargs: object) -> bool:
        return False

    monkeypatch.setattr(StateStore, "connect", failing_connect)
    monkeypatch.setattr(state_store_module, "ensure_infra_services", no_autostart)
    monkeypatch.setattr(state_store_module, "_state_store", None)

    store = await get_state_store()
    assert isinstance(store, InMemoryStateStore)


@pytest.mark.asyncio
async def test_get_session_state_invalid_json_returns_none() -> None:
    store = StateStore()

    async def _fake_execute(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return "{invalid"

    store._execute = _fake_execute  # type: ignore[method-assign]
    result = await store.get_session_state("s-1")
    assert result is None


@pytest.mark.asyncio
async def test_get_memory_skips_invalid_json_items() -> None:
    store = StateStore()

    async def _fake_execute(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return ['{"ok": true}', "{broken}", '{"another": 1}']

    store._execute = _fake_execute  # type: ignore[method-assign]
    result = await store.get_memory("s-1", limit=5)
    assert result == [{"ok": True}, {"another": 1}]


@pytest.mark.asyncio
async def test_cache_get_invalid_json_returns_none() -> None:
    store = StateStore()

    async def _fake_execute(*_args, **_kwargs):  # noqa: ANN002, ANN003
        return "{invalid"

    store._execute = _fake_execute  # type: ignore[method-assign]
    result = await store.cache_get("k")
    assert result is None


@pytest.mark.asyncio
async def test_get_state_store_fallback_survives_disconnect_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = StateStore()
    store._client = FakeRedisClientDown()

    async def _fake_disconnect() -> None:
        msg = "disconnect failed"
        raise RuntimeError(msg)

    async def no_autostart(_services: list[str], **_kwargs: object) -> bool:
        return False

    store.disconnect = _fake_disconnect  # type: ignore[method-assign]
    monkeypatch.setattr(state_store_module, "ensure_infra_services", no_autostart)
    monkeypatch.setattr(state_store_module, "_state_store", store)

    result = await get_state_store()
    assert isinstance(result, InMemoryStateStore)


@pytest.mark.asyncio
async def test_get_state_store_recovers_after_infra_autostart(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = {"count": 0}

    async def flaky_connect(self) -> None:
        calls["count"] += 1
        if calls["count"] == 1:
            raise RuntimeError("redis down")
        self._client = object()

    async def fake_ensure(_services: list[str], **_kwargs: object) -> bool:
        return True

    monkeypatch.setattr(StateStore, "connect", flaky_connect)
    monkeypatch.setattr(state_store_module, "ensure_infra_services", fake_ensure)
    monkeypatch.setattr(state_store_module, "_state_store", None)

    store = await get_state_store()
    assert isinstance(store, StateStore)
    assert calls["count"] == 2


@pytest.mark.asyncio
async def test_get_state_store_reconnects_existing_store_after_autostart(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = StateStore()
    store._client = FakeRedisClientDown()

    async def fake_connect(self) -> None:
        self._client = FakeRedisClientHealthy()

    async def fake_ensure(_services: list[str], **_kwargs: object) -> bool:
        return True

    monkeypatch.setattr(StateStore, "connect", fake_connect)
    monkeypatch.setattr(state_store_module, "ensure_infra_services", fake_ensure)
    monkeypatch.setattr(state_store_module, "_state_store", store)

    result = await get_state_store()
    assert isinstance(result, StateStore)
    assert result is store
