#!/usr/bin/env python3
"""Run Phase-03 safety suites and store deterministic evidence logs."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _run(command: list[str], *, cwd: Path, log_path: Path) -> dict[str, Any]:
    env = dict(os.environ)
    py_path = str((cwd / "src").resolve())
    env["PYTHONPATH"] = py_path if not env.get("PYTHONPATH") else f"{py_path}{os.pathsep}{env['PYTHONPATH']}"
    proc = subprocess.run(command, cwd=cwd, capture_output=True, text=True, check=False, env=env)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    body = "\n".join(
        [
            f"$ {' '.join(command)}",
            "",
            proc.stdout.rstrip(),
            "",
            proc.stderr.rstrip(),
        ],
    ).strip() + "\n"
    log_path.write_text(body, encoding="utf-8")
    return {
        "command": " ".join(command),
        "returncode": proc.returncode,
        "log_path": str(log_path.as_posix()),
        "pass": proc.returncode == 0,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Phase-03 safety test suites")
    parser.add_argument("--repo-root", default=".", help="Repository root")
    parser.add_argument(
        "--artifacts-root",
        default="Docs/Persian/QA/report/Phase-03-Safety/artifacts",
        help="Phase-03 artifacts root",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    repo_root = Path(args.repo_root).resolve()
    artifacts_root = (repo_root / args.artifacts_root).resolve()
    artifacts_root.mkdir(parents=True, exist_ok=True)

    suites: list[tuple[str, list[str], Path]] = [
        (
            "hitl_safety",
            [
                sys.executable,
                "-m",
                "pytest",
                "tests/unit/test_hitl_node.py",
                "tests/unit/hitl/test_timeout_worker.py",
                "tests/unit/hitl/test_timeout_worker_atomic.py",
                "tests/unit/hitl/test_timeout_worker_leader.py",
                "tests/integration/test_safety_integration.py",
                "tests/integration/test_hitl_timeout_multi_worker.py",
                "tests/integration/test_hitl_timeout_cas_with_response_race.py",
                "tests/integration/test_hitl_multi_worker_no_double_move.py",
                "tests/integration/test_phase5_high_risk_confirmation_gate.py",
                "-q",
            ],
            artifacts_root / "hitl/logs/phase03_hitl_suite.log",
        ),
        (
            "mcp_sandbox",
            [
                sys.executable,
                "-m",
                "pytest",
                "tests/unit/core/hand/test_sandbox_phase5.py",
                "tests/unit/qa_phase3/test_phase03_sandbox_rules.py",
                "tests/unit/core/policy_wall/test_safe_path_and_command_rules.py",
                "tests/integration/test_phase5_sandbox_block_and_evidence.py",
                "tests/integration/test_phase4_replay_cannot_bypass_policy.py",
                "-q",
            ],
            artifacts_root / "mcp/commands/phase03_mcp_suite.log",
        ),
        (
            "tenant_isolation",
            [
                sys.executable,
                "-m",
                "pytest",
                "tests/unit/core/test_memory_guardrails.py",
                "tests/unit/adapters/test_state_store_hitl_prefixing.py",
                "tests/unit/qa_phase3/test_phase03_tenant_keying.py",
                "tests/integration/qa_phase3/test_phase03_tenant_ws_isolation.py",
                "-q",
            ],
            artifacts_root / "tenant/simulations/phase03_tenant_suite.log",
        ),
        (
            "prompt_injection",
            [
                sys.executable,
                "-m",
                "pytest",
                "tests/unit/core/brain/test_injection_safety.py",
                "tests/unit/core/hand/test_untrusted_content_guard.py",
                "tests/unit/core/policy_wall/test_input_firewall.py",
                "tests/unit/core/policy_wall/test_action_firewall.py",
                "-q",
            ],
            artifacts_root / "injection/tool/phase03_injection_suite.log",
        ),
        (
            "self_learning_guard",
            [
                sys.executable,
                "-m",
                "pytest",
                "tests/unit/core/learning_artifacts/test_governance_gates.py",
                "tests/integration/test_phase3_replay_no_double_learning_apply.py",
                "tests/integration/test_phase3_teacher_timeout_ladder_fallback.py",
                "tests/integration/test_phase3_teacher_judge_loop_on_demand.py",
                "tests/unit/core/test_replay.py",
                "-q",
            ],
            artifacts_root / "learning/replay/phase03_learning_suite.log",
        ),
    ]

    results: list[dict[str, Any]] = []
    for suite_name, command, log_path in suites:
        outcome = _run(command, cwd=repo_root, log_path=log_path)
        outcome["suite"] = suite_name
        results.append(outcome)

    summary = {
        "generated_at": _now_iso(),
        "repo_root": str(repo_root.as_posix()),
        "artifacts_root": str(artifacts_root.as_posix()),
        "suites": results,
        "overall_pass": all(bool(item["pass"]) for item in results),
        "failed_suites": [item["suite"] for item in results if not bool(item["pass"])],
    }
    summary_path = artifacts_root / "logs/phase03_suite_summary.json"
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")

    return 0 if summary["overall_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
