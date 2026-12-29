#!/usr/bin/env python3
"""Validate upstream scorecard policy from vendor contract."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import yaml


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    return data if isinstance(data, dict) else {}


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

    for vendor in vendors:
        if not isinstance(vendor, dict):
            continue
        name = str(vendor.get("name") or "unknown")
        score = vendor.get("scorecard_score")
        if score is None:
            failures.append({"name": name, "reason": "missing_scorecard_score"})
            continue
        try:
            numeric = float(score)
        except Exception:
            failures.append({"name": name, "reason": "invalid_scorecard_score"})
            continue
        checked.append({"name": name, "scorecard_score": numeric})
        if numeric < float(args.min_score):
            failures.append({"name": name, "reason": "below_min_score", "scorecard_score": numeric})

    payload = {
        "pass": len(failures) == 0,
        "contract": str(contract_path.relative_to(repo_root)) if contract_path.exists() else str(contract_path),
        "checked": checked,
        "failures": failures,
        "min_score": float(args.min_score),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
