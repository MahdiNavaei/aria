from __future__ import annotations

import asyncio
import time
from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from aria.adapters.redis.state_store import InMemoryStateStore
from aria.api.main import app
from aria.hitl.timeout_worker import HITLTimeoutWorkerRuntimeConfig, stop_hitl_timeout_worker
from aria.utils.events import EventEmitter


@pytest.mark.e2e
def test_api_startup_timeout_worker_expires_hitl_once(monkeypatch: pytest.MonkeyPatch) -> None:
    stop_hitl_timeout_worker()
    store = InMemoryStateStore()
    now_ts = datetime.now(UTC).timestamp()
    session_id = "sess-e2e-timeout"
    trace_id = "trace-e2e-timeout"
    key = f"hitl:{session_id}"
    state = {
        "status": "pending",
        "decision_state": "waiting",
        "trace_id": trace_id,
        "request": {"request_id": "req-e2e"},
        "expires_at": now_ts - 1,
    }

    asyncio.run(store.set_session_state(key, state))
    asyncio.run(store.hitl_pending_add(session_id, expires_at=now_ts - 1))

    captured: list[dict] = []

    async def _capture_emit(event_type, payload, metadata=None):  # noqa: ANN001, ANN202
        ctx = EventEmitter.get_context()
        captured.append(
            {
                "event_type": getattr(event_type, "value", str(event_type)),
                "payload": payload,
                "metadata": metadata or {},
                "trace_id": str(ctx.get("trace_id") or ""),
                "session_id": str(ctx.get("session_id") or ""),
            },
        )
        return "evt-e2e"

    monkeypatch.setattr("aria.hitl.timeout_worker.get_state_store", AsyncMock(return_value=store))
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", AsyncMock(side_effect=_capture_emit))
    monkeypatch.setattr(
        "aria.hitl.timeout_worker._build_runtime_config",
        lambda run_mode: HITLTimeoutWorkerRuntimeConfig(
            enabled_in_api=True,
            dedicated_worker_enabled=True,
            poll_interval_seconds=1,
            batch_size=16,
            leader_lock_name="hitl-startup-e2e-lock",
            leader_lock_ttl_seconds=5,
            leader_renew_interval_seconds=1,
            jitter_ms=0,
        ),
    )

    with TestClient(app) as client:
        response = client.get("/health/")
        assert response.status_code == 200
        time.sleep(1.4)

    stop_hitl_timeout_worker()
    final_state = asyncio.run(store.get_session_state(key))
    assert final_state is not None
    assert final_state.get("status") == "expired"
    assert len(captured) == 1
    assert captured[0]["payload"]["session_id"] == session_id
    assert captured[0]["trace_id"] == trace_id
