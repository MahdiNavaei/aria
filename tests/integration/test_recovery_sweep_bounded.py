from __future__ import annotations

from datetime import UTC, datetime

import pytest

from aria.adapters.redis.state_store import InMemoryStateStore


@pytest.mark.integration
@pytest.mark.asyncio
async def test_recovery_sweep_is_bounded_and_quarantines_stale_entries() -> None:
    store = InMemoryStateStore()
    now_ts = datetime.now(UTC).timestamp()

    for index in range(10):
        sid = f"sess-recovery-{index}"
        await store.hitl_pending_add(sid, expires_at=now_ts + index)
        if index % 2 == 0:
            await store.set_session_state(
                f"hitl:{sid}",
                {
                    "status": "pending",
                    "decision_state": "waiting",
                    "expires_at": now_ts + index,
                },
            )

    summary = await store.hitl_recovery_sweep(now_ts=now_ts, limit=5)
    assert int(summary["scanned"]) <= 5
    assert int(summary["quarantined"]) >= 2
