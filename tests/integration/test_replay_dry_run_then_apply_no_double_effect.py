from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

import aria.core.reliability.dlq_router as dlq_module
import aria.core.reliability.idempotency as idmp_module
from aria.adapters.kafka.consumer import EventConsumer
from aria.adapters.redis.state_store import InMemoryStateStore
from aria.models.events import EventEnvelope, EventType


def _run_replay_cli(repo_root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    script = repo_root / "scripts" / "replay_cli.py"
    return subprocess.run(
        [sys.executable, str(script), *args],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )


def _decode_payload(stdout: str) -> dict:
    start = stdout.find("{")
    if start < 0:
        raise ValueError(f"missing json payload in stdout: {stdout}")
    return json.loads(stdout[start:])


@pytest.mark.integration
@pytest.mark.asyncio
async def test_replay_dry_run_then_apply_no_double_effect(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    store = InMemoryStateStore()

    async def _store() -> InMemoryStateStore:
        return store

    monkeypatch.setattr(idmp_module, "get_state_store", _store)
    monkeypatch.setattr(dlq_module, "get_state_store", _store)

    side_effect_counter = {"count": 0}

    async def _handler(_event: EventEnvelope) -> None:
        side_effect_counter["count"] += 1

    consumer = EventConsumer(topics=["hand.execution.v1"], handler=_handler, max_retries=2)
    replay_source = EventEnvelope(
        event_type=EventType.HAND_EXECUTION_STARTED,
        session_id="sess-replay",
        trace_id="trace-replay",
        run_id="run-replay",
        step_id="step-replay",
        payload={"action_id": "act-replay", "capability_id": "web.click"},
        metadata={"tenant_id": "tenant-1"},
        producer="tests.integration",
    )
    dlq_file = tmp_path / "dlq.json"
    dlq_file.write_text(
        json.dumps({"original_event": replay_source.model_dump(mode="json")}, ensure_ascii=False),
        encoding="utf-8",
    )

    repo_root = Path(__file__).resolve().parents[2]
    dry = _run_replay_cli(
        repo_root,
        "--dlq-event-file",
        str(dlq_file),
        "--target-topic",
        "agent.error.v1",
        "--mode",
        "dry-run",
    )
    assert dry.returncode == 0
    assert _decode_payload(dry.stdout)["pass"] is True

    replay_event = replay_source.model_copy(deep=True)
    replay_event.metadata = {
        **(replay_event.metadata or {}),
        "replay": True,
        "replay_mode": "apply",
        "replay_batch_id": "batch-1",
    }
    await consumer._handle_message(replay_event)
    await consumer._handle_message(replay_event)
    assert side_effect_counter["count"] == 1
