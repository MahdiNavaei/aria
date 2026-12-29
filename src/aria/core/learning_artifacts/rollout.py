"""Rollout controller and rollback trigger evaluation."""

from __future__ import annotations

from typing import Any

from aria.config import get_settings
from aria.core.learning_artifacts.models import RollbackEvaluation


def evaluate_rollback_triggers(metrics: dict[str, Any]) -> RollbackEvaluation:
    """Evaluate rollback conditions from one metrics window."""

    cfg = get_settings().learning_artifacts.rollback_thresholds
    reasons: list[str] = []
    error_rate = float(metrics.get("error_rate", 0.0) or 0.0)
    regret_rate = float(metrics.get("regret_rate", 0.0) or 0.0)
    safety_incident_rate = float(metrics.get("safety_incident_rate", 0.0) or 0.0)
    latency_ratio = float(metrics.get("latency_increase_ratio", 0.0) or 0.0)
    cost_ratio = float(metrics.get("cost_increase_ratio", 0.0) or 0.0)
    eval_failures = int(metrics.get("eval_regression_failures", 0) or 0)

    if error_rate > float(cfg.error_rate):
        reasons.append("error_rate_spike")
    if regret_rate > float(cfg.regret_rate):
        reasons.append("regret_rate_spike")
    if safety_incident_rate > float(cfg.safety_incident_rate):
        reasons.append("safety_incident_spike")
    if latency_ratio > float(cfg.latency_increase_ratio):
        reasons.append("latency_blowup")
    if cost_ratio > float(cfg.cost_increase_ratio):
        reasons.append("cost_blowup")
    if eval_failures >= int(cfg.eval_regression_failures):
        reasons.append("eval_regression")

    return RollbackEvaluation(
        should_rollback=bool(reasons),
        reasons=reasons,
        metrics={
            "error_rate": error_rate,
            "regret_rate": regret_rate,
            "safety_incident_rate": safety_incident_rate,
            "latency_increase_ratio": latency_ratio,
            "cost_increase_ratio": cost_ratio,
            "eval_regression_failures": eval_failures,
        },
    )

