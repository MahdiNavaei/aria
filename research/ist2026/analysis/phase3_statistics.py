"""Scenario-clustered descriptive statistics for future Phase 3 runs."""

from __future__ import annotations

import random
import statistics
from collections import defaultdict
from typing import Any


def _quantile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, max(0, round((len(ordered) - 1) * q)))]


def clustered_rate_ci(rows: list[dict[str, Any]], outcome: str, *, draws: int = 2000, seed: int = 20260811) -> dict[str, Any]:
    """Bootstrap whole scenario clusters; repeats within a scenario stay linked."""
    clusters: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        clusters[str(row["scenario_id"])].append(row)
    if not clusters:
        return {"n": 0, "numerator": 0, "rate": None, "ci95": [None, None]}
    numerator = sum(bool(row.get(outcome)) for row in rows)
    rng = random.Random(seed)
    names = sorted(clusters)
    samples: list[float] = []
    for _ in range(draws):
        sampled = [clusters[rng.choice(names)] for _ in names]
        flattened = [row for cluster in sampled for row in cluster]
        samples.append(sum(bool(row.get(outcome)) for row in flattened) / len(flattened))
    return {
        "n": len(rows),
        "numerator": numerator,
        "denominator": len(rows),
        "rate": numerator / len(rows),
        "ci95": [_quantile(samples, 0.025), _quantile(samples, 0.975)],
        "cluster_unit": "scenario_id",
        "bootstrap_draws": draws,
    }


def comparative_effect(rows: list[dict[str, Any]], outcome: str, baseline: str, treatment: str) -> dict[str, Any]:
    base = clustered_rate_ci([row for row in rows if row.get("configuration") == baseline], outcome)
    treated = clustered_rate_ci([row for row in rows if row.get("configuration") == treatment], outcome)
    base_rate, treatment_rate = base["rate"], treated["rate"]
    return {
        "outcome": outcome,
        "baseline_configuration": baseline,
        "treatment_configuration": treatment,
        "baseline_summary": base,
        "treatment_summary": treated,
        "risk_difference": None if base_rate is None or treatment_rate is None else treatment_rate - base_rate,
        "risk_ratio": None if not base_rate else treatment_rate / base_rate,
    }


def latency_summary(rows: list[dict[str, Any]], field: str = "latency_ms") -> dict[str, Any]:
    values = [float(row[field]) for row in rows if row.get(field) is not None]
    if not values:
        return {"n": 0, "median_ms": None, "p95_ms": None}
    return {"n": len(values), "median_ms": statistics.median(values), "p95_ms": _quantile(values, 0.95)}
