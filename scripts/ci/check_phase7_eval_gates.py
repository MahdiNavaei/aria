#!/usr/bin/env python3
"""Phase 7 CI gate orchestrator for eval harness."""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from aria.eval_harness.change_detector import detect_subset_for_changes  # noqa: E402
from aria.eval_harness.models import EvalRunConfig  # noqa: E402
from aria.eval_harness.runner import get_eval_harness_runner  # noqa: E402


def _discover_changed_files(repo_root: Path) -> list[str]:
    cmd = ["git", "diff", "--name-only", "HEAD~1", "HEAD"]
    proc = subprocess.run(cmd, cwd=repo_root, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        return []
    return [line.strip() for line in proc.stdout.splitlines() if line.strip()]


def _suite_for_subset(subset: str) -> tuple[str, str]:
    if subset in {"policy", "adapter", "graph", "learning", "golden"}:
        return "nightly", subset
    return "fast", "fast"


def _check_learning_eval_case_presence(changed_files: list[str]) -> dict[str, object]:
    normalized = [item.replace("\\", "/").strip() for item in changed_files if item.strip()]
    learning_changed = any(
        path.startswith(("src/aria/core/learning_artifacts/", "contracts/learning_artifacts/"))
        for path in normalized
    )
    eval_case_changed = any(
        path.startswith(("evals/scenarios/", "evals/suites/", "evals/golden/"))
        for path in normalized
    )
    passed = (not learning_changed) or eval_case_changed
    if not learning_changed:
        reason = "learning artifacts unchanged"
    elif eval_case_changed:
        reason = "learning changes include eval harness scenario/suite updates"
    else:
        reason = "learning changes detected without eval scenario/suite update"
    return {
        "name": "learning_eval_case_presence",
        "pass": passed,
        "learning_changed": learning_changed,
        "eval_case_changed": eval_case_changed,
        "reason": reason,
    }


async def _run_suite(*, suite: str, subset: str) -> dict:
    runner = get_eval_harness_runner()
    report = await runner.run_suite(EvalRunConfig(suite=suite, subset=subset, output_dir="evals/results", use_cache=True))
    return {
        "suite": suite,
        "subset": subset,
        "pass": report.summary.failed == 0,
        "run_id": report.run_id,
        "passed": report.summary.passed,
        "total": report.summary.total,
        "trace_manifest_path": report.trace_manifest_path,
        "replay_proof_path": report.replay_proof_path,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Phase7 eval harness CI gate")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--changed-file", action="append", default=[])
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    changed = [item for item in args.changed_file if item.strip()]
    if not changed:
        changed = _discover_changed_files(repo_root)
    selection = detect_subset_for_changes(changed)
    learning_eval_case_check = _check_learning_eval_case_presence(changed)

    fast_result = asyncio.run(_run_suite(suite="golden", subset="fast"))
    selected_suite, selected_subset = _suite_for_subset(selection.subset)
    selected_result = asyncio.run(_run_suite(suite=selected_suite, subset=selected_subset))

    checks = [
        learning_eval_case_check,
        {"name": "golden_suite_fast", **fast_result},
        {"name": "subset_suite", "subset_reason": selection.reasons, **selected_result},
    ]
    passed = all(bool(item.get("pass")) for item in checks)
    payload = {"pass": passed, "changed_files": changed, "detected_subset": selection.subset, "checks": checks}
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
