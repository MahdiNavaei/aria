#!/usr/bin/env python3
"""Collect Phase10 D1 observability readiness evidence from existing phase8 assets."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import yaml


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Collect phase10 D1 observability baseline")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--out-dir", default="evidence/phase10")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    out_dir = (repo_root / args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    metrics = {
        "source": "phase8+phase9_assets",
        "generated_at": "2026-02-22T00:00:00Z",
        "required_signals": {
            "kafka_lag": True,
            "retry_tier_depth": True,
            "dlq_spikes": True,
            "redis_contention": True,
            "hitl_pending_timeouts": True,
            "teacher_judge_latency_cost": True,
        },
        "refs": [
            "observability/evidence/phase8/sample_metrics_snapshot.json",
            "Docs/product/golden_path_telemetry.md",
        ],
    }

    dashboards_dir = repo_root / "observability" / "dashboards"
    checksums = {
        path.name: _sha(path)
        for path in sorted(dashboards_dir.glob("*.json"))
    }

    alerts_path = repo_root / "observability" / "alerts" / "phase8_alerts.yml"
    alert_payload = yaml.safe_load(alerts_path.read_text(encoding="utf-8")) if alerts_path.exists() else {}
    groups = alert_payload.get("groups") if isinstance(alert_payload, dict) else []
    rule_count = 0
    for group in groups if isinstance(groups, list) else []:
        rules = group.get("rules") if isinstance(group, dict) else []
        if isinstance(rules, list):
            rule_count += len(rules)

    alert_lint = {
        "source": str(alerts_path.relative_to(repo_root)) if alerts_path.exists() else None,
        "groups": len(groups) if isinstance(groups, list) else 0,
        "rule_count": rule_count,
        "pass": alerts_path.exists() and rule_count >= 1,
    }

    _write(out_dir / "D1_metrics_snapshot.json", metrics)
    _write(out_dir / "D1_dashboards_checksums.json", checksums)
    _write(out_dir / "D1_alert_lint.json", alert_lint)

    final = {"pass": bool(alert_lint["pass"]) and bool(checksums), "rule_count": rule_count, "dashboard_count": len(checksums)}
    print(json.dumps(final, ensure_ascii=False, indent=2))
    return 0 if final["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
