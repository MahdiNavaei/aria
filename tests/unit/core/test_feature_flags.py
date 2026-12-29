from __future__ import annotations

import time

import pytest

from aria.core.config.feature_flags import FeatureFlagManager


def test_feature_flags_enable_disable() -> None:
    manager = FeatureFlagManager()
    try:
        updated = manager.enable("FEATURE_A_B_TESTING")
        assert updated.enabled is True
        assert manager.is_enabled("FEATURE_A_B_TESTING") is True

        updated = manager.disable("FEATURE_A_B_TESTING")
        assert updated.enabled is False
        assert manager.is_enabled("FEATURE_A_B_TESTING") is False
    finally:
        manager.close()


def test_feature_flags_rollout_is_deterministic() -> None:
    manager = FeatureFlagManager()
    try:
        manager.set_flag("FEATURE_A_B_TESTING", enabled=True, rollout_percent=10)

        first = manager.is_enabled("FEATURE_A_B_TESTING", subject_id="user-123")
        second = manager.is_enabled("FEATURE_A_B_TESTING", subject_id="user-123")
        assert first == second
    finally:
        manager.close()


def test_feature_flags_env_override(monkeypatch) -> None:  # noqa: ANN001
    manager = FeatureFlagManager()
    try:
        manager.set_flag("FEATURE_A_B_TESTING", enabled=False)

        monkeypatch.setenv("ARIA_FLAG_FEATURE_A_B_TESTING", "true")
        assert manager.is_enabled("FEATURE_A_B_TESTING") is True
    finally:
        manager.close()


@pytest.mark.asyncio
async def test_feature_flags_redis_failure_logs_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manager = FeatureFlagManager()
    try:
        class FailingRedis:
            async def get(self, key: str) -> None:
                _ = key
                msg = "redis down"
                raise RuntimeError(msg)

        async def _fake_get_redis() -> FailingRedis:
            return FailingRedis()

        monkeypatch.setattr(manager, "_get_redis", _fake_get_redis)
        warning_calls = {"count": 0}

        def _fake_warning(*args, **kwargs) -> None:  # noqa: ANN002, ANN003
            _ = args, kwargs
            warning_calls["count"] += 1

        monkeypatch.setattr("aria.core.config.feature_flags.logger.warning", _fake_warning)

        await manager._load_from_redis()
        await manager._load_from_redis()

        assert warning_calls["count"] == 1
        assert manager._redis_available is False
        assert manager._redis_retry_after > 0
    finally:
        manager.close()


@pytest.mark.asyncio
async def test_feature_flags_redis_retry_cooldown_short_circuits() -> None:
    manager = FeatureFlagManager()
    try:
        manager._redis_available = False
        manager._redis_retry_after = time.monotonic() + 30
        redis_client = await manager._get_redis()
        assert redis_client is None
        assert manager._redis_available is False
    finally:
        manager.close()


@pytest.mark.asyncio
async def test_feature_flags_redis_recovery_logged_after_success(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manager = FeatureFlagManager()
    try:
        class HealthyRedis:
            async def get(self, key: str) -> None:
                _ = key
                return None

        async def _fake_get_redis() -> HealthyRedis:
            return HealthyRedis()

        manager._redis_warned_once = True
        monkeypatch.setattr(manager, "_get_redis", _fake_get_redis)

        info_calls = {"count": 0}

        def _fake_info(*args, **kwargs) -> None:  # noqa: ANN002, ANN003
            _ = args, kwargs
            info_calls["count"] += 1

        monkeypatch.setattr("aria.core.config.feature_flags.logger.info", _fake_info)

        await manager._load_from_redis()

        assert info_calls["count"] == 1
        assert manager._redis_warned_once is False
    finally:
        manager.close()


@pytest.mark.asyncio
async def test_feature_flags_reload_if_stale_throttles(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manager = FeatureFlagManager()
    try:
        calls = {"count": 0}

        async def _fake_load_from_redis() -> None:
            calls["count"] += 1

        monkeypatch.setattr(manager, "_load_from_redis", _fake_load_from_redis)
        monkeypatch.setattr(manager, "_load_from_disk", lambda: None)

        manager._last_reload_at = 0.0
        await manager.reload_if_stale()
        assert calls["count"] == 1

        await manager.reload_if_stale()
        assert calls["count"] == 1

        await manager.reload_if_stale(force=True)
        assert calls["count"] == 2
    finally:
        manager.close()
