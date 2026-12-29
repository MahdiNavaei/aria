from __future__ import annotations

from datetime import UTC, datetime

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore


@pytest.mark.asyncio
async def test_stale_fencing_is_rejected() -> None:
    store = InMemoryStateStore()
    session_id = "sess-fencing-stale"
    now_ts = datetime.now(UTC).timestamp()
    await store.set_session_state(
        f"hitl:{session_id}",
        {
            "status": "pending",
            "decision_state": "waiting",
            "request": {"request_id": "req-stale"},
            "fencing_token": 10,
            "version": 1,
            "expires_at": now_ts - 1,
        },
    )
    await store.hitl_pending_add(session_id, expires_at=now_ts - 1)

    outcome = await store.hitl_expire_if_pending(
        session_id,
        now_ts,
        transition_id="expire:stale",
        fencing_token=9,
    )
    assert outcome["changed"] is False
    assert outcome["reason"] == "stale_fencing"


@pytest.mark.asyncio
async def test_monotonic_fencing_is_accepted() -> None:
    store = InMemoryStateStore()
    session_id = "sess-fencing-accept"
    now_ts = datetime.now(UTC).timestamp()
    await store.set_session_state(
        f"hitl:{session_id}",
        {
            "status": "pending",
            "decision_state": "waiting",
            "request": {"request_id": "req-ok"},
            "fencing_token": 3,
            "version": 0,
            "expires_at": now_ts - 1,
        },
    )
    await store.hitl_pending_add(session_id, expires_at=now_ts - 1)

    outcome = await store.hitl_expire_if_pending(
        session_id,
        now_ts,
        transition_id="expire:ok",
        fencing_token=4,
    )
    assert outcome["changed"] is True
    assert outcome["reason"] == "expired"
    state = await store.get_session_state(f"hitl:{session_id}")
    assert state is not None
    assert int(state.get("fencing_token", 0)) == 4
