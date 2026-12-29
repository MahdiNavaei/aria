from __future__ import annotations

import asyncio
from datetime import UTC, datetime

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore, StateStore


@pytest.mark.asyncio
async def test_expire_if_pending_has_single_winner_under_concurrency() -> None:
    store = InMemoryStateStore()
    session_id = "sess-expire-strict"
    now_ts = datetime.now(UTC).timestamp()
    await store.set_session_state(
        f"hitl:{session_id}",
        {
            "status": "pending",
            "decision_state": "waiting",
            "request": {"request_id": "req-expire"},
            "version": 0,
            "expires_at": now_ts - 1,
        },
    )
    await store.hitl_pending_add(session_id, expires_at=now_ts - 1)

    first, second = await asyncio.gather(
        store.hitl_expire_if_pending(session_id, now_ts, transition_id="expire:1", fencing_token=1),
        store.hitl_expire_if_pending(session_id, now_ts, transition_id="expire:2", fencing_token=2),
    )
    changed = sorted([bool(first["changed"]), bool(second["changed"])])
    assert changed == [False, True]


@pytest.mark.asyncio
async def test_respond_if_waiting_has_single_winner_under_concurrency() -> None:
    store = InMemoryStateStore()
    session_id = "sess-respond-strict"
    now_ts = datetime.now(UTC).timestamp()
    await store.set_session_state(
        f"hitl:{session_id}",
        {
            "status": "pending",
            "decision_state": "waiting",
            "request": {"request_id": "req-respond"},
            "version": 0,
            "expires_at": now_ts + 30,
        },
    )
    await store.hitl_pending_add(session_id, expires_at=now_ts + 30)

    first, second = await asyncio.gather(
        store.hitl_respond_if_waiting(
            session_id=session_id,
            request_id="req-respond",
            response={"action": "approve", "request_id": "req-respond"},
            responded_at=datetime.now(UTC).isoformat(),
            transition_id="resp:1",
            fencing_token=1,
        ),
        store.hitl_respond_if_waiting(
            session_id=session_id,
            request_id="req-respond",
            response={"action": "approve", "request_id": "req-respond"},
            responded_at=datetime.now(UTC).isoformat(),
            transition_id="resp:2",
            fencing_token=2,
        ),
    )
    changed = sorted([bool(first["changed"]), bool(second["changed"])])
    assert changed == [False, True]


@pytest.mark.asyncio
async def test_terminal_transition_is_once_with_transition_dedupe_reason() -> None:
    store = InMemoryStateStore()
    session_id = "sess-dedupe"
    now_ts = datetime.now(UTC).timestamp()
    await store.set_session_state(
        f"hitl:{session_id}",
        {
            "status": "pending",
            "decision_state": "waiting",
            "request": {"request_id": "req-dedupe"},
            "version": 0,
            "expires_at": now_ts - 1,
        },
    )
    await store.hitl_pending_add(session_id, expires_at=now_ts - 1)

    first = await store.hitl_expire_if_pending(
        session_id,
        now_ts,
        transition_id="expire:dedupe",
        fencing_token=1,
    )
    second = await store.hitl_expire_if_pending(
        session_id,
        now_ts + 1,
        transition_id="expire:dedupe",
        fencing_token=1,
    )
    assert first["changed"] is True
    assert second["changed"] is False
    assert second["reason"] == "transition_duplicate"


@pytest.mark.asyncio
async def test_respond_if_waiting_expires_before_accepting_late_approval() -> None:
    store = InMemoryStateStore()
    session_id = "sess-respond-expired"
    now_ts = datetime.now(UTC).timestamp()
    await store.set_session_state(
        f"hitl:{session_id}",
        {
            "status": "pending",
            "decision_state": "waiting",
            "request": {"request_id": "req-expired"},
            "version": 0,
            "expires_at": now_ts - 1,
        },
    )
    await store.hitl_pending_add(session_id, expires_at=now_ts - 1)

    result = await store.hitl_respond_if_waiting(
        session_id=session_id,
        request_id="req-expired",
        response={"action": "approve", "request_id": "req-expired"},
        responded_at=datetime.now(UTC).isoformat(),
        transition_id="resp:expired",
    )

    persisted = await store.get_session_state(f"hitl:{session_id}")
    assert result["changed"] is False
    assert result["reason"] == "expired"
    assert persisted["status"] == "expired"
    assert persisted["decision_state"] == "expired"


@pytest.mark.asyncio
async def test_redis_hitl_response_supplies_lua_expiry_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    store = StateStore()
    captured: dict[str, object] = {}

    async def _execute(*args: object) -> str:
        captured["args"] = args
        return '{"changed":false,"reason":"missing"}'

    monkeypatch.setattr(store, "_execute", _execute)
    result = await store.hitl_respond_if_waiting(
        session_id="redis-clock-test",
        request_id="request-1",
        response={"action": "approve", "request_id": "request-1"},
        responded_at=datetime.now(UTC).isoformat(),
    )
    args = captured["args"]
    assert isinstance(args, tuple)
    assert len(args) == 14
    assert isinstance(args[-1], float)
    assert result["changed"] is False
