"""Tests for HITL timeout worker."""

from __future__ import annotations

import time
from unittest.mock import AsyncMock

import pytest

from aria.models.events import EventType


class FakeStateStore:
    """Fake state store for timeout worker tests."""

    def __init__(self) -> None:
        self._data: dict = {}
        self._hitl_pending: set[str] = set()

    async def get_session_state(self, key: str):
        return self._data.get(key)

    async def set_session_state(self, key: str, value: dict) -> None:
        self._data[key] = value

    async def hitl_pending_smembers(self) -> list[str]:
        return list(self._hitl_pending)

    async def hitl_pending_remove(self, session_id: str) -> None:
        self._hitl_pending.discard(session_id)

    def hitl_pending_add(self, session_id: str) -> None:
        self._hitl_pending.add(session_id)


@pytest.mark.asyncio
async def test_enforce_expired_hitl_marks_status_and_emits_events(monkeypatch: pytest.MonkeyPatch) -> None:
    """When decision has expires_at in past, status becomes expired and events are emitted."""
    from aria.hitl.timeout_worker import _enforce_expired_hitl

    store = FakeStateStore()
    session_id = "sess-expired-test"
    store._data[f"hitl:{session_id}"] = {
        "request": {"request_id": "req1", "reason": "test", "timeout_seconds": 300},
        "status": "pending",
        "created_at": "2020-01-01T00:00:00+00:00",
        "expires_at": time.time() - 10,  # Expired 10 seconds ago
    }
    store.hitl_pending_add(session_id)

    emitted: list[tuple[str, dict]] = []

    async def _capture_emit(event_type: type, payload: dict) -> str:
        emitted.append((getattr(event_type, "value", str(event_type)), payload))
        return "fake-id"

    async def _fake_get_state_store():
        return store

    monkeypatch.setattr("aria.hitl.timeout_worker.get_state_store", _fake_get_state_store)
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", AsyncMock(side_effect=_capture_emit))

    await _enforce_expired_hitl(session_id)

    # Status becomes expired
    state = await store.get_session_state(f"hitl:{session_id}")
    assert state is not None
    assert state.get("status") == "expired"
    assert state.get("decision_state") == "expired"
    assert "expired_at" in state

    # Removed from pending
    assert session_id not in store._hitl_pending

    # Events emitted
    event_values = [e[0] for e in emitted]
    assert EventType.HITL_EXPIRED.value in event_values


@pytest.mark.asyncio
async def test_enforce_expired_hitl_skips_non_pending_state(monkeypatch: pytest.MonkeyPatch) -> None:
    """Already-terminal HITL state must not emit duplicate terminal events."""
    from aria.hitl.timeout_worker import _enforce_expired_hitl

    store = FakeStateStore()
    session_id = "sess-already-expired"
    store._data[f"hitl:{session_id}"] = {
        "request": {"request_id": "req2", "reason": "test"},
        "status": "expired",
        "expired_at": time.time() - 1,
    }
    store.hitl_pending_add(session_id)

    emitted: list[tuple[str, dict]] = []

    async def _capture_emit(event_type: type, payload: dict) -> str:
        emitted.append((getattr(event_type, "value", str(event_type)), payload))
        return "fake-id"

    async def _fake_get_state_store():
        return store

    monkeypatch.setattr("aria.hitl.timeout_worker.get_state_store", _fake_get_state_store)
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", AsyncMock(side_effect=_capture_emit))

    await _enforce_expired_hitl(session_id)

    assert emitted == []


@pytest.mark.asyncio
async def test_timeout_worker_run_loop_emits_started_event_code(monkeypatch: pytest.MonkeyPatch) -> None:
    from aria.hitl.timeout_worker import HITLTimeoutWorkerRuntimeConfig, HITLTimeoutWorkerService

    config = HITLTimeoutWorkerRuntimeConfig(
        enabled_in_api=True,
        dedicated_worker_enabled=True,
        poll_interval_seconds=1,
        batch_size=8,
        leader_lock_name="hitl-started-event-lock",
        leader_lock_ttl_seconds=5,
        leader_renew_interval_seconds=1,
        leader_renew_jitter_ratio=0.0,
        jitter_ms=0,
    )
    worker = HITLTimeoutWorkerService(config, run_mode="api")
    observed_codes: list[str] = []

    original_log_worker_event = worker._log_worker_event  # noqa: SLF001

    def _capture_log(level: str, event_code: str, **context) -> None:  # noqa: ANN001
        _ = level, context
        observed_codes.append(event_code)
        original_log_worker_event(level, event_code, **context)

    async def _single_run_once() -> dict[str, int | bool]:
        worker.stop()
        return {"leader": False, "processed": 0, "expired": 0, "skipped": 0}

    monkeypatch.setattr(worker, "_log_worker_event", _capture_log)
    monkeypatch.setattr(worker, "run_once", _single_run_once)

    await worker.run_loop()
    assert "HITL_TIMEOUT_WORKER_STARTED" in observed_codes
