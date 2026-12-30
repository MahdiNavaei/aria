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


@pytest.mark.integration
async def test_real_redis_scoped_action_grant_consumption_is_atomic(state_store):
    from time import time
    from uuid import uuid4

    from aria.core.hand.guards.scoped_action_approval import (
        REVIEW_KIND,
        get_scoped_action_approvals,
    )
    from aria.core.task_scope import task_runtime_scope

    sid = f"grant-test-{uuid4()}"
    await state_store.set_session_state(sid, {"owner_id": "alice"})
    async with task_runtime_scope(sid, "alice"):
        approvals = get_scoped_action_approvals()
        ctx = await approvals.issue(step_id="test", capability="web.click", observed_url="https://example.com", parameters={"selector": "#view"})
        binding = ctx["scoped_action_binding"]
        record = {"owner_id": "alice", "status": "responded", "decision_state": "approved",
                  "expires_at": time() + 30,
                  "request": {"request_id": "request", "reason": REVIEW_KIND, "context": ctx},
                  "response": {"action": "approve", "request_id": "request"}}
        kwargs = dict(request_id="request", step_id="test", capability="web.click",
                      observed_url="https://example.com", parameters={"selector": "#view"})
        for malformed in ("1e99", True):
            await state_store.set_session_state(f"hitl:{sid}", {**record, "expires_at": malformed})
            assert not await approvals.ready(state_store, **kwargs)
            assert not await state_store.consume_scoped_action_approval(sid, "request", "alice", binding)
        await state_store.set_session_state(f"hitl:{sid}", record)
        assert await approvals.ready(state_store, **kwargs)
        assert await approvals.ready(state_store, **kwargs)
        assert "scoped_action_consumed" not in await state_store.get_session_state(f"hitl:{sid}")
        assert not await state_store.consume_scoped_action_approval(sid, "request", "alice", {**binding, "step_id": "forged"})
        results = await asyncio.gather(*(state_store.consume_scoped_action_approval(sid, "request", "alice", binding) for _ in range(5)))
        assert results.count(True) == 1
        assert not await approvals.ready(state_store, **kwargs)
        record = await state_store.get_session_state(f"hitl:{sid}")
        assert record["scoped_action_consumed"] == "request"


@pytest.mark.integration
async def test_real_redis_private_preview_requires_server_verified_ack(state_store):
    from time import time
    from uuid import uuid4

    from aria.core.hand.guards.scoped_action_approval import (
        REVIEW_KIND,
        get_scoped_action_approvals,
    )
    from aria.core.task_scope import task_runtime_scope

    sid = f"private-preview-{uuid4()}"
    await state_store.set_session_state(sid, {"owner_id": "alice"})
    async with task_runtime_scope(sid, "alice"):
        approvals = get_scoped_action_approvals()
        params = {"selector": "Name", "value": "synthetic", "review_target_id": "preview-id"}
        ctx = await approvals.issue(step_id="test", capability="web.fill", observed_url="https://example.com", parameters=params, review_preview_id="preview-id")
        binding = ctx["scoped_action_binding"]
        record = {"owner_id": "alice", "status": "responded", "decision_state": "approved", "expires_at": time() + 30,
                  "request": {"request_id": "request", "reason": REVIEW_KIND, "context": ctx},
                  "response": {"action": "approve", "request_id": "request"}}
        kwargs = dict(request_id="request", step_id="test", capability="web.fill", observed_url="https://example.com", parameters=params)
        await state_store.set_session_state(f"hitl:{sid}", record)
        assert not await approvals.ready(state_store, **kwargs)
        assert not await state_store.consume_scoped_action_approval(sid, "request", "alice", binding)
        record["response"]["scoped_preview_verified"] = "wrong"
        await state_store.set_session_state(f"hitl:{sid}", record)
        assert not await state_store.consume_scoped_action_approval(sid, "request", "alice", binding)
        # Synthetic trusted server response; actual HTTP owner proof is tested in the real Chromium E2E.
        record["response"]["scoped_preview_verified"] = "preview-id"
        await state_store.set_session_state(f"hitl:{sid}", record)
        assert await approvals.ready(state_store, **kwargs)
        assert await state_store.consume_scoped_action_approval(sid, "request", "alice", binding)
        assert not await approvals.ready(state_store, **kwargs)
