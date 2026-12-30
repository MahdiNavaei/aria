from __future__ import annotations

import asyncio
from datetime import UTC, datetime

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore


@pytest.mark.asyncio
async def test_hitl_expire_if_pending_concurrent_single_winner() -> None:
    store = InMemoryStateStore()
    session_id = "sess-hitl-atomic"
    key = f"hitl:{session_id}"
    now_ts = datetime.now(UTC).timestamp()

    await store.set_session_state(
        key,
        {
            "status": "pending",
            "decision_state": "waiting",
            "request": {"request_id": "req-1"},
            "trace_id": "trace-1",
            "expires_at": now_ts - 1,
        },
    )
    await store.hitl_pending_add(session_id, expires_at=now_ts - 1)

    first, second = await asyncio.gather(
        store.hitl_expire_if_pending(session_id, now_ts),
        store.hitl_expire_if_pending(session_id, now_ts),
    )

    assert sorted([bool(first.get("changed")), bool(second.get("changed"))]) == [False, True]
    persisted = await store.get_session_state(key)
    assert persisted is not None
    assert persisted.get("status") == "expired"
    assert persisted.get("decision_state") == "expired"
    assert await store.hitl_pending_count() == 0


@pytest.mark.asyncio
async def test_hitl_respond_if_waiting_rejects_request_id_mismatch() -> None:
    store = InMemoryStateStore()
    session_id = "sess-hitl-response"
    key = f"hitl:{session_id}"
    now_ts = datetime.now(UTC).timestamp()
    await store.set_session_state(
        key,
        {
            "status": "pending",
            "decision_state": "waiting",
            "request": {"request_id": "expected-1"},
            "expires_at": now_ts + 30,
        },
    )
    await store.hitl_pending_add(session_id, expires_at=now_ts + 30)

    outcome = await store.hitl_respond_if_waiting(
        session_id=session_id,
        request_id="wrong",
        response={"action": "approve", "request_id": "wrong"},
        responded_at=datetime.now(UTC).isoformat(),
    )

    assert outcome.get("changed") is False
    assert outcome.get("reason") == "request_id_mismatch"
    persisted = await store.get_session_state(key)
    assert persisted is not None
    assert persisted.get("status") == "pending"
    assert await store.hitl_pending_count() == 1


@pytest.mark.asyncio
async def test_hitl_pending_due_latest_and_cleanup() -> None:
    store = InMemoryStateStore()
    now_ts = datetime.now(UTC).timestamp()

    await store.set_session_state(
        "hitl:s1",
        {"status": "pending", "decision_state": "waiting", "request": {"request_id": "r1"}, "expires_at": now_ts - 5},
    )
    await store.set_session_state(
        "hitl:s2",
        {"status": "pending", "decision_state": "waiting", "request": {"request_id": "r2"}, "expires_at": now_ts + 5},
    )
    await store.hitl_pending_add("s1", expires_at=now_ts - 5)
    await store.hitl_pending_add("s2", expires_at=now_ts + 5)

    due = await store.hitl_pending_due(now_ts, limit=10)
    latest = await store.hitl_pending_latest(limit=1)
    assert due == ["s1"]
    assert latest == ["s2"]

    expired = await store.hitl_expire_if_pending("s1", now_ts)
    assert expired.get("changed") is True
    assert await store.hitl_pending_count() == 1


@pytest.mark.asyncio
async def test_hitl_respond_if_waiting_accepts_cancel_action() -> None:
    store = InMemoryStateStore()
    session_id = "sess-hitl-cancel"
    key = f"hitl:{session_id}"
    now_ts = datetime.now(UTC).timestamp()
    await store.set_session_state(
        key,
        {
            "status": "pending",
            "decision_state": "waiting",
            "request": {"request_id": "req-cancel"},
            "expires_at": now_ts + 30,
        },
    )
    await store.hitl_pending_add(session_id, expires_at=now_ts + 30)

    outcome = await store.hitl_respond_if_waiting(
        session_id=session_id,
        request_id="req-cancel",
        response={"action": "cancel", "request_id": "req-cancel"},
        responded_at=datetime.now(UTC).isoformat(),
    )

    assert outcome.get("changed") is True
    assert outcome.get("decision_state") == "cancelled"
    persisted = await store.get_session_state(key)
    assert persisted is not None
    assert persisted.get("status") == "responded"
    assert persisted.get("decision_state") == "cancelled"
    assert await store.hitl_pending_count() == 0


@pytest.mark.asyncio
async def test_owner_lock_acquire_renew_release_semantics() -> None:
    store = InMemoryStateStore()
    assert await store.acquire_lock_with_owner("leader", "owner-a", ttl=5) is True
    assert await store.acquire_lock_with_owner("leader", "owner-b", ttl=5) is False
    assert await store.renew_lock("leader", "owner-b", ttl=5) is False
    assert await store.renew_lock("leader", "owner-a", ttl=5) is True
    assert await store.release_lock_with_owner("leader", "owner-b") is False
    assert await store.release_lock_with_owner("leader", "owner-a") is True


async def test_stale_expiry_cannot_expire_replaced_request():
    from aria.adapters.redis.state_store import InMemoryStateStore

    store = InMemoryStateStore()
    await store.set_session_state("hitl:replacement", {"status": "pending", "decision_state": "waiting",
        "request": {"request_id": "new"}, "expires_at": 10.0})
    outcome = await store.hitl_expire_if_pending("replacement", 1.0, expected_request_id="old")
    assert not outcome["changed"] and outcome["reason"] == "request_id_mismatch"
    assert (await store.get_session_state("hitl:replacement"))["status"] == "pending"
    outcome = await store.hitl_expire_if_pending("replacement", 1.0, expected_request_id="new")
    assert not outcome["changed"] and outcome["reason"] == "not_due"
    outcome = await store.hitl_expire_if_pending("replacement", 1.0)
    assert not outcome["changed"] and outcome["reason"] == "not_due"
    outcome = await store.hitl_expire_if_pending("replacement", 10.0, expected_request_id="new")
    assert outcome["changed"]
