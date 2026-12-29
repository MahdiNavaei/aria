from __future__ import annotations

import asyncio

import pytest

from aria.core.hand.idempotency import IdempotencyState, MemoryIdempotencyBackend
from aria.core.hand.idempotency_store import SharedIdempotencyStore
from aria.core.schemas.execution import ExecutionResult


@pytest.mark.asyncio
async def test_memory_backend_set_if_absent_and_compare_and_set() -> None:
    backend = MemoryIdempotencyBackend()
    key = "idem:test:01"
    created = await backend.set_if_absent(
        key,
        {"state": IdempotencyState.IN_PROGRESS.value, "owner": "owner-a"},
        ttl_seconds=30,
    )
    duplicate = await backend.set_if_absent(
        key,
        {"state": IdempotencyState.IN_PROGRESS.value, "owner": "owner-b"},
        ttl_seconds=30,
    )
    wrong_owner = await backend.compare_and_set(
        key,
        expected_owner="owner-b",
        expected_state=IdempotencyState.IN_PROGRESS,
        record={"state": IdempotencyState.COMPLETED.value, "owner": "owner-b", "result": {"ok": True}},
        ttl_seconds=30,
    )
    correct_owner = await backend.compare_and_set(
        key,
        expected_owner="owner-a",
        expected_state=IdempotencyState.IN_PROGRESS,
        record={"state": IdempotencyState.COMPLETED.value, "owner": "owner-a", "result": {"ok": True}},
        ttl_seconds=30,
    )

    assert created is True
    assert duplicate is False
    assert wrong_owner is False
    assert correct_owner is True


@pytest.mark.asyncio
async def test_memory_backend_ttl_expiry_releases_key() -> None:
    backend = MemoryIdempotencyBackend()
    key = "idem:test:ttl"
    created = await backend.set_if_absent(
        key,
        {"state": IdempotencyState.IN_PROGRESS.value, "owner": "owner-a"},
        ttl_seconds=1,
    )
    assert created is True
    await asyncio.sleep(1.1)
    created_again = await backend.set_if_absent(
        key,
        {"state": IdempotencyState.IN_PROGRESS.value, "owner": "owner-b"},
        ttl_seconds=1,
    )
    assert created_again is True


@pytest.mark.asyncio
async def test_shared_store_reserve_complete_and_cached_lookup() -> None:
    backend = MemoryIdempotencyBackend()
    store = SharedIdempotencyStore(backend=backend, ttl_seconds=60, wait_timeout_ms=100)

    reservation = await store.reserve("idem:test:shared")
    assert reservation.status == "proceed"
    assert reservation.owner_token is not None

    result = ExecutionResult(call_id="call-1", success=True, status="completed", result={"ok": True})
    result.mark_completed(success=True)
    completed = await store.complete(
        "idem:test:shared",
        owner_token=reservation.owner_token or "",
        result=result,
    )
    assert completed is True

    duplicate = await store.reserve("idem:test:shared")
    assert duplicate.status == "cached"
    assert duplicate.cached_result is not None
    assert duplicate.cached_result.result == {"ok": True}


@pytest.mark.asyncio
async def test_shared_store_release_reopens_reservation() -> None:
    backend = MemoryIdempotencyBackend()
    store = SharedIdempotencyStore(backend=backend, ttl_seconds=60, wait_timeout_ms=100)

    first = await store.reserve("idem:test:release")
    assert first.status == "proceed"
    assert first.owner_token

    released = await store.release(
        "idem:test:release",
        owner_token=str(first.owner_token),
    )
    assert released is True

    second = await store.reserve("idem:test:release")
    assert second.status == "proceed"

