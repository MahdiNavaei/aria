#!/usr/bin/env python3
"""Phase9 performance budget gate."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


REQUIRED_FILES = [
    "docs/product/performance_budgets.md",
    "docs/product/golden_path_telemetry.md",
    "observability/perf/perf_budgets.json",
    "observability/perf/baseline_perf_snapshot.json",
]


def _read_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        msg = f"Expected object JSON in {path}"
        raise ValueError(msg)
    return payload


def _check_threshold(*, current: float, limit: float, label: str, errors: list[str], checks: list[dict[str, Any]]) -> None:
    ok = float(current) <= float(limit)
    checks.append(
        {
            "name": label,
            "pass": ok,
            "current": float(current),
            "limit": float(limit),
        },
    )
    if not ok:
        errors.append(f"budget_exceeded:{label}:{current}>{limit}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Check Phase9 performance budgets")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument(
        "--current-snapshot",
        default="observability/perf/baseline_perf_snapshot.json",
        help="Path to current measured snapshot (JSON)",
    )
    parser.add_argument("--out", default="evidence/phase9/perf_gate_result.json")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    errors: list[str] = []
    checks: list[dict[str, Any]] = []

    missing = [path for path in REQUIRED_FILES if not (repo_root / path).exists()]
    checks.append({"name": "required_files", "pass": len(missing) == 0, "missing": missing})
    if missing:
        errors.extend(f"missing_required_file:{item}" for item in missing)

    budgets_path = repo_root / "observability/perf/perf_budgets.json"
    current_path = (repo_root / args.current_snapshot).resolve()
    if not budgets_path.exists() or not current_path.exists():
        payload = {"pass": False, "errors": errors + ["missing_budget_or_snapshot"], "checks": checks}
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        out_path = (repo_root / args.out).resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return 1

    budgets = _read_json(budgets_path)
    current = _read_json(current_path)

    resource_budget = budgets.get("resource_budgets", {})
    resource_current = current.get("resource_metrics", {})
    cwv_budget = budgets.get("cwv_targets", {})
    cwv_current = current.get("cwv", {})
    lighthouse_budget = budgets.get("lighthouse", {})
    lighthouse_current = current.get("lighthouse", {})

    _check_threshold(
        current=float(resource_current.get("js_total_kb", 0.0)),
        limit=float(resource_budget.get("js_total_kb_max", 0.0)),
        label="js_total_kb",
        errors=errors,
        checks=checks,
    )
    _check_threshold(
        current=float(resource_current.get("critical_path_kb", 0.0)),
        limit=float(resource_budget.get("critical_path_kb_max", 0.0)),
        label="critical_path_kb",
        errors=errors,
        checks=checks,
    )
    _check_threshold(
        current=float(resource_current.get("images_total_kb", 0.0)),
        limit=float(resource_budget.get("images_total_kb_max", 0.0)),
        label="images_total_kb",
        errors=errors,
        checks=checks,
    )

    _check_threshold(
        current=float(cwv_current.get("lcp_seconds", 0.0)),
        limit=float(cwv_budget.get("lcp_seconds_max", 0.0)),
        label="cwv_lcp_seconds",
        errors=errors,
        checks=checks,
    )
    _check_threshold(
        current=float(cwv_current.get("inp_ms", 0.0)),
        limit=float(cwv_budget.get("inp_ms_max", 0.0)),
        label="cwv_inp_ms",
        errors=errors,
        checks=checks,
    )
    _check_threshold(
        current=float(cwv_current.get("cls", 0.0)),
        limit=float(cwv_budget.get("cls_max", 0.0)),
        label="cwv_cls",
        errors=errors,
        checks=checks,
    )

    perf_score_current = float(lighthouse_current.get("performance_score", 0.0))
    perf_score_min = float(lighthouse_budget.get("performance_score_min", 0.0))
    perf_ok = perf_score_current >= perf_score_min
    checks.append(
        {
            "name": "lighthouse_performance_score",
            "pass": perf_ok,
            "current": perf_score_current,
            "min": perf_score_min,
        },
    )
    if not perf_ok:
        errors.append(f"budget_below_min:lighthouse_performance_score:{perf_score_current}<{perf_score_min}")

    final = {
        "pass": len(errors) == 0,
        "errors": errors,
        "checks": checks,
        "budgets_path": str(budgets_path),
        "current_snapshot": str(current_path),
    }
    print(json.dumps(final, ensure_ascii=False, indent=2))
    out_path = (repo_root / args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(final, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if final["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
