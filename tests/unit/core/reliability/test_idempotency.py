from __future__ import annotations

import time

import pytest

import aria.core.reliability.idempotency as idmp_module
from aria.adapters.redis.state_store import InMemoryStateStore
from aria.core.reliability.idempotency import (
    IdempotencyCoordinator,
    IdempotencyState,
    ReservationStatus,
    build_idempotency_key,
)
from aria.models.events import EventEnvelope, EventType


@pytest.mark.asyncio
async def test_idempotency_key_is_deterministic() -> None:
    key_a = build_idempotency_key(
        run_id="run-1",
        step_id="step-1",
        action_id="action-1",
        purpose="action_request",
        tenant_context="tenant-1",
    )
    key_b = build_idempotency_key(
        run_id="run-1",
        step_id="step-1",
        action_id="action-1",
        purpose="action_request",
        tenant_context="tenant-1",
    )
    key_c = build_idempotency_key(
        run_id="run-1",
        step_id="step-2",
        action_id="action-1",
        purpose="action_request",
        tenant_context="tenant-1",
    )
    assert key_a == key_b
    assert key_a != key_c


@pytest.mark.asyncio
async def test_idempotency_duplicate_returns_cached_result(monkeypatch: pytest.MonkeyPatch) -> None:
    store = InMemoryStateStore()

    async def _store() -> InMemoryStateStore:
        return store

    monkeypatch.setattr(idmp_module, "get_state_store", _store)
    coordinator = IdempotencyCoordinator(ttl_seconds=300, inprogress_lease_seconds=5)
    event = EventEnvelope(
        event_type=EventType.HAND_EXECUTION_STARTED,
        session_id="sess-1",
        trace_id="trace-1",
        run_id="run-1",
        step_id="step-1",
        payload={"action_id": "act-1"},
        metadata={"tenant_id": "tenant-1"},
    )

    first = await coordinator.reserve_for_event(event)
    assert first.acquired is True
    completed = await coordinator.complete(
        key=first.key,
        owner=first.owner,
        operation=first.operation,
        result_payload={"status": "ok"},
    )
    assert completed is True

    second = await coordinator.reserve_for_event(event)
    assert second.status is ReservationStatus.COMPLETE
    assert second.cached_result == {"status": "ok"}


@pytest.mark.asyncio
async def test_stale_in_progress_can_be_reacquired(monkeypatch: pytest.MonkeyPatch) -> None:
    store = InMemoryStateStore()

    async def _store() -> InMemoryStateStore:
        return store

    monkeypatch.setattr(idmp_module, "get_state_store", _store)
    coordinator = IdempotencyCoordinator(ttl_seconds=300, inprogress_lease_seconds=1)
    key = "idmp:test"
    stale_record = {
        "state": IdempotencyState.IN_PROGRESS.value,
        "owner": "stale-owner",
        "operation": "action_request",
        "created_at": time.time() - 50,
        "updated_at": time.time() - 50,
    }
    created = await store.idempotency_set_if_absent(key, stale_record, ttl_seconds=300)
    assert created is True

    reservation = await coordinator.reserve(
        key=key,
        operation="action_request",
        operation_digest="digest-1",
    )
    assert reservation.acquired is True
    assert reservation.status in {ReservationStatus.REACQUIRED_AFTER_EXPIRE, ReservationStatus.ACQUIRED}

