from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore
from aria.hitl.timeout_worker import HITLTimeoutWorkerRuntimeConfig, HITLTimeoutWorkerService


@pytest.mark.integration
@pytest.mark.asyncio
async def test_hitl_multi_worker_no_double_terminal_move(monkeypatch: pytest.MonkeyPatch) -> None:
    store = InMemoryStateStore()
    now_ts = datetime.now(UTC).timestamp()
    session_id = "sess-no-double-move"
    await store.set_session_state(
        f"hitl:{session_id}",
        {
            "status": "pending",
            "decision_state": "waiting",
            "request": {"request_id": "req-no-double"},
            "trace_id": "trace-no-double",
            "expires_at": now_ts - 1,
            "version": 0,
        },
    )
    await store.hitl_pending_add(session_id, expires_at=now_ts - 1)

    events: list[dict] = []

    async def _capture_emit(_event_type, payload, metadata=None):  # noqa: ANN001, ANN202
        events.append({"payload": payload, "metadata": metadata or {}})
        return "evt"

    monkeypatch.setattr("aria.hitl.timeout_worker.get_state_store", AsyncMock(return_value=store))
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", AsyncMock(side_effect=_capture_emit))

    config = HITLTimeoutWorkerRuntimeConfig(
        enabled_in_api=True,
        dedicated_worker_enabled=True,
        poll_interval_seconds=1,
        batch_size=8,
        leader_lock_name="hitl-phase1-leader-lock",
        leader_lock_ttl_seconds=5,
        leader_renew_interval_seconds=1,
        jitter_ms=0,
    )
    workers = [HITLTimeoutWorkerService(config, run_mode="api") for _ in range(6)]
    await asyncio.gather(*(worker.run_once() for worker in workers))

    state = await store.get_session_state(f"hitl:{session_id}")
    assert state is not None
    assert state.get("status") == "expired"
    assert len(events) == 1


@pytest.mark.integration
async def test_real_redis_expiry_is_generation_bound_and_due(state_store):
    from uuid import uuid4

    sid = f"hitl-generation-{uuid4()}"
    now = datetime.now(UTC).timestamp()
    await state_store.set_session_state(f"hitl:{sid}", {"status": "pending", "decision_state": "waiting",
        "request": {"request_id": "current"}, "expires_at": now + 30})
    await state_store.hitl_pending_add(sid, expires_at=now + 30)
    stale = await state_store.hitl_expire_if_pending(sid, now + 60, expected_request_id="stale")
    assert not stale["changed"] and stale["reason"] == "request_id_mismatch"
    early = await state_store.hitl_expire_if_pending(sid, now)
    assert not early["changed"] and early["reason"] == "not_due"
    assert (await state_store.get_session_state(f"hitl:{sid}"))["status"] == "pending"
    expired = await state_store.hitl_expire_if_pending(sid, now + 60, expected_request_id="current")
    assert expired["changed"] and expired["reason"] == "expired"
