from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from aria.models.events import EventEnvelope, EventType


def _write_dlq_event(tmp_path: Path, *, capability_id: str = "web.click") -> Path:
    source = EventEnvelope(
        event_type=EventType.HAND_EXECUTION_STARTED,
        session_id="sess-replay",
        trace_id="trace-replay",
        run_id="run-replay",
        step_id="step-replay",
        payload={"capability_id": capability_id, "action_id": "act-replay"},
        producer="tests.unit",
    )
    payload = {"original_event": source.model_dump(mode="json")}
    path = tmp_path / "dlq_event.json"
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return path


def _run(script: Path, *args: str) -> subprocess.CompletedProcess[str]:
    repo_root = script.parents[1]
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


def test_replay_cli_dry_run_and_shadow_modes(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[3]
    script = repo_root / "scripts" / "replay_cli.py"
    dlq_file = _write_dlq_event(tmp_path)

    dry = _run(
        script,
        "--dlq-event-file",
        str(dlq_file),
        "--target-topic",
        "agent.error.v1",
        "--mode",
        "dry-run",
    )
    dry_payload = _decode_payload(dry.stdout)
    assert dry.returncode == 0
    assert dry_payload["pass"] is True
    assert dry_payload["result"]["mode"] == "dry-run"

    shadow = _run(
        script,
        "--dlq-event-file",
        str(dlq_file),
        "--target-topic",
        "agent.error.v1",
        "--mode",
        "shadow",
    )
    shadow_payload = _decode_payload(shadow.stdout)
    assert shadow.returncode == 0
    assert shadow_payload["pass"] is True
    assert shadow_payload["result"]["mode"] == "shadow"


def test_replay_cli_apply_requires_confirm_and_irreversible_override(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[3]
    script = repo_root / "scripts" / "replay_cli.py"
    dlq_file = _write_dlq_event(tmp_path, capability_id="web.click")

    blocked_without_confirm = _run(
        script,
        "--dlq-event-file",
        str(dlq_file),
        "--target-topic",
        "agent.error.v1",
        "--mode",
        "apply",
    )
    payload_without_confirm = _decode_payload(blocked_without_confirm.stdout)
    assert blocked_without_confirm.returncode == 2
    assert payload_without_confirm["error"] == "confirmation_required"

    blocked_irreversible = _run(
        script,
        "--dlq-event-file",
        str(dlq_file),
        "--target-topic",
        "agent.error.v1",
        "--mode",
        "apply",
        "--confirm",
    )
    payload_irreversible = _decode_payload(blocked_irreversible.stdout)
    assert blocked_irreversible.returncode == 1
    assert payload_irreversible["error"] == "irreversible_action_denied"
