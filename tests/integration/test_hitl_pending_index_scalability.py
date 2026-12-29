from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore
from aria.hitl.timeout_worker import HITLTimeoutWorkerRuntimeConfig, HITLTimeoutWorkerService


class _DueOnlyStore:
    def __init__(self) -> None:
        self.due_called = 0
        self.smembers_called = 0

    async def acquire_lock_with_owner(self, name: str, owner: str, ttl: int) -> bool:  # noqa: ARG002
        return True

    async def renew_lock(self, name: str, owner: str, ttl: int) -> bool:  # noqa: ARG002
        return True

    async def hitl_pending_due(self, now_ts: float, limit: int = 100) -> list[str]:  # noqa: ARG002
        self.due_called += 1
        return ["sess-scalability"]

    async def hitl_pending_smembers(self) -> list[str]:
        self.smembers_called += 1
        raise AssertionError("Full set scan should not be used when due index exists")

    async def hitl_expire_if_pending(self, session_id: str, now_ts: float) -> dict:  # noqa: ARG002
        return {"changed": False, "session_id": session_id, "reason": "already_resolved"}


@pytest.mark.integration
@pytest.mark.asyncio
async def test_timeout_worker_uses_due_index_without_set_scan(monkeypatch: pytest.MonkeyPatch) -> None:
    store = _DueOnlyStore()

    monkeypatch.setattr("aria.hitl.timeout_worker.get_state_store", AsyncMock(return_value=store))
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", AsyncMock(return_value="evt-id"))

    config = HITLTimeoutWorkerRuntimeConfig(
        enabled_in_api=True,
        dedicated_worker_enabled=True,
        poll_interval_seconds=1,
        batch_size=10,
        leader_lock_name="hitl-scalability-lock",
        leader_lock_ttl_seconds=5,
        leader_renew_interval_seconds=1,
        jitter_ms=0,
    )
    worker = HITLTimeoutWorkerService(config, run_mode="api")
    result = await worker.run_once()

    assert result["leader"] is True
    assert store.due_called == 1
    assert store.smembers_called == 0


@pytest.mark.integration
@pytest.mark.asyncio
async def test_due_polling_processes_only_due_sessions_with_many_future_items(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = InMemoryStateStore()
    now_ts = 1000.0

    for idx in range(60):
        session_id = f"sess-future-{idx}"
        await store.set_session_state(
            f"hitl:{session_id}",
            {
                "status": "pending",
                "decision_state": "waiting",
                "request": {"request_id": f"req-future-{idx}"},
                "expires_at": now_ts + 3600,
            },
        )
        await store.hitl_pending_add(session_id, expires_at=now_ts + 3600)

    due_session_id = "sess-due-1"
    await store.set_session_state(
        f"hitl:{due_session_id}",
        {
            "status": "pending",
            "decision_state": "waiting",
            "trace_id": "trace-due-1",
            "request": {"request_id": "req-due-1"},
            "expires_at": now_ts - 10,
        },
    )
    await store.hitl_pending_add(due_session_id, expires_at=now_ts - 10)

    async def _fake_get_state_store() -> InMemoryStateStore:
        return store

    async def _fake_server_time() -> float:
        return now_ts

    monkeypatch.setattr(store, "get_server_time", _fake_server_time)
    monkeypatch.setattr("aria.hitl.timeout_worker.get_state_store", _fake_get_state_store)
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", AsyncMock(return_value="evt-id"))

    config = HITLTimeoutWorkerRuntimeConfig(
        enabled_in_api=True,
        dedicated_worker_enabled=True,
        poll_interval_seconds=1,
        batch_size=64,
        leader_lock_name="hitl-scalability-lock-due",
        leader_lock_ttl_seconds=5,
        leader_renew_interval_seconds=1,
        leader_renew_jitter_ratio=0.0,
        jitter_ms=0,
    )
    worker = HITLTimeoutWorkerService(config, run_mode="api")
    result = await worker.run_once()

    due_state = await store.get_session_state(f"hitl:{due_session_id}")
    assert result["processed"] == 1
    assert result["expired"] == 1
    assert due_state is not None
    assert due_state.get("status") == "expired"
    assert await store.hitl_pending_count() == 60
