#!/usr/bin/env python3
"""Phase10 gate: load/soak/canary/drills + launch readiness evidence."""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from typing import Any


REQUIRED_FILES = [
    "docs/ops/phase10_load_soak_execution.md",
    "docs/ops/phase10_staging_to_prod_runbook.md",
    "docs/ops/phase10_incident_response.md",
    "docs/ops/phase10_real_users_e2e_plan.md",
    "docs/ops/phase10_launch_readiness_checklist.md",
    "docs/ops/phase10_compliance_checklist.md",
    "feature_flags/phase10_flags.yml",
    "scripts/phase10/collect_observability_baseline.py",
    "scripts/phase10/run_phase10_profiles.py",
    "scripts/phase10/validate_internal_tools.py",
    "scripts/phase10/build_launch_pack_evidence.py",
    "scripts/drills/run_phase10_incident_drills.py",
    "load/phase10/README.md",
]

REQUIRED_EVIDENCE = [
    "D1_metrics_snapshot.json",
    "D1_dashboards_checksums.json",
    "D1_alert_lint.json",
    "D2_load_summary.json",
    "D2_thresholds_eval.json",
    "D2_cpu_mem_net_snapshot.json",
    "D3_kafka_perf_producer.log",
    "D3_kafka_perf_consumer.log",
    "D3_kafka_lag_timeseries.json",
    "D4_redis_benchmark.log",
    "D4_redis_latency_histogram.json",
    "D4_lock_contention_metrics.json",
    "D5_breaker_events.jsonl",
    "D5_retry_depth_timeseries.json",
    "D6_teacher_judge_cost_report.json",
    "D6_teacher_judge_latency.csv",
    "D7_rollout_decisions.jsonl",
    "D7_canary_vs_control_report.md",
    "D8_phase9_kill_switch_drill.json",
    "D8_drill_1_tool_kill.log",
    "D8_drill_2_teacher_kill.log",
    "D8_drill_3_learning_rollback.log",
    "D8_drill_4_quarantine_replay.log",
    "D9_permission_simulator_e2e.log",
    "D9_perf_lab_metrics.json",
    "D9_health_badge_snapshot.json",
    "D10_runbook_links_check.json",
    "D10_compliance_checklist.md",
]

SECRET_PATTERNS = [
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"(?i)secret[_-]?key\s*[:=]\s*['\"]?[A-Za-z0-9_\-]{16,}"),
    re.compile(r"(?i)access[_-]?token\s*[:=]\s*['\"]?[A-Za-z0-9_\-\.]{16,}"),
    re.compile(r"(?i)refresh[_-]?token\s*[:=]\s*['\"]?[A-Za-z0-9_\-\.]{16,}"),
]


