from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore
from aria.hitl.timeout_worker import (
    HITLTimeoutWorkerRuntimeConfig,
    HITLTimeoutWorkerService,
)


@pytest.mark.asyncio
async def test_atomic_expire_single_winner_and_single_event(monkeypatch: pytest.MonkeyPatch) -> None:
    store = InMemoryStateStore()
    now_ts = datetime.now(UTC).timestamp()
    session_id = "timeout-atomic-1"
    await store.set_session_state(
        f"hitl:{session_id}",
        {
            "status": "pending",
            "decision_state": "waiting",
            "request": {"request_id": "req-atomic"},
            "trace_id": "trace-atomic",
            "expires_at": now_ts - 1,
        },
    )
    await store.hitl_pending_add(session_id, expires_at=now_ts - 1)

    emitted: list[dict] = []

    async def _capture_emit(_event_type, payload, metadata=None):  # noqa: ANN001, ANN202
        emitted.append({"payload": payload, "metadata": metadata or {}})
        return "evt-1"

    monkeypatch.setattr("aria.hitl.timeout_worker.get_state_store", AsyncMock(return_value=store))
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", AsyncMock(side_effect=_capture_emit))

    config = HITLTimeoutWorkerRuntimeConfig(
        enabled_in_api=True,
        dedicated_worker_enabled=True,
        poll_interval_seconds=1,
        batch_size=32,
        leader_lock_name="hitl-timeout-lock",
        leader_lock_ttl_seconds=10,
        leader_renew_interval_seconds=2,
        jitter_ms=0,
    )
    worker_a = HITLTimeoutWorkerService(config, run_mode="api")
    worker_b = HITLTimeoutWorkerService(config, run_mode="api")

    await asyncio.gather(worker_a.run_once(), worker_b.run_once())

    state = await store.get_session_state(f"hitl:{session_id}")
    assert state is not None
    assert state.get("status") == "expired"
    assert len(emitted) == 1
    assert emitted[0]["payload"]["session_id"] == session_id

