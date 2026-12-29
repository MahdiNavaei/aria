from __future__ import annotations

import asyncio
import random
from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore
from aria.hitl.timeout_worker import HITLTimeoutWorkerRuntimeConfig, HITLTimeoutWorkerService


class _FlakyLatencyStore(InMemoryStateStore):
    def __init__(self, *, failures: int) -> None:
        super().__init__()
        self._failures = failures

    async def hitl_expire_if_pending(self, session_id: str, now_ts: float, **kwargs):  # type: ignore[override]
        if self._failures > 0:
            self._failures -= 1
            await asyncio.sleep(random.uniform(0.0, 0.01))
            raise RuntimeError("transient_expire_failure")
        await asyncio.sleep(random.uniform(0.0, 0.01))
        return await super().hitl_expire_if_pending(session_id, now_ts, **kwargs)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_hitl_timeout_chaos_latency_failures_no_double_expire(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = _FlakyLatencyStore(failures=3)
    now_ts = datetime.now(UTC).timestamp()
    session_id = "sess-chaos-latency"
    await store.set_session_state(
        f"hitl:{session_id}",
        {
            "status": "pending",
            "decision_state": "waiting",
            "request": {"request_id": "req-chaos-latency"},
            "expires_at": now_ts - 1,
            "trace_id": "trace-chaos-latency",
            "version": 0,
        },
    )
    await store.hitl_pending_add(session_id, expires_at=now_ts - 1)

    emitted: list[dict] = []

    async def _capture_emit(_event_type, payload, metadata=None):  # noqa: ANN001, ANN202
        emitted.append({"payload": payload, "metadata": metadata or {}})
        return "evt-chaos-latency"

    monkeypatch.setattr("aria.hitl.timeout_worker.get_state_store", AsyncMock(return_value=store))
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", AsyncMock(side_effect=_capture_emit))

    config = HITLTimeoutWorkerRuntimeConfig(
        enabled_in_api=True,
        dedicated_worker_enabled=True,
        poll_interval_seconds=1,
        batch_size=8,
        leader_lock_name="hitl-chaos-latency-lock",
        leader_lock_ttl_seconds=5,
        leader_renew_interval_seconds=1,
        jitter_ms=0,
    )
    workers = [HITLTimeoutWorkerService(config, run_mode="api") for _ in range(4)]

    for _ in range(6):
        await asyncio.gather(*(worker.run_once() for worker in workers))

    state = await store.get_session_state(f"hitl:{session_id}")
    assert state is not None
    assert state.get("status") == "expired"
    assert len(emitted) == 1
