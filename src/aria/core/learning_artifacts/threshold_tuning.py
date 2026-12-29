"""Baseline-driven threshold tuning utilities for learning rollout controls."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
import json
from pathlib import Path
from statistics import quantiles
from typing import Any


_METRICS = (
    "error_rate",
    "regret_rate",
    "safety_incident_rate",
    "latency_increase_ratio",
    "cost_increase_ratio",
)


@dataclass(slots=True)
class ThresholdProposalResult:
    """Computed proposal payload paths."""

    summary_path: str
    patch_path: str
    sample_count: int


def compute_metric_baselines(samples: dict[str, list[float]]) -> dict[str, dict[str, float]]:
    """Compute deterministic p50/p95/p99 baselines for each metric."""

    output: dict[str, dict[str, float]] = {}
    for metric, values in sorted(samples.items()):
        filtered = sorted(float(item) for item in values)
        if not filtered:
            output[metric] = {"p50": 0.0, "p95": 0.0, "p99": 0.0}
            continue
        p50 = filtered[max(0, int(round((len(filtered) - 1) * 0.50)))]
        if len(filtered) == 1:
            p95 = filtered[0]
            p99 = filtered[0]
        else:
            qs = quantiles(filtered, n=100, method="inclusive")
            p95 = qs[94]
            p99 = qs[98]
        output[metric] = {"p50": round(p50, 6), "p95": round(p95, 6), "p99": round(p99, 6)}
    return output


def collect_rollout_metric_samples(*, event_files: list[Path], lookback_days: int) -> dict[str, list[float]]:
    """Collect rollback-related metric samples from rollout event logs."""

    cutoff = datetime.now(UTC) - timedelta(days=max(1, int(lookback_days)))
    samples: dict[str, list[float]] = {metric: [] for metric in _METRICS}
    for file_path in sorted(event_files):
        if not file_path.exists():
            continue
        for line in file_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            at_raw = str(event.get("at") or "").strip()
            try:
                at_value = datetime.fromisoformat(at_raw.replace("Z", "+00:00"))
            except ValueError:
                continue
            if at_value.tzinfo is None:
                at_value = at_value.replace(tzinfo=UTC)
            if at_value < cutoff:
                continue
            metrics = event.get("metrics_snapshot")
            if not isinstance(metrics, dict):
                continue
            for metric in _METRICS:
                if metric in metrics:
                    try:
                        samples[metric].append(float(metrics[metric]))
                    except (TypeError, ValueError):
                        continue
    return samples


def build_threshold_patch(
    *,
    current_thresholds: dict[str, float],
    baselines: dict[str, dict[str, float]],
) -> dict[str, float]:
    """Generate conservative proposal patch from baseline p99 values."""

    patch: dict[str, float] = {}
    for metric in _METRICS:
        current = float(current_thresholds.get(metric, 0.0) or 0.0)
        p99 = float((baselines.get(metric) or {}).get("p99", 0.0) or 0.0)
        proposed = max(current, round(p99 * 1.10, 6))
        patch[metric] = proposed
    return patch


def write_threshold_proposal(
    *,
    baselines: dict[str, dict[str, float]],
    current_thresholds: dict[str, float],
    patch: dict[str, float],
    sample_count: int,
    out_json: Path,
    out_patch: Path,
) -> ThresholdProposalResult:
    """Persist proposal summary and patch files for PR review."""

    now = datetime.now(UTC).isoformat()
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_patch.parent.mkdir(parents=True, exist_ok=True)
    summary = {
        "generated_at": now,
        "sample_count": sample_count,
        "auto_applied": False,
        "baselines": baselines,
        "current_thresholds": current_thresholds,
        "proposed_thresholds": patch,
    }
    out_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")

    patch_lines = [
        "learning_artifacts:",
        "  rollback_thresholds:",
    ]
    for key, value in sorted(patch.items()):
        patch_lines.append(f"    {key}: {value}")
    out_patch.write_text("\n".join(patch_lines) + "\n", encoding="utf-8")
    return ThresholdProposalResult(
        summary_path=str(out_json.resolve()),
        patch_path=str(out_patch.resolve()),
        sample_count=sample_count,
    )

