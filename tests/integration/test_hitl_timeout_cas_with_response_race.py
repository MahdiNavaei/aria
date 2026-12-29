from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore
from aria.core.brain.nodes.hitl import submit_hitl_response


@pytest.mark.integration
@pytest.mark.asyncio
async def test_timeout_and_human_response_race_resolves_once(monkeypatch: pytest.MonkeyPatch) -> None:
    store = InMemoryStateStore()
    now_ts = datetime.now(UTC).timestamp()
    session_id = "sess-race-hitl"
    await store.set_session_state(
        f"hitl:{session_id}",
        {
            "status": "pending",
            "decision_state": "waiting",
            "trace_id": "trace-race",
            "request": {"request_id": "req-race"},
            "expires_at": now_ts - 1,
        },
    )
    await store.hitl_pending_add(session_id, expires_at=now_ts - 1)

    monkeypatch.setattr("aria.core.brain.nodes.hitl.get_state_store", AsyncMock(return_value=store))

    expire_task = asyncio.create_task(store.hitl_expire_if_pending(session_id, now_ts))
    respond_task = asyncio.create_task(
        submit_hitl_response(
            session_id,
            {"action": "approve", "request_id": "req-race"},
        ),
    )
    expire_outcome, respond_applied = await asyncio.gather(expire_task, respond_task)

    state = await store.get_session_state(f"hitl:{session_id}")
    assert state is not None
    changed_values = [bool(expire_outcome.get("changed")), bool(respond_applied)]
    assert sorted(changed_values) == [False, True]
    assert state.get("status") in {"expired", "responded"}
