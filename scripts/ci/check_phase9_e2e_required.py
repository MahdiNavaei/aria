#!/usr/bin/env python3
"""Phase9 required E2E coverage gate."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
from typing import Any


REQUIRED_TEST_FILES = [
    "tests/e2e/phase9/test_phase9_golden_path_success.py",
    "tests/e2e/phase9/test_phase9_error_recovery.py",
    "tests/e2e/phase9/test_phase9_integration_disconnect.py",
]

OPTIONAL_TEST_FILES = [
    "tests/e2e/phase9/test_phase9_partial_grant.py",
]


def _run_pytest(repo_root: Path, tests: list[str]) -> dict[str, Any]:
    cmd = [sys.executable, "-m", "pytest", *tests, "-q", "-m", "e2e"]
    proc = subprocess.run(cmd, cwd=repo_root, capture_output=True, text=True, check=False)
    return {
        "command": " ".join(cmd),
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "pass": proc.returncode == 0,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Check Phase9 required E2E scenario coverage")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--run-tests", action="store_true")
    parser.add_argument("--out", default="evidence/phase9/e2e_gate_result.json")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    errors: list[str] = []
    checks: list[dict[str, Any]] = []

    matrix_path = repo_root / "docs/testing/phase9_e2e_matrix.md"
    matrix_ok = matrix_path.exists()
    checks.append({"name": "phase9_e2e_matrix_doc", "pass": matrix_ok})
    if not matrix_ok:
        errors.append("missing_required_file:docs/testing/phase9_e2e_matrix.md")

    missing_required = [path for path in REQUIRED_TEST_FILES if not (repo_root / path).exists()]
    checks.append({"name": "required_e2e_tests", "pass": len(missing_required) == 0, "missing": missing_required})
    if missing_required:
        errors.extend(f"missing_required_e2e:{item}" for item in missing_required)

    optional_found = [path for path in OPTIONAL_TEST_FILES if (repo_root / path).exists()]
    checks.append({"name": "optional_partial_grant_e2e_present", "pass": len(optional_found) > 0, "found": optional_found})

    if args.run_tests and not missing_required:
        run_result = _run_pytest(repo_root, REQUIRED_TEST_FILES)
        checks.append({"name": "required_e2e_runtime", **run_result})
        if not run_result["pass"]:
            errors.append("required_e2e_runtime_failed")

    final = {"pass": len(errors) == 0, "errors": errors, "checks": checks}
    print(json.dumps(final, ensure_ascii=False, indent=2))
    out_path = (repo_root / args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(final, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if final["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
