from __future__ import annotations

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore


@pytest.mark.asyncio
async def test_inmemory_idempotency_setnx_and_compare_and_set() -> None:
    store = InMemoryStateStore()
    key = "idem:test:1"

    created = await store.idempotency_set_if_absent(
        key,
        {"state": "in_progress", "owner": "owner-a"},
        ttl_seconds=60,
    )
    duplicate_create = await store.idempotency_set_if_absent(
        key,
        {"state": "in_progress", "owner": "owner-b"},
        ttl_seconds=60,
    )

    assert created is True
    assert duplicate_create is False

    wrong_owner = await store.idempotency_compare_and_set(
        key,
        expected_owner="owner-b",
        expected_state="in_progress",
        record={"state": "completed", "owner": "owner-b", "result": {"ok": True}},
        ttl_seconds=60,
    )
    correct_owner = await store.idempotency_compare_and_set(
        key,
        expected_owner="owner-a",
        expected_state="in_progress",
        record={"state": "completed", "owner": "owner-a", "result": {"ok": True}},
        ttl_seconds=60,
    )

    stored = await store.idempotency_get(key)
    assert wrong_owner is False
    assert correct_owner is True
    assert stored is not None
    assert stored.get("state") == "completed"
    assert stored.get("owner") == "owner-a"


@pytest.mark.asyncio
async def test_inmemory_idempotency_release_if_matches() -> None:
    store = InMemoryStateStore()
    key = "idem:test:release"
    created = await store.idempotency_set_if_absent(
        key,
        {"state": "in_progress", "owner": "owner-a"},
        ttl_seconds=60,
    )
    assert created is True

    wrong_owner_release = await store.idempotency_release_if_matches(
        key,
        expected_owner="owner-b",
        expected_state="in_progress",
    )
    assert wrong_owner_release is False

    released = await store.idempotency_release_if_matches(
        key,
        expected_owner="owner-a",
        expected_state="in_progress",
    )
    assert released is True

    record = await store.idempotency_get(key)
    assert record is None
