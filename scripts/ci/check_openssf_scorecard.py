#!/usr/bin/env python3
"""Validate upstream scorecard policy from vendor contract."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any

import yaml


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    return data if isinstance(data, dict) else {}



_PINNED_CHECKS = {
    "Binary-Artifacts", "CI-Tests", "Code-Review", "Dangerous-Workflow",
    "License", "Pinned-Dependencies", "Security-Policy", "Token-Permissions",
    "Vulnerabilities",
}
_SCORECARD_TOOL_COMMIT = "d7552fb3cdc05e9f6426177d3328887304fce554"


def _verify_pinned_evidence(
    repo_root: Path, vendor: dict[str, Any], score: float
) -> tuple[str | None, dict[str, Any]]:
    evidence = vendor.get("scorecard_evidence")
    if not isinstance(evidence, dict) or evidence.get("scope") != "pinned_commit_supported_checks":
        return "missing_scorecard_evidence", {}
    try:
        # Only the checked-in evidence directory is a valid report source.
        path = (repo_root / str(evidence["report"])).resolve()
        evidence_root = (repo_root / "evidence/vendor-scorecard").resolve()
        if (
            not evidence_root.is_relative_to(repo_root)
            or not path.is_relative_to(evidence_root)
            or not path.is_file()
        ):
            raise ValueError("untrusted evidence path")
        for field in ("workflow_run", "artifact_id"):
            value = evidence[field]
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise ValueError("missing artifact identity")
        if not re.fullmatch(r"[a-f0-9]{64}", str(evidence["artifact_zip_sha256"])):
            raise ValueError("invalid artifact digest")
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != evidence["sha256"]:
            raise ValueError("report digest mismatch")
        report = json.loads(raw)
        expected_repo = str(vendor["source_url"]).removeprefix("https://")
        if (
            report["repo"]["name"].lower() != expected_repo.lower()
            or report["repo"]["commit"] != vendor["pinned_ref"]
            or report["scorecard"]["commit"] != _SCORECARD_TOOL_COMMIT
            or report["scorecard"]["version"] != "v5.7.0"
            or isinstance(report["score"], bool)
            or float(report["score"]) != score
        ):
            raise ValueError("report identity mismatch")
        checks = report["checks"]
        if not isinstance(checks, list) or len(checks) != len(_PINNED_CHECKS):
            raise ValueError("incomplete pinned-commit report")
        if {check["name"] for check in checks} != _PINNED_CHECKS:
            raise ValueError("incomplete pinned-commit checks")
        for check in checks:
            value = check["score"]
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError("invalid check score")
            if not math.isfinite(value) or not 0 <= value <= 10:
                raise ValueError("inconclusive or invalid check score")
        vulnerability = next(check for check in checks if check["name"] == "Vulnerabilities")
        return None, {
            "scope": evidence["scope"],
            "report_sha256": evidence["sha256"],
            "workflow_run": evidence.get("workflow_run"),
            "vulnerability_score": vulnerability["score"],
            "vulnerability_reason": str(vulnerability.get("reason") or ""),
        }
    except (OSError, KeyError, TypeError, ValueError, AttributeError):
        return "invalid_scorecard_evidence", {}

def main() -> int:
    parser = argparse.ArgumentParser(description="Check OpenSSF scorecard contract policy")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--contract", default="contracts/supply_chain/vendor_sources.yml")
    parser.add_argument("--min-score", type=float, default=5.0)
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    contract_path = repo_root / args.contract
    contract = _load_yaml(contract_path)

    vendors = contract.get("vendors") if isinstance(contract.get("vendors"), list) else []
    failures: list[dict[str, Any]] = []
    checked: list[dict[str, Any]] = []

    if not vendors:
        failures.append({"name": "contract", "reason": "missing_vendor_records"})
    if not math.isfinite(args.min_score) or not 0 <= args.min_score <= 10:
        failures.append({"name": "contract", "reason": "invalid_minimum_score"})

    for vendor in vendors:
        if not isinstance(vendor, dict):
            failures.append({"name": "contract", "reason": "invalid_vendor_record"})
            continue
        name = str(vendor.get("name") or "unknown")
        score = vendor.get("scorecard_score")
        if score is None:
            failures.append({"name": name, "reason": "missing_scorecard_score"})
            continue
        try:
            if isinstance(score, bool):
                raise ValueError("boolean is not a score")
            numeric = float(score)
            if not math.isfinite(numeric) or not 0 <= numeric <= 10:
                raise ValueError("score out of range")
        except (TypeError, ValueError):
            failures.append({"name": name, "reason": "invalid_scorecard_score"})
            continue
        verified: dict[str, Any] = {}
        # The production contract must be backed by an identity-bound raw report.
        # Alternate score-only fixtures are retained for threshold unit tests.
        if (
            contract_path.resolve() == (repo_root / "contracts/supply_chain/vendor_sources.yml").resolve()
            or "pinned_ref" in vendor
        ):
            error, verified = _verify_pinned_evidence(repo_root, vendor, numeric)
            if error:
                failures.append({"name": name, "reason": error})
                continue
        checked.append({"name": name, "scorecard_score": numeric, **verified})
        if numeric < float(args.min_score):
            failures.append({"name": name, "reason": "below_min_score", "scorecard_score": numeric})

    payload = {
        "pass": len(failures) == 0,
        "contract": str(contract_path.relative_to(repo_root))
        if contract_path.exists()
        else str(contract_path),
        "checked": checked,
        "failures": failures,
        "min_score": float(args.min_score) if math.isfinite(args.min_score) else None,
        # Aggregate score is not a vulnerability clearance. Expose open findings
        # separately for deployment and dependency review.
        "vulnerability_review_required": [
            {"name": item["name"], "reason": item["vulnerability_reason"]}
            for item in checked if item.get("vulnerability_score", 10) < 10
        ],
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
