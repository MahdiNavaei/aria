#!/usr/bin/env python3
"""Non-destructive failover-style drill for HITL transition correctness."""

from __future__ import annotations

import argparse
import asyncio
import json
from datetime import UTC, datetime

from aria.adapters.redis.state_store import InMemoryStateStore


async def _run_drill(*, workers: int, rounds: int) -> dict[str, int | str]:
    store = InMemoryStateStore()
    session_id = "drill-hitl-session"
    now_ts = datetime.now(UTC).timestamp()
    await store.set_session_state(
        f"hitl:{session_id}",
        {
            "status": "pending",
            "decision_state": "waiting",
            "trace_id": "trace-drill",
            "request": {"request_id": "req-drill"},
            "expires_at": now_ts - 5,
            "version": 0,
        },
    )
    await store.hitl_pending_add(session_id, expires_at=now_ts - 5)

    applied = 0
    skipped = 0
    for round_index in range(rounds):
        outcomes = await asyncio.gather(
            *(
                store.hitl_expire_if_pending(
                    session_id,
                    now_ts + round_index,
                    transition_id=f"drill:{round_index}:{worker_index}",
                    fencing_token=worker_index + 1,
                )
                for worker_index in range(workers)
            ),
        )
        for outcome in outcomes:
            if bool(outcome.get("changed", False)):
                applied += 1
            else:
                skipped += 1

    final_state = await store.get_session_state(f"hitl:{session_id}") or {}
    return {
        "workers": workers,
        "rounds": rounds,
        "applied": applied,
        "skipped": skipped,
        "final_status": str(final_state.get("status") or "missing"),
        "final_version": int(final_state.get("version") or 0),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run HITL failover-style correctness drill")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--rounds", type=int, default=5)
    args = parser.parse_args()

    result = asyncio.run(_run_drill(workers=max(1, args.workers), rounds=max(1, args.rounds)))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    passed = result.get("applied") == 1 and result.get("final_status") == "expired"
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
