from __future__ import annotations

from datetime import UTC, datetime
import json
from pathlib import Path

from aria.core.learning_artifacts.threshold_tuning import (
    build_threshold_patch,
    collect_rollout_metric_samples,
    compute_metric_baselines,
)


def test_phase6_1_threshold_baselines_are_deterministic() -> None:
    baselines = compute_metric_baselines(
        {
            "error_rate": [0.1, 0.2, 0.3, 0.2, 0.5],
            "latency_increase_ratio": [0.01, 0.05, 0.03, 0.02],
        },
    )
    assert baselines["error_rate"]["p50"] == 0.2
    assert baselines["error_rate"]["p95"] >= baselines["error_rate"]["p50"]
    assert baselines["error_rate"]["p99"] >= baselines["error_rate"]["p95"]
    assert baselines["latency_increase_ratio"]["p50"] == 0.03


def test_phase6_1_threshold_patch_is_proposal_only_and_conservative() -> None:
    patch = build_threshold_patch(
        current_thresholds={
            "error_rate": 0.12,
            "regret_rate": 0.10,
            "safety_incident_rate": 0.04,
            "latency_increase_ratio": 0.25,
            "cost_increase_ratio": 0.30,
        },
        baselines={
            "error_rate": {"p50": 0.05, "p95": 0.09, "p99": 0.10},
            "regret_rate": {"p50": 0.01, "p95": 0.03, "p99": 0.05},
            "safety_incident_rate": {"p50": 0.005, "p95": 0.01, "p99": 0.02},
            "latency_increase_ratio": {"p50": 0.1, "p95": 0.2, "p99": 0.2},
            "cost_increase_ratio": {"p50": 0.1, "p95": 0.2, "p99": 0.25},
        },
    )
    assert patch["error_rate"] == 0.12
    assert patch["regret_rate"] == 0.10
    assert patch["safety_incident_rate"] == 0.04


def test_phase6_1_collect_rollout_samples_from_recent_events(tmp_path) -> None:
    events_path = tmp_path / "events.jsonl"
    payload = {
        "at": datetime.now(UTC).isoformat(),
        "metrics_snapshot": {
            "error_rate": 0.22,
            "regret_rate": 0.11,
            "safety_incident_rate": 0.05,
            "latency_increase_ratio": 0.31,
            "cost_increase_ratio": 0.4,
        },
    }
    events_path.write_text(json.dumps(payload) + "\n", encoding="utf-8")
    samples = collect_rollout_metric_samples(event_files=[Path(events_path)], lookback_days=14)
    assert samples["error_rate"] == [0.22]
    assert samples["cost_increase_ratio"] == [0.4]
