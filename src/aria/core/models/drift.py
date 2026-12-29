"""Model drift detection based on runtime quality metrics."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field


class DriftMetric(BaseModel):
    """Single metric drift value."""

    name: str
    baseline: float
    current: float
    delta: float
    threshold: float
    drifted: bool


class DriftReport(BaseModel):
    """Drift analysis report."""

    model_id: str
    generated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    metrics: list[DriftMetric] = Field(default_factory=list)
    overall_drifted: bool = False


class ModelDriftDetector:
    """Track baseline metrics and detect drift over time."""

    def __init__(self) -> None:
        self._baselines: dict[str, dict[str, float]] = {}

    def set_baseline(self, model_id: str, metrics: dict[str, float]) -> None:
        """Set baseline metrics for model."""
        self._baselines[model_id] = dict(metrics)

    def evaluate(
        self,
        model_id: str,
        current_metrics: dict[str, float],
        *,
        thresholds: dict[str, float] | None = None,
    ) -> DriftReport:
        """Evaluate current metrics against baseline."""
        baseline = self._baselines.get(model_id, {})
        thresholds = thresholds or {}
        metrics: list[DriftMetric] = []

        for name, current in current_metrics.items():
            base = baseline.get(name, current)
            threshold = thresholds.get(name, 0.1)
            delta = current - base
            drifted = abs(delta) > threshold
            metrics.append(
                DriftMetric(
                    name=name,
                    baseline=base,
                    current=current,
                    delta=delta,
                    threshold=threshold,
                    drifted=drifted,
                ),
            )

        return DriftReport(
            model_id=model_id,
            metrics=metrics,
            overall_drifted=any(item.drifted for item in metrics),
        )

    def get_baseline(self, model_id: str) -> dict[str, float]:
        """Return baseline metrics."""
        return dict(self._baselines.get(model_id, {}))
