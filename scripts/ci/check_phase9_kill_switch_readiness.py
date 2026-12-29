#!/usr/bin/env python3
"""Phase9 kill-switch readiness gate."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from typing import Any


REQUIRED_FILES = [
    "Docs/ops/kill_switches.md",
    "Docs/ops/kill_switch_drills.md",
    "feature_flags/phase9_flags.yml",
    "scripts/drills/run_kill_switch_drill.py",
    "src/aria/api/routes/tasks.py",
    "src/aria/core/hand/executor.py",
    "src/aria/core/teacher_judge/pipeline.py",
    "src/aria/core/learning_artifacts/promotion.py",
]

REQUIRED_SWITCH_NAMES = [
    "PHASE9_KILL_SWITCH_DISABLE_HAND_EXECUTION",
    "PHASE9_KILL_SWITCH_DISABLE_TEACHER_JUDGE",
    "PHASE9_KILL_SWITCH_DISABLE_LEARNING_APPLY",
    "PHASE9_KILL_SWITCH_FORCE_SAFE_MODE_CONFIRM",
    "PHASE9_KILL_SWITCH_QUARANTINE_NEW_RUNS",
]


def _run_drill(repo_root: Path) -> dict[str, Any]:
    cmd = [sys.executable, "scripts/drills/run_kill_switch_drill.py", "--repo-root", "."]
    proc = subprocess.run(cmd, cwd=repo_root, capture_output=True, text=True, check=False)
    payload: dict[str, Any] = {}
    stdout = proc.stdout.strip()
    match = re.search(r"(\{\s*\"pass\"[\s\S]*\})\s*$", stdout)
    if match:
        try:
            payload = json.loads(match.group(1))
        except json.JSONDecodeError:
            payload = {}
    return {
        "command": " ".join(cmd),
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "payload": payload,
        "pass": proc.returncode == 0 and bool(payload.get("pass", proc.returncode == 0)),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Check Phase9 kill-switch readiness")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--run-drill", action="store_true")
    parser.add_argument("--out", default="evidence/phase9/kill_switch_readiness_result.json")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    errors: list[str] = []
    checks: list[dict[str, Any]] = []

    missing = [path for path in REQUIRED_FILES if not (repo_root / path).exists()]
    checks.append({"name": "required_files", "pass": len(missing) == 0, "missing": missing})
    if missing:
        errors.extend(f"missing_required_file:{item}" for item in missing)

    for path in [
        "src/aria/core/config/feature_flags.py",
        "feature_flags/phase9_flags.yml",
    ]:
        full = repo_root / path
        if not full.exists():
            continue
        text = full.read_text(encoding="utf-8")
        missing_flags = [name for name in REQUIRED_SWITCH_NAMES if name not in text]
        checks.append(
            {
                "name": f"switch_names_present:{path}",
                "pass": len(missing_flags) == 0,
                "missing_flags": missing_flags,
            },
        )
        if missing_flags:
            errors.extend(f"missing_switch_name:{name}" for name in missing_flags)

    if args.run_drill:
        drill = _run_drill(repo_root)
        checks.append({"name": "kill_switch_drill", **drill})
        if not drill["pass"]:
            errors.append("kill_switch_drill_failed")

    final = {"pass": len(errors) == 0, "errors": errors, "checks": checks}
    print(json.dumps(final, ensure_ascii=False, indent=2))
    out_path = (repo_root / args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(final, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if final["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
