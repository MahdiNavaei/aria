"""Learning regression suite runner for artifact promotion gates."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class RegressionRunResult:
    """Machine-readable regression run result."""

    green: bool
    total: int
    passed: int
    failed: int
    report_path: str


def run_eval_suite(
    *,
    eval_cases: list[dict[str, Any]],
    candidate_artifact_payload: dict[str, Any],
    out_dir: str,
) -> RegressionRunResult:
    """Run deterministic eval checks and emit JSON report."""

    checks: list[dict[str, Any]] = []
    payload_text = json.dumps(candidate_artifact_payload, ensure_ascii=False, sort_keys=True, default=str).lower()
    passed = 0
    for case in eval_cases:
        case_id = str(case.get("test_id") or case.get("id") or "eval-case")
        expected = str(case.get("expected_outcome") or "").strip().lower()
        criteria = str(case.get("pass_criteria") or "").strip().lower()
        ok = True
        if expected and expected not in payload_text:
            ok = False
        if criteria and criteria not in payload_text:
            ok = False
        if ok:
            passed += 1
        checks.append(
            {
                "test_id": case_id,
                "pass": ok,
                "expected_outcome": expected,
                "pass_criteria": criteria,
            },
        )

    total = len(checks)
    failed = total - passed
    green = failed == 0
    timestamp = datetime.now(UTC).isoformat()
    run_digest = hashlib.sha256(
        json.dumps({"checks": checks, "payload": candidate_artifact_payload}, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8"),
    ).hexdigest()
    report_payload = {
        "generated_at": timestamp,
        "green": green,
        "total": total,
        "passed": passed,
        "failed": failed,
        "digest": run_digest,
        "checks": checks,
    }
    out_path = Path(out_dir).resolve()
    out_path.mkdir(parents=True, exist_ok=True)
    report_file = out_path / f"learning_eval_report_{run_digest[:12]}.json"
    report_file.write_text(
        json.dumps(report_payload, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    return RegressionRunResult(
        green=green,
        total=total,
        passed=passed,
        failed=failed,
        report_path=str(report_file),
    )

