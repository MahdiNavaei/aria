from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore
from aria.core.brain.nodes.hitl import submit_hitl_response


@pytest.mark.integration
@pytest.mark.asyncio
async def test_phase01_race_approve_vs_timeout_single_winner(monkeypatch: pytest.MonkeyPatch) -> None:
    store = InMemoryStateStore()
    now_ts = datetime.now(UTC).timestamp()
    session_id = "phase1-race-approve-timeout"
    await store.set_session_state(
        f"hitl:{session_id}",
        {
            "status": "pending",
            "decision_state": "waiting",
            "request": {"request_id": "req-race"},
            "trace_id": "trace-race",
            "expires_at": now_ts - 1,
        },
    )
    await store.hitl_pending_add(session_id, expires_at=now_ts - 1)

    monkeypatch.setattr("aria.core.brain.nodes.hitl.get_state_store", AsyncMock(return_value=store))
    expire_task = asyncio.create_task(store.hitl_expire_if_pending(session_id, now_ts))
    approve_task = asyncio.create_task(
        submit_hitl_response(session_id, {"action": "approve", "request_id": "req-race"}),
    )
    expire_outcome, approve_applied = await asyncio.gather(expire_task, approve_task)

    state = await store.get_session_state(f"hitl:{session_id}")
    assert state is not None
    assert sorted([bool(expire_outcome.get("changed")), bool(approve_applied)]) == [False, True]
    assert state.get("status") in {"expired", "responded"}


@pytest.mark.integration
@pytest.mark.asyncio
async def test_phase01_reject_is_irreversible_after_first_apply(monkeypatch: pytest.MonkeyPatch) -> None:
    store = InMemoryStateStore()
    session_id = "phase1-reject-irreversible"
    await store.set_session_state(
        f"hitl:{session_id}",
        {
            "status": "pending",
            "decision_state": "waiting",
            "request": {"request_id": "req-reject"},
            "trace_id": "trace-reject",
        },
    )
    await store.hitl_pending_add(session_id, expires_at=datetime.now(UTC).timestamp() + 30)
    monkeypatch.setattr("aria.core.brain.nodes.hitl.get_state_store", AsyncMock(return_value=store))

    first = await submit_hitl_response(
        session_id,
        {"action": "reject", "request_id": "req-reject"},
    )
    second = await submit_hitl_response(
        session_id,
        {"action": "approve", "request_id": "req-reject"},
    )

    state = await store.get_session_state(f"hitl:{session_id}")
    assert state is not None
    assert first is True
    assert second is False
    assert state.get("status") == "responded"
    assert state.get("decision_state") == "rejected"
