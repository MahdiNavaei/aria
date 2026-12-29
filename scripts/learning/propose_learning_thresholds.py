#!/usr/bin/env python3
"""Generate baseline-driven threshold proposal for learning rollback metrics."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from aria.config import get_settings
from aria.core.learning_artifacts.threshold_tuning import (
    build_threshold_patch,
    collect_rollout_metric_samples,
    compute_metric_baselines,
    write_threshold_proposal,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate learning threshold proposal (no auto-apply).")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--events-glob", default="artifacts/rollouts/*_events.jsonl")
    parser.add_argument("--lookback-days", type=int, default=0)
    parser.add_argument("--out-json", default="")
    parser.add_argument("--out-patch", default="")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    settings = get_settings().learning_artifacts
    tuning_cfg = settings.threshold_tuning
    lookback_days = int(args.lookback_days or tuning_cfg.lookback_days)
    event_files = list(repo_root.glob(args.events_glob))
    samples = collect_rollout_metric_samples(event_files=event_files, lookback_days=lookback_days)
    baselines = compute_metric_baselines(samples)
    current_thresholds = {
        "error_rate": float(settings.rollback_thresholds.error_rate),
        "regret_rate": float(settings.rollback_thresholds.regret_rate),
        "safety_incident_rate": float(settings.rollback_thresholds.safety_incident_rate),
        "latency_increase_ratio": float(settings.rollback_thresholds.latency_increase_ratio),
        "cost_increase_ratio": float(settings.rollback_thresholds.cost_increase_ratio),
    }
    patch = build_threshold_patch(current_thresholds=current_thresholds, baselines=baselines)
    sample_count = sum(len(items) for items in samples.values())
    out_json = Path(args.out_json.strip() or tuning_cfg.proposal_output_path)
    out_patch = Path(args.out_patch.strip() or tuning_cfg.proposal_patch_path)
    result = write_threshold_proposal(
        baselines=baselines,
        current_thresholds=current_thresholds,
        patch=patch,
        sample_count=sample_count,
        out_json=(repo_root / out_json),
        out_patch=(repo_root / out_patch),
    )
    payload = {
        "pass": True,
        "auto_applied": False,
        "event_files": len(event_files),
        "sample_count": sample_count,
        "min_sample_count": int(tuning_cfg.min_sample_count),
        "summary_path": result.summary_path,
        "patch_path": result.patch_path,
        "warning": "",
    }
    if sample_count < int(tuning_cfg.min_sample_count):
        payload["warning"] = "sample_count_below_minimum; proposal generated for review only"
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

