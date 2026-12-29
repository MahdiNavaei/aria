#!/usr/bin/env python3
"""Phase9 load/soak readiness gate (configuration and sample artifacts)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


REQUIRED_FILES = [
    "docs/ops/phase9_soak_plan.md",
    "docs/ops/phase9_capacity_assumptions.md",
    "load/phase9/README.md",
    "load/phase9/phase9_soak_metrics_snapshot.json",
    "load/phase9/phase9_soak_summary.md",
]

REQUIRED_METRICS_KEYS = [
    "kafka_lag_max",
    "retry_tier_depth",
    "dlq_rate_per_1k",
    "redis_lock_contention_rate",
    "hitl_pending",
]


def _read_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        msg = f"Expected object in {path}"
        raise ValueError(msg)
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Check Phase9 soak readiness assets")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--out", default="evidence/phase9/soak_readiness_result.json")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    errors: list[str] = []
    checks: list[dict[str, Any]] = []

    missing = [path for path in REQUIRED_FILES if not (repo_root / path).exists()]
    checks.append({"name": "required_files", "pass": len(missing) == 0, "missing": missing})
    if missing:
        errors.extend(f"missing_required_file:{item}" for item in missing)

    snapshot_path = repo_root / "load/phase9/phase9_soak_metrics_snapshot.json"
    if snapshot_path.exists():
        payload = _read_json(snapshot_path)
        missing_keys = [key for key in REQUIRED_METRICS_KEYS if key not in payload]
        checks.append(
            {
                "name": "soak_snapshot_keys",
                "pass": len(missing_keys) == 0,
                "missing_keys": missing_keys,
            },
        )
        if missing_keys:
            errors.extend(f"soak_snapshot_missing_key:{item}" for item in missing_keys)

    final = {"pass": len(errors) == 0, "errors": errors, "checks": checks}
    print(json.dumps(final, ensure_ascii=False, indent=2))
    out_path = (repo_root / args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(final, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if final["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