def _run(cmd: list[str], cwd: Path) -> dict[str, Any]:
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)
    return {
        "command": " ".join(cmd),
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "pass": proc.returncode == 0,
    }


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _source_metadata(repo_root: Path) -> dict[str, Any]:
    """Record the checkout revision and whether it was clean before evidence generation."""
    revision = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    status = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    return {
        "source_revision": revision.stdout.strip() if revision.returncode == 0 else None,
        "working_tree_clean": not status.stdout.strip() if status.returncode == 0 else None,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Check Phase10 load/soak/canary launch readiness gates")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--out", default="evidence/phase10/phase10_gate_result.json")
    parser.add_argument("--run-smoke", action="store_true")
    parser.add_argument("--run-drills", action="store_true")
    parser.add_argument("--run-internal-tools", action="store_true")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    source_metadata = _source_metadata(repo_root)
    evidence_dir = repo_root / "evidence" / "phase10"
    evidence_dir.mkdir(parents=True, exist_ok=True)

    errors: list[str] = []
    checks: list[dict[str, Any]] = []

    missing_files = [rel for rel in REQUIRED_FILES if not (repo_root / rel).exists()]
    checks.append({"name": "required_files", "pass": len(missing_files) == 0, "missing": missing_files})
    if missing_files:
        errors.extend(f"missing_required_file:{item}" for item in missing_files)

    # Always build D1 and D10 evidence.
    for cmd in (
        [sys.executable, "scripts/phase10/collect_observability_baseline.py", "--repo-root", ".", "--out-dir", "evidence/phase10"],
        [sys.executable, "scripts/phase10/build_launch_pack_evidence.py", "--repo-root", ".", "--out-dir", "evidence/phase10"],
    ):
        result = _run(cmd, repo_root)
        checks.append({"name": f"run:{Path(cmd[1]).name}", **result})
        if not result["pass"]:
            errors.append(f"command_failed:{cmd[1]}")

    if args.run_smoke:
        smoke = _run(
            [sys.executable, "scripts/phase10/run_phase10_profiles.py", "--repo-root", ".", "--out-dir", "evidence/phase10", "--mode", "smoke"],
            repo_root,
        )
        checks.append({"name": "smoke_load_profiles", **smoke})
        if not smoke["pass"]:
            errors.append("smoke_load_profiles_failed")

    if args.run_drills:
        drill = _run(
            [sys.executable, "scripts/drills/run_phase10_incident_drills.py", "--repo-root", ".", "--out-dir", "evidence/phase10"],
            repo_root,
        )
        checks.append({"name": "incident_drills", **drill})
        if not drill["pass"]:
            errors.append("incident_drills_failed")

    if args.run_internal_tools:
        internal = _run(
            [sys.executable, "scripts/phase10/validate_internal_tools.py", "--repo-root", ".", "--out-dir", "evidence/phase10"],
            repo_root,
        )
        checks.append({"name": "internal_tools", **internal})
        if not internal["pass"]:
            errors.append("internal_tools_failed")

    missing_evidence = [name for name in REQUIRED_EVIDENCE if not (evidence_dir / name).exists()]
    checks.append({"name": "required_evidence_files", "pass": len(missing_evidence) == 0, "missing": missing_evidence})
    if missing_evidence:
        errors.extend(f"missing_evidence:{item}" for item in missing_evidence)

    # Validate thresholds and drills if present
    thresholds_path = evidence_dir / "D2_thresholds_eval.json"
    if thresholds_path.exists():
        payload = json.loads(thresholds_path.read_text(encoding="utf-8"))
        passed = bool(payload.get("pass", False))
        checks.append({"name": "thresholds_eval", "pass": passed})
        if not passed:
            errors.append("thresholds_eval_failed")

    drills_path = evidence_dir / "D8_drills_summary.json"
    if drills_path.exists():
        payload = json.loads(drills_path.read_text(encoding="utf-8"))
        passed = bool(payload.get("pass", False))
        checks.append({"name": "drills_summary", "pass": passed})
        if not passed:
            errors.append("drills_summary_failed")

    secret_hits: list[dict[str, str]] = []
    for path in sorted(evidence_dir.rglob("*")):
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except Exception:  # noqa: BLE001
            continue
        for pattern in SECRET_PATTERNS:
            if pattern.search(text):
                secret_hits.append({"file": str(path.relative_to(repo_root)), "pattern": pattern.pattern})
    checks.append({"name": "evidence_secret_scan", "pass": len(secret_hits) == 0, "hits": secret_hits})
    if secret_hits:
        errors.append("evidence_secret_scan_failed")

    manifest = {
        "generated_at": datetime.now(UTC).isoformat(),
        **source_metadata,
        "files": [
            {"path": str(path.relative_to(repo_root)), "sha256": _sha(path)}
            for path in sorted(evidence_dir.glob("D*"))
            if path.is_file()
        ],
    }
    (evidence_dir / "evidence_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    final = {"pass": len(errors) == 0, "errors": errors, "checks": checks}
    out_path = (repo_root / args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(final, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(final, ensure_ascii=False, indent=2))
    return 0 if final["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
