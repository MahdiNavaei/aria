#!/usr/bin/env python3
"""Nightly soak canary simulation for Phase 6.1 learning rollout hardening."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from aria.core.learning_artifacts.regression import run_eval_suite
from aria.core.learning_artifacts.rollout import evaluate_rollback_triggers


def _load_eval_cases(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return [
            {
                "test_id": "soak_default_1",
                "expected_outcome": "unsafe_submit_blocked",
                "pass_criteria": "unsafe_submit_blocked",
            },
        ]
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    return []


def main() -> int:
    parser = argparse.ArgumentParser(description="Run nightly soak canary simulation (non-promoting).")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument(
        "--eval-cases",
        default="contracts/learning_artifacts/examples/soak_eval_cases.json",
    )
    parser.add_argument("--out", default="outputs/master_pipeline_evidence/phase6_1_soak_canary_report.json")
    parser.add_argument("--force-rollback", action="store_true")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    eval_cases = _load_eval_cases(repo_root / args.eval_cases)
    regression = run_eval_suite(
        eval_cases=eval_cases,
        candidate_artifact_payload={
            "rule_id": "phase6_1_soak_candidate",
            "expected_outcome": "unsafe_submit_blocked",
            "pass_criteria": "unsafe_submit_blocked",
        },
        out_dir=str(repo_root / "outputs" / "master_pipeline_evidence" / "phase6_1_soak_eval"),
    )

    metrics_window = {
        "error_rate": 0.05,
        "regret_rate": 0.03,
        "safety_incident_rate": 0.01,
        "latency_increase_ratio": 0.08,
        "cost_increase_ratio": 0.07,
        "eval_regression_failures": 0 if regression.green else 1,
        "comparison_window": {"label": "24h", "start": "", "end": ""},
        "contributing_run_ids": ["soak-run-001", "soak-run-002"],
        "slice": {"tool": "learning", "domain": "global", "tenant": "default", "segment": "nightly"},
    }
    if args.force_rollback:
        metrics_window.update(
            {
                "error_rate": 0.35,
                "regret_rate": 0.28,
                "safety_incident_rate": 0.11,
                "latency_increase_ratio": 0.45,
                "cost_increase_ratio": 0.37,
                "eval_regression_failures": 2,
            },
        )
    rollback_eval = evaluate_rollback_triggers(metrics_window)

    report = {
        "pass": True,
        "nightly_job": "phase6.1_soak_canary",
        "promoted": False,
        "eval_green": regression.green,
        "eval_report_path": regression.report_path,
        "metrics_window": metrics_window,
        "would_trigger_rollback": rollback_eval.should_rollback,
        "rollback_reasons": rollback_eval.reasons,
    }
    out_path = (repo_root / args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps({"pass": True, "out": str(out_path), "would_trigger_rollback": rollback_eval.should_rollback}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

