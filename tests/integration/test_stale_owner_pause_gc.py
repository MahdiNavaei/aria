from __future__ import annotations

from datetime import UTC, datetime

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore


@pytest.mark.integration
@pytest.mark.asyncio
async def test_stale_owner_transition_rejected_by_fencing() -> None:
    store = InMemoryStateStore()
    session_id = "sess-stale-owner"
    now_ts = datetime.now(UTC).timestamp()
    await store.set_session_state(
        f"hitl:{session_id}",
        {
            "status": "pending",
            "decision_state": "waiting",
            "request": {"request_id": "req-stale-owner"},
            "expires_at": now_ts - 1,
            "version": 1,
            "fencing_token": 6,
        },
    )
    await store.hitl_pending_add(session_id, expires_at=now_ts - 1)

    stale = await store.hitl_expire_if_pending(
        session_id,
        now_ts,
        transition_id="expire:stale-owner",
        fencing_token=5,
    )
    assert stale["changed"] is False
    assert stale["reason"] == "stale_fencing"
