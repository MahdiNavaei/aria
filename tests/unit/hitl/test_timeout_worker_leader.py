from __future__ import annotations

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore
from aria.hitl.timeout_worker import HITLTimeoutWorkerRuntimeConfig, HITLTimeoutWorkerService


@pytest.mark.asyncio
async def test_only_one_worker_can_hold_leader_lock() -> None:
    store = InMemoryStateStore()
    config = HITLTimeoutWorkerRuntimeConfig(
        enabled_in_api=True,
        dedicated_worker_enabled=True,
        poll_interval_seconds=1,
        batch_size=16,
        leader_lock_name="hitl-leader-lock",
        leader_lock_ttl_seconds=5,
        leader_renew_interval_seconds=1,
        jitter_ms=0,
    )
    worker_a = HITLTimeoutWorkerService(config, run_mode="api")
    worker_b = HITLTimeoutWorkerService(config, run_mode="api")

    now_ts = 1000.0
    assert await worker_a._acquire_or_renew_leader(store, now_ts) is True  # noqa: SLF001
    assert await worker_b._acquire_or_renew_leader(store, now_ts) is False  # noqa: SLF001


@pytest.mark.asyncio
async def test_leader_loss_is_detected_on_failed_renewal() -> None:
    store = InMemoryStateStore()
    config = HITLTimeoutWorkerRuntimeConfig(
        enabled_in_api=True,
        dedicated_worker_enabled=True,
        poll_interval_seconds=1,
        batch_size=16,
        leader_lock_name="hitl-leader-lock-loss",
        leader_lock_ttl_seconds=4,
        leader_renew_interval_seconds=1,
        jitter_ms=0,
    )
    worker = HITLTimeoutWorkerService(config, run_mode="api")
    assert await worker._acquire_or_renew_leader(store, 10.0) is True  # noqa: SLF001

    # Simulate external lock loss before renewal.
    await store.release_lock_with_owner("hitl-leader-lock-loss", worker._leader_owner)  # noqa: SLF001
    # First renew failure is treated as transient; demotion occurs on consecutive failures.
    assert await worker._acquire_or_renew_leader(store, 20.0) is True  # noqa: SLF001
    assert await worker._acquire_or_renew_leader(store, 21.0) is False  # noqa: SLF001


@pytest.mark.asyncio
async def test_worker_stops_processing_when_leader_is_lost(monkeypatch: pytest.MonkeyPatch) -> None:
    store = InMemoryStateStore()
    session_id = "sess-leader-loss-stop"
    await store.set_session_state(
        f"hitl:{session_id}",
        {
            "status": "pending",
            "decision_state": "waiting",
            "request": {"request_id": "req-loss"},
            "expires_at": 1.0,
        },
    )
    await store.hitl_pending_add(session_id, expires_at=1.0)

    config = HITLTimeoutWorkerRuntimeConfig(
        enabled_in_api=True,
        dedicated_worker_enabled=True,
        poll_interval_seconds=1,
        batch_size=16,
        leader_lock_name="hitl-leader-lock-stop",
        leader_lock_ttl_seconds=4,
        leader_renew_interval_seconds=1,
        leader_renew_consecutive_failures_before_demote=1,
        leader_renew_jitter_ratio=0.0,
        jitter_ms=0,
    )
    worker = HITLTimeoutWorkerService(config, run_mode="api")
    assert await worker._acquire_or_renew_leader(store, 10.0) is True  # noqa: SLF001

    # Force lock loss before the next renew attempt.
    await store.release_lock_with_owner("hitl-leader-lock-stop", worker._leader_owner)  # noqa: SLF001
    events: list[str] = []
    original_log_worker_event = worker._log_worker_event  # noqa: SLF001

    def _capture_event(level: str, event_code: str, **context) -> None:  # noqa: ANN001
        _ = level, context
        events.append(event_code)
        original_log_worker_event(level, event_code, **context)

    monkeypatch.setattr(worker, "_log_worker_event", _capture_event)

    async def _fake_server_time() -> float:
        return 20.0

    monkeypatch.setattr(store, "get_server_time", _fake_server_time)

    result = await worker.run_once()
    state = await store.get_session_state(f"hitl:{session_id}")

    assert result["leader"] is False
    assert result["processed"] == 0
    assert state is not None
    assert state.get("status") == "pending"
    assert "HITL_TIMEOUT_WORKER_LEADER_LOST" in events


@pytest.mark.asyncio
async def test_leader_renew_uses_safe_half_ttl_window() -> None:
    store = InMemoryStateStore()
    config = HITLTimeoutWorkerRuntimeConfig(
        enabled_in_api=True,
        dedicated_worker_enabled=True,
        poll_interval_seconds=1,
        batch_size=8,
        leader_lock_name="hitl-leader-safe-window",
        leader_lock_ttl_seconds=10,
        leader_renew_interval_seconds=9,
        leader_renew_jitter_ratio=0.0,
        jitter_ms=0,
    )
    worker = HITLTimeoutWorkerService(config, run_mode="api")
    assert await worker._acquire_or_renew_leader(store, 100.0) is True  # noqa: SLF001
    # Renewal must not be scheduled later than TTL*0.5.
    assert worker._next_renew_due_ts <= 105.0  # noqa: SLF001
