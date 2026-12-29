from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore
from aria.hitl.timeout_worker import HITLTimeoutWorkerRuntimeConfig, HITLTimeoutWorkerService
from aria.utils.events import EventEmitter


@pytest.mark.asyncio
async def test_hitl_expired_event_uses_stored_trace_id(monkeypatch: pytest.MonkeyPatch) -> None:
    store = InMemoryStateStore()
    now_ts = datetime.now(UTC).timestamp()
    session_id = "sess-trace-prop"
    expected_trace = "trace-from-hitl-state"
    await store.set_session_state(
        f"hitl:{session_id}",
        {
            "status": "pending",
            "decision_state": "waiting",
            "request": {"request_id": "req-trace"},
            "trace_id": expected_trace,
            "expires_at": now_ts - 2,
        },
    )
    await store.hitl_pending_add(session_id, expires_at=now_ts - 2)

    captured: dict[str, str] = {}

    async def _capture_emit(_event_type, payload, metadata=None):  # noqa: ANN001, ANN202
        _ = payload, metadata
        ctx = EventEmitter.get_context()
        captured["trace_id"] = str(ctx.get("trace_id") or "")
        captured["session_id"] = str(ctx.get("session_id") or "")
        return "evt-trace"

    monkeypatch.setattr("aria.hitl.timeout_worker.get_state_store", AsyncMock(return_value=store))
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", AsyncMock(side_effect=_capture_emit))

    config = HITLTimeoutWorkerRuntimeConfig(
        enabled_in_api=True,
        dedicated_worker_enabled=True,
        poll_interval_seconds=1,
        batch_size=8,
        leader_lock_name="hitl-trace-lock",
        leader_lock_ttl_seconds=5,
        leader_renew_interval_seconds=1,
        jitter_ms=0,
    )
    worker = HITLTimeoutWorkerService(config, run_mode="api")
    result = await worker.run_once()

    assert result["expired"] == 1
    assert captured["session_id"] == session_id
    assert captured["trace_id"] == expected_trace
