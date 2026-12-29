#!/usr/bin/env python3
"""Run Phase10 incident drills (kill-switch + quarantine/replay)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

from aria.api.main import app
from aria.config import get_settings
from aria.core.config import get_feature_flag_manager
from aria.core.learning_artifacts.models import ArtifactType
from aria.core.learning_artifacts.promotion import LearningPromotionService
from aria.core.reliability.retry_stream import classify_retry_route
from aria.core.hand.remote_runner import get_remote_runner_gateway
from aria.core.schemas.execution import CapabilityCall, ExecutionContext


def _set_flag(name: str, enabled: bool) -> None:
    get_feature_flag_manager().set_flag(name, enabled=enabled, rollout_percent=100)


def _write(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _run_phase9_drill(repo_root: Path, out_dir: Path) -> dict[str, Any]:
    out_path = out_dir / "D8_phase9_kill_switch_drill.json"
    log_path = out_dir / "D8_phase9_kill_switch_drill.log"
    out_path.unlink(missing_ok=True)
    log_path.unlink(missing_ok=True)
    cmd = [
        sys.executable,
        "scripts/drills/run_kill_switch_drill.py",
        "--repo-root",
        ".",
        "--out",
        str(out_path),
        "--log",
        str(log_path),
    ]
    proc = subprocess.run(cmd, cwd=repo_root, capture_output=True, text=True, check=False)
    payload: dict[str, Any] = {}
    for line in reversed(proc.stdout.splitlines()):
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            candidate = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(candidate, dict):
            payload = candidate
            break
    if not payload and proc.returncode == 0 and out_path.is_file():
        payload = json.loads(out_path.read_text(encoding="utf-8"))
    return {
        "command": " ".join(cmd),
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "payload": payload,
        "evidence_path": str(out_path),
    }


def _extract_check(payload: dict[str, Any], name: str) -> dict[str, Any]:
    checks = payload.get("checks") if isinstance(payload.get("checks"), list) else []
    for item in checks:
        if isinstance(item, dict) and item.get("name") == name:
            return item
    return {"name": name, "pass": False, "error": "check_not_found"}


def main() -> int:
    parser = argparse.ArgumentParser(description="Run phase10 incident drills")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--out-dir", default="evidence/phase10")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    sys.path.insert(0, str(repo_root / "scripts" / "phase10"))
    from internal_test_auth import authenticated_local_client  # noqa: PLC0415

    out_dir = (repo_root / args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    errors: list[str] = []

    phase9 = _run_phase9_drill(repo_root, out_dir)
    base_payload = phase9.get("payload") if isinstance(phase9.get("payload"), dict) else {}
    if phase9.get("returncode") != 0 or not base_payload.get("pass"):
        errors.append("phase9_kill_switch_drill_failed")

    drill1 = {
        "drill": "disable_tool_execution_mid_run",
        "expected": "tool execution blocked",
        "observed": _extract_check(base_payload, "kill_switch_disable_hand_execution"),
        "source": "phase9_drill",
    }
    if not drill1["observed"].get("pass"):
        errors.append("drill1_tool_kill_failed")

    drill2 = {
        "drill": "disable_teacher_judge_mid_run",
        "expected": "teacher/judge path disabled with safe fallback",
        "observed": _extract_check(base_payload, "kill_switch_disable_teacher_judge"),
        "source": "phase9_drill",
    }
    if not drill2["observed"].get("pass"):
        errors.append("drill2_teacher_kill_failed")

    # Drill 3: learning rollback/disable
    _set_flag("PHASE9_KILL_SWITCH_DISABLE_LEARNING_APPLY", True)
    try:
        service = LearningPromotionService()
        artifact = service.propose_artifact(
            artifact_type=ArtifactType.POLICY_PATCH,
            source_run_id="phase10-drill-run",
            source_step_ids=["step-1"],
            created_by="phase10-drill",
            payload={"rule": "deny-risky-submit"},
        )
        attempt = service.promote_staged(artifact=artifact, transition_id="phase10-drill-transition", rollout_percent=25)
        drill3 = {
            "drill": "disable_learning_rollout_and_rollback",
            "expected": "learning apply/promotion blocked by kill switch",
            "observed": {
                "pass": attempt.reason_code == "phase9_kill_switch_disable_learning_apply",
                "reason_code": attempt.reason_code,
                "state": attempt.state,
            },
        }
    finally:
        _set_flag("PHASE9_KILL_SWITCH_DISABLE_LEARNING_APPLY", False)
    if not drill3["observed"].get("pass"):
        errors.append("drill3_learning_rollback_failed")

    # Drill 4: quarantine + replay procedure
    _set_flag("PHASE9_KILL_SWITCH_QUARANTINE_NEW_RUNS", True)
    try:
        with authenticated_local_client(app, admin=False) as client:
            resp = client.post(
                "/api/tasks/",
                json={"goal": "phase10 quarantine drill", "domain": "auto", "auto_execute": True},
            )
            body = resp.json() if resp.content else {}
            task_id = str(body.get("task_id") or body.get("session_id") or "")
            drill4 = {
                "drill": "quarantine_and_replay",
                "expected": "run quarantined and replay procedure available",
                "observed": {
                    "pass": resp.status_code == 200 and body.get("status") == "quarantined",
                    "status_code": resp.status_code,
                    "status": body.get("status"),
                    "task_id": task_id,
                    "replay_command": f".\\.venv\\Scripts\\python.exe scripts\\replay_cli.py --run-id {task_id} --dry-run",
                },
            }
    finally:
        _set_flag("PHASE9_KILL_SWITCH_QUARANTINE_NEW_RUNS", False)
    if not drill4["observed"].get("pass"):
        errors.append("drill4_quarantine_replay_failed")

    # Extra Phase10 kill switches
    _set_flag("PHASE10_KILL_SWITCH_DISABLE_RETRY_ESCALATION", True)
    try:
        retry_route = classify_retry_route(failure_class="NETWORK", retry_attempt=1)
        retry_check = {
            "pass": str(retry_route.route) == "dlq" and retry_route.reason == "phase10_retry_escalation_disabled",
            "route": str(retry_route.route),
            "reason": retry_route.reason,
        }
    finally:
        _set_flag("PHASE10_KILL_SWITCH_DISABLE_RETRY_ESCALATION", False)
    if not retry_check["pass"]:
        errors.append("phase10_retry_kill_switch_failed")

    _set_flag("PHASE10_KILL_SWITCH_DISABLE_REMOTE_RUNNER", True)
    try:
        settings = get_settings().tooling_execution.remote_runner
        old_enabled = bool(settings.enabled)
        old_caps = list(settings.delegate_capabilities)
        settings.enabled = True
        settings.delegate_capabilities = ["web.navigate"]
        gateway = get_remote_runner_gateway()
        remote_check = {
            "pass": gateway.should_delegate(
                CapabilityCall(
                    capability="web.navigate",
                    parameters={"url": "https://example.com"},
                    context=ExecutionContext(trace_id="phase10", step_id="step", session_id="session", domain="job_apply"),
                ),
            )
            is False,
        }
    finally:
        settings.enabled = old_enabled
        settings.delegate_capabilities = old_caps
        _set_flag("PHASE10_KILL_SWITCH_DISABLE_REMOTE_RUNNER", False)
    if not remote_check["pass"]:
        errors.append("phase10_remote_runner_kill_switch_failed")

    _write(out_dir / "D8_drill_1_tool_kill.log", drill1)
    _write(out_dir / "D8_drill_2_teacher_kill.log", drill2)
    _write(out_dir / "D8_drill_3_learning_rollback.log", drill3)
    _write(out_dir / "D8_drill_4_quarantine_replay.log", drill4)
    _write(out_dir / "D8_drill_5_retry_kill_switch.log", {"check": retry_check})
    _write(out_dir / "D8_drill_6_remote_runner_kill_switch.log", {"check": remote_check})

    summary = {
        "pass": len(errors) == 0,
        "errors": errors,
        "phase9_drill": {"returncode": phase9.get("returncode"), "pass": bool(base_payload.get("pass", False))},
        "drills": [drill1, drill2, drill3, drill4],
        "extra": {
            "retry_kill_switch": retry_check,
            "remote_runner_kill_switch": remote_check,
        },
    }
    _write(out_dir / "D8_drills_summary.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
