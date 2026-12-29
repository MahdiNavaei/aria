#!/usr/bin/env python3
"""Validate learning promotion policy contracts and state machine completeness."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml


_REQUIRED_STATES = {
    "proposed",
    "judged",
    "shadow",
    "pr_ready",
    "canary",
    "staged",
    "promoted",
    "rolled_back",
    "retired",
}
_REQUIRED_GATES = {
    "judge_accept_required_for_policy_patch",
    "judge_score_threshold",
    "eval_green_required_before_canary",
    "canary_required_before_promote",
    "high_risk_requires_two_step_override",
    "auto_apply_in_production_default",
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Check learning promotion policy contract")
    parser.add_argument("--repo-root", default=".")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    policy_path = repo_root / "contracts" / "learning_artifacts" / "promotion_policy.yml"
    if not policy_path.exists():
        payload = {"pass": False, "error": f"missing policy: {policy_path}"}
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 1
    policy = yaml.safe_load(policy_path.read_text(encoding="utf-8")) or {}
    states = set(policy.get("states") or [])
    gates = set((policy.get("gates") or {}).keys())
    rollback = policy.get("rollback_triggers") or {}
    errors: list[str] = []
    missing_states = sorted(_REQUIRED_STATES - states)
    missing_gates = sorted(_REQUIRED_GATES - gates)
    if missing_states:
        errors.append(f"missing states: {missing_states}")
    if missing_gates:
        errors.append(f"missing gates: {missing_gates}")
    for required_metric in (
        "error_rate",
        "regret_rate",
        "safety_incident_rate",
        "latency_increase_ratio",
        "cost_increase_ratio",
        "eval_regression_failures",
    ):
        if required_metric not in rollback:
            errors.append(f"missing rollback trigger: {required_metric}")
    payload = {
        "pass": len(errors) == 0,
        "policy": str(policy_path.relative_to(repo_root)),
        "errors": errors,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

