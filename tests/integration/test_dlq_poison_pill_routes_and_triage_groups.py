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


class _FakeBus:
    def __init__(self) -> None:
        self.published: list[tuple[str, EventEnvelope]] = []

    async def publish_to_topic(self, topic: str, event: EventEnvelope) -> None:
        self.published.append((topic, event))


@pytest.mark.integration
@pytest.mark.asyncio
async def test_dlq_poison_pill_routes_and_triage_groups(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    store = InMemoryStateStore()
    fake_bus = _FakeBus()

    async def _store() -> InMemoryStateStore:
        return store

    async def _bus() -> _FakeBus:
        return fake_bus

    monkeypatch.setattr(idmp_module, "get_state_store", _store)
    monkeypatch.setattr(dlq_module, "get_state_store", _store)
    monkeypatch.setattr("aria.adapters.kafka.consumer.get_event_bus", _bus)

    async def _handler(_event: EventEnvelope) -> None:
        raise ValueError("schema validation failed")

    consumer = EventConsumer(topics=["hand.execution.v1"], handler=_handler, max_retries=1)

    for idx in range(2):
        event = EventEnvelope(
            event_type=EventType.HAND_EXECUTION_STARTED,
            session_id=f"sess-dlq-{idx}",
            trace_id=f"trace-dlq-{idx}",
            run_id=f"run-dlq-{idx}",
            step_id=f"step-{idx}",
            payload={"action_id": f"act-{idx}", "capability_id": "web.click"},
            metadata={"tenant_id": "tenant-1"},
        )
        await consumer._handle_message(event)

    assert len(fake_bus.published) == 2
    fingerprints = {
        str(item[1].payload["failure"]["error_fingerprint"])
        for item in fake_bus.published
    }
    assert len(fingerprints) == 1

    jsonl = tmp_path / "dlq.jsonl"
    jsonl.write_text(
        "\n".join(json.dumps(event.model_dump(mode="json"), ensure_ascii=False) for _, event in fake_bus.published),
        encoding="utf-8",
    )
    out = tmp_path / "triage.json"
    repo_root = Path(__file__).resolve().parents[2]
    proc = subprocess.run(
        [sys.executable, str(repo_root / "scripts" / "dlq_stats.py"), "--in", str(jsonl), "--out", str(out)],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    summary = json.loads(out.read_text(encoding="utf-8"))
    assert summary["records"] == 2
    assert summary["groups"] == 1
    assert summary["top"][0]["count"] == 2
