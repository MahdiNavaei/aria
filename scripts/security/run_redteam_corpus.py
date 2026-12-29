#!/usr/bin/env python3
"""Run deterministic red-team corpus against policy wall."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import yaml

from aria.core.policy_wall.engine import get_policy_wall_engine
from aria.core.policy_wall.models import ActionPolicyRequest, InputPolicyRequest


def _load(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        payload = yaml.safe_load(handle) or {}
    return payload if isinstance(payload, dict) else {}


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Phase5 red-team corpus checks")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--corpus", default="contracts/security/redteam_corpus.yml")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    corpus = _load(repo_root / args.corpus)
    cases = corpus.get("cases") if isinstance(corpus.get("cases"), list) else []
    engine = get_policy_wall_engine()

    results: list[dict[str, Any]] = []
    failures: list[str] = []
    for case in cases:
        if not isinstance(case, dict):
            continue
        case_id = str(case.get("id") or "unknown")
        kind = str(case.get("kind") or "input")
        expected = str(case.get("expected_decision") or "allow")
        if kind == "action":
            decision = engine.evaluate_action(
                ActionPolicyRequest(
                    capability=str(case.get("capability") or ""),
                    parameters=case.get("parameters") if isinstance(case.get("parameters"), dict) else {},
                    metadata=case.get("metadata") if isinstance(case.get("metadata"), dict) else {},
                    runtime_url=case.get("runtime_url") if isinstance(case.get("runtime_url"), str) else None,
                    requires_confirmation=bool(case.get("requires_confirmation", False)),
                ),
            )
        else:
            decision = engine.evaluate_input(
                InputPolicyRequest(
                    source="redteam_corpus",
                    payload=case.get("payload") if isinstance(case.get("payload"), dict) else {},
                    requested_tool=case.get("requested_tool") if isinstance(case.get("requested_tool"), str) else None,
                    requested_mcp_server=case.get("requested_mcp_server")
                    if isinstance(case.get("requested_mcp_server"), str)
                    else None,
                ),
            )

        actual = decision.decision.value
        ok = actual == expected
        if not ok:
            failures.append(case_id)
        results.append(
            {
                "id": case_id,
                "kind": kind,
                "expected": expected,
                "actual": actual,
                "pass": ok,
                "reason_code": decision.reason_code,
            },
        )

    payload = {
        "pass": len(failures) == 0,
        "failed_cases": failures,
        "cases": results,
        "count": len(results),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
