from __future__ import annotations

import asyncio

import pytest
from redis.exceptions import RedisError

import aria.adapters.redis.state_store as state_store_module
from aria.adapters.redis.state_store import StateStore


class _FlakyRedisClient:
    def __init__(self, fail_times: int) -> None:
        self.fail_times = fail_times
        self.calls = 0

    async def get(self, _key: str) -> str:
        self.calls += 1
        if self.calls <= self.fail_times:
            raise RedisError("transient")
        return "ok"


class _FakeBreaker:
    def allow_request(self) -> bool:
        return True

    def record_success(self) -> None:
        return

    def record_failure(self) -> None:
        return


@pytest.mark.asyncio
async def test_execute_retry_policy_is_bounded(monkeypatch: pytest.MonkeyPatch) -> None:
    store = StateStore()
    store._client = _FlakyRedisClient(fail_times=2)
    store.settings.retry_max_attempts = 4
    store.settings.retry_base_delay_seconds = 0.01
    store.settings.retry_max_delay_seconds = 0.02
    store.settings.retry_jitter_ratio = 0.0

    delays: list[float] = []

    async def _fake_sleep(delay: float) -> None:
        delays.append(float(delay))

    monkeypatch.setattr(state_store_module, "get_circuit_breaker", lambda _name: _FakeBreaker())
    monkeypatch.setattr(asyncio, "sleep", _fake_sleep)

    result = await store._execute("get", "k", retry_profile="default")
    assert result == "ok"
    assert store._client.calls == 3
    assert len(delays) == 2
    assert max(delays) <= 0.02


@pytest.mark.asyncio
async def test_lock_renew_retry_profile_fails_fast(monkeypatch: pytest.MonkeyPatch) -> None:
    store = StateStore()
    store._client = _FlakyRedisClient(fail_times=5)
    store.settings.lock_retry_max_attempts = 1
    store.settings.lock_retry_base_delay_seconds = 0.01
    store.settings.lock_retry_max_delay_seconds = 0.01
    store.settings.lock_retry_jitter_ratio = 0.0

    delays: list[float] = []

    async def _fake_sleep(delay: float) -> None:
        delays.append(float(delay))

    monkeypatch.setattr(state_store_module, "get_circuit_breaker", lambda _name: _FakeBreaker())
    monkeypatch.setattr(asyncio, "sleep", _fake_sleep)

    with pytest.raises(RedisError):
        await store._execute("get", "k", retry_profile="lock_renew")

    assert store._client.calls == 1
    assert delays == []
