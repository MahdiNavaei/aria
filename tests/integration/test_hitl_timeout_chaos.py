from __future__ import annotations

import asyncio
import random
from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore
from aria.hitl.timeout_worker import HITLTimeoutWorkerRuntimeConfig, HITLTimeoutWorkerService


class _FlakyHitlStore(InMemoryStateStore):
    def __init__(self, *, transient_failures: int) -> None:
        super().__init__()
        self._transient_failures = transient_failures

    async def hitl_expire_if_pending(self, session_id: str, now_ts: float) -> dict:  # type: ignore[override]
        if self._transient_failures > 0:
            self._transient_failures -= 1
            raise RuntimeError("transient_store_failure")
        return await super().hitl_expire_if_pending(session_id, now_ts)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_timeout_worker_chaos_no_double_expire(monkeypatch: pytest.MonkeyPatch) -> None:
    store = _FlakyHitlStore(transient_failures=2)
    now_ts = datetime.now(UTC).timestamp()
    session_id = "sess-chaos-timeout"
    await store.set_session_state(
        f"hitl:{session_id}",
        {
            "status": "pending",
            "decision_state": "waiting",
            "trace_id": "trace-chaos",
            "request": {"request_id": "req-chaos"},
            "expires_at": now_ts - 1,
        },
    )
    await store.hitl_pending_add(session_id, expires_at=now_ts - 1)

    emitted = []

    async def _capture_emit(_event_type, payload, metadata=None):  # noqa: ANN001, ANN202
        emitted.append({"payload": payload, "metadata": metadata or {}})
        return "evt-chaos"

    monkeypatch.setattr("aria.hitl.timeout_worker.get_state_store", AsyncMock(return_value=store))
    monkeypatch.setattr("aria.utils.events.EventEmitter.emit", AsyncMock(side_effect=_capture_emit))

    config = HITLTimeoutWorkerRuntimeConfig(
        enabled_in_api=True,
        dedicated_worker_enabled=True,
        poll_interval_seconds=1,
        batch_size=16,
        leader_lock_name="hitl-chaos-lock",
        leader_lock_ttl_seconds=5,
        leader_renew_interval_seconds=1,
        jitter_ms=0,
    )
    workers = [HITLTimeoutWorkerService(config, run_mode="api") for _ in range(3)]

    for _ in range(6):
        await asyncio.gather(*(worker.run_once() for worker in workers))
        await asyncio.sleep(random.uniform(0.0, 0.02))

    final_state = await store.get_session_state(f"hitl:{session_id}")
    assert final_state is not None
    assert final_state.get("status") == "expired"
    assert len(emitted) == 1
