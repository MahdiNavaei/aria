from __future__ import annotations

import pytest

from aria.hitl.timeout_worker import HITLTimeoutWorkerRuntimeConfig, HITLTimeoutWorkerService


class _TimeAwareStore:
    def __init__(self) -> None:
        self.now_used: float | None = None

    async def get_server_time(self) -> float:
        return 1234.5

    async def acquire_lock_with_owner(self, name: str, owner: str, ttl: int) -> bool:  # noqa: ARG002
        return True

    async def renew_lock(self, name: str, owner: str, ttl: int) -> bool:  # noqa: ARG002
        return True

    async def hitl_pending_due(self, now_ts: float, limit: int = 100) -> list[str]:  # noqa: ARG002
        self.now_used = float(now_ts)
        return []


@pytest.mark.asyncio
async def test_timeout_worker_prefers_store_server_time(monkeypatch: pytest.MonkeyPatch) -> None:
    store = _TimeAwareStore()

    async def _fake_get_state_store() -> _TimeAwareStore:
        return store

    monkeypatch.setattr("aria.hitl.timeout_worker.get_state_store", _fake_get_state_store)

    config = HITLTimeoutWorkerRuntimeConfig(
        enabled_in_api=True,
        dedicated_worker_enabled=True,
        poll_interval_seconds=1,
        batch_size=8,
        leader_lock_name="hitl-time-source-lock",
        leader_lock_ttl_seconds=10,
        leader_renew_interval_seconds=3,
        leader_renew_jitter_ratio=0.0,
        jitter_ms=0,
    )
    worker = HITLTimeoutWorkerService(config, run_mode="api")
    result = await worker.run_once()

    assert result["leader"] is True
    assert store.now_used == pytest.approx(1234.5)
