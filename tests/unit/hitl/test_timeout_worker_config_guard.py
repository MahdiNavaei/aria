from __future__ import annotations

from types import SimpleNamespace

import pytest

from aria.hitl.timeout_worker import _build_runtime_config


def _build_settings(*, env: str, ttl: int, renew: int, renew_jitter: float = 0.1):
    worker_cfg = SimpleNamespace(
        enabled_in_api=True,
        dedicated_worker_enabled=True,
        poll_interval_seconds=1,
        batch_size=16,
        leader_lock_name="hitl-lock",
        leader_lock_ttl_seconds=ttl,
        leader_renew_interval_seconds=renew,
        leader_renew_jitter_ratio=renew_jitter,
        jitter_ms=0,
    )
    api_cfg = SimpleNamespace(hitl_timeout_worker=worker_cfg)
    return SimpleNamespace(env=env, api=api_cfg)


def test_timeout_worker_invalid_timing_fails_fast_in_production(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = _build_settings(env="production", ttl=10, renew=6)
    monkeypatch.setattr("aria.hitl.timeout_worker.get_settings", lambda: settings)

    with pytest.raises(RuntimeError, match="Invalid HITL timeout worker config"):
        _build_runtime_config(run_mode="api")


def test_timeout_worker_invalid_timing_auto_corrects_in_development(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = _build_settings(env="development", ttl=10, renew=6)
    monkeypatch.setattr("aria.hitl.timeout_worker.get_settings", lambda: settings)

    config = _build_runtime_config(run_mode="api")
    assert config.leader_lock_ttl_seconds == 10
    assert config.leader_renew_interval_seconds == 4
