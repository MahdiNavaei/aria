"""Deterministic replay proof helpers for eval harness."""

from __future__ import annotations

import asyncio
import hashlib
import json
from pathlib import Path
import tempfile
from typing import Any

from aria.core.artifacts.schemas.trace import ExecutionTrace
from aria.core.artifacts.schemas.trace_store import TraceStore
from aria.replay import ReplayEngine
from aria.replay.result import ReplayResult


def canonical_replay_payload(result: ReplayResult) -> dict[str, Any]:
    """Build a stable replay payload for hashing."""

    divergence = None
    if result.first_divergence is not None:
        divergence = {
            "step_id": result.first_divergence.step_id,
            "step_index": result.first_divergence.step_index,
            "divergence_type": result.first_divergence.divergence_type.value,
        }
    return {
        "trace_id": result.trace_id,
        "status": result.status.value,
        "steps_executed": result.steps_executed,
        "steps_matched": result.steps_matched,
        "match_rate": round(result.match_rate, 6),
        "first_divergence": divergence,
    }


def replay_hash_from_result(result: ReplayResult) -> str:
    """Return SHA256 hash from canonical replay payload."""

    payload = canonical_replay_payload(result)
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


async def replay_fixture_file(trace_fixture: str | Path) -> tuple[ReplayResult, str]:
    """Replay a trace fixture in an isolated temporary trace store."""

    fixture = Path(trace_fixture)
    payload = json.loads(fixture.read_text(encoding="utf-8"))
    trace = ExecutionTrace.model_validate(payload)

    with tempfile.TemporaryDirectory(prefix="phase7_replay_") as temp_dir:
        store = TraceStore(base_path=str(Path(temp_dir) / "traces"))
        store.save(trace)
        engine = ReplayEngine(trace_store=store)
        result = await engine.replay(trace.trace_id)
    return result, replay_hash_from_result(result)


def replay_fixture_file_sync(trace_fixture: str | Path) -> tuple[ReplayResult, str]:
    """Sync wrapper for fixture replay helper."""

    return asyncio.run(replay_fixture_file(trace_fixture))
