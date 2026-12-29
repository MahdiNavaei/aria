#!/usr/bin/env python3
"""Phase5 tooling-sandbox gate orchestrator."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
from typing import Any


def _run(command: list[str], *, cwd: Path) -> dict[str, Any]:
    proc = subprocess.run(command, cwd=cwd, capture_output=True, text=True, check=False)
    payload: dict[str, Any]
    try:
        payload = json.loads(proc.stdout.strip() or "{}")
    except Exception:
        payload = {"raw_stdout": proc.stdout.strip()}
    return {
        "command": " ".join(command),
        "returncode": proc.returncode,
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
        "payload": payload,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Phase5 security/tooling gates")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--allow-missing-signing-config", action="store_true")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    checks: list[dict[str, Any]] = []

    phase4 = _run(
        [
            sys.executable,
            "scripts/ci/check_phase4_security_gates.py",
            "--repo-root",
            ".",
            *( ["--allow-missing-signing-config"] if args.allow_missing_signing_config else []),
        ],
        cwd=repo_root,
    )
    checks.append({"name": "phase4_security_base", **phase4})

    evidence_contract = _run(
        [sys.executable, "scripts/ci/check_adapter_evidence_contract.py", "--repo-root", "."],
        cwd=repo_root,
    )
    checks.append({"name": "adapter_evidence_contract", **evidence_contract})

    redteam = _run(
        [sys.executable, "scripts/security/run_redteam_corpus.py", "--repo-root", "."],
        cwd=repo_root,
    )
    checks.append({"name": "redteam_corpus", **redteam})

    secret_scan = _run(
        [sys.executable, "scripts/ci/check_secret_scan_dual_layer.py", "--repo-root", "."],
        cwd=repo_root,
    )
    checks.append({"name": "secret_scan_dual_layer", **secret_scan})

    dep_review = _run(
        [sys.executable, "scripts/ci/check_dependency_review_gate.py", "--repo-root", "."],
        cwd=repo_root,
    )
    checks.append({"name": "dependency_review_gate", **dep_review})

    scorecard = _run(
        [sys.executable, "scripts/ci/check_openssf_scorecard.py", "--repo-root", "."],
        cwd=repo_root,
    )
    checks.append({"name": "openssf_scorecard", **scorecard})

    failed_checks = [c["name"] for c in checks if int(c.get("returncode", 0)) != 0]

    payload = {
        "pass": len(failed_checks) == 0,
        "failed_checks": failed_checks,
        "checks": checks,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
