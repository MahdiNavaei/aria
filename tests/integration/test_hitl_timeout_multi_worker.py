from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore
from aria.hitl.timeout_worker import HITLTimeoutWorkerRuntimeConfig, HITLTimeoutWorkerService


@pytest.mark.integration
@pytest.mark.asyncio
async def test_multi_worker_single_leader_single_expiration_event(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = InMemoryStateStore()
    now_ts = datetime.now(UTC).timestamp()
    session_id = "sess-multi-worker"
    await store.set_session_state(
        f"hitl:{session_id}",
        {
            "status": "pending",
            "decision_state": "waiting",
            "trace_id": "trace-multi",
            "request": {"request_id": "req-multi"},
            "expires_at": now_ts - 1,
        },
    )
    await store.hitl_pending_add(session_id, expires_at=now_ts - 1)

    emitted: list[dict] = []

    async def _capture_emit(_event_type, payload, metadata=None):  # noqa: ANN001, ANN202
        emitted.append({"payload": payload, "metadata": metadata or {}})
        return "evt-id"

    monkeypatch.setattr("aria.hitl.timeout_worker.get_state_store", AsyncMock(return_value=store))
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", AsyncMock(side_effect=_capture_emit))

    config = HITLTimeoutWorkerRuntimeConfig(
        enabled_in_api=True,
        dedicated_worker_enabled=True,
        poll_interval_seconds=1,
        batch_size=10,
        leader_lock_name="hitl-timeout-leader-integration",
        leader_lock_ttl_seconds=5,
        leader_renew_interval_seconds=1,
        jitter_ms=0,
    )
    workers = [HITLTimeoutWorkerService(config, run_mode="api") for _ in range(4)]
    await asyncio.gather(*(worker.run_once() for worker in workers))

    state = await store.get_session_state(f"hitl:{session_id}")
    assert state is not None
    assert state.get("status") == "expired"
    assert len(emitted) == 1
    assert emitted[0]["payload"]["session_id"] == session_id
