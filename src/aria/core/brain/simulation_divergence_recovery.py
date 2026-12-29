"""Deterministic simulation divergence evaluation and recovery strategies (Phase 49)."""

from __future__ import annotations

from typing import Any

from aria.core.brain.hierarchical_planning_config import HierarchicalPlanningConfig


def evaluate_simulation_divergence(
    *,
    predicted_trajectory_scores: list[Any] | None,  # noqa: ANN401
    semantic_success: bool | None,
    unified_failure_type: str | None,
    state_diff_report: dict[str, Any] | Any | None,  # noqa: ANN401
    world_model_delta_summary: dict[str, Any] | Any | None,  # noqa: ANN401
    hierarchical_planning_summary: dict[str, Any] | None,
) -> dict[str, Any]:
    """Compare predicted top-path outcome with observed result and derive divergence score."""
    predicted_rows = _normalize_predicted_scores(predicted_trajectory_scores)
    top = predicted_rows[0] if predicted_rows else None
    state_diff = _as_dict(state_diff_report)
    world_summary = _as_dict(world_model_delta_summary)
    hier = dict(hierarchical_planning_summary or {})

    prediction_valid = top is not None
    prediction_confidence = 0.0
    if top is not None:
        prediction_confidence = _clamp01(
            0.5 * float((top.get("environment_effect_score") or 0.0))
            + 0.3 * (1.0 - float((top.get("unified_failure_risk") or 0.0)))
            + 0.2 * float(world_summary.get("mean_prediction_similarity") or 0.0)
        )
    elif world_summary:
        prediction_confidence = _clamp01(float(world_summary.get("mean_prediction_similarity") or 0.0))

    actual_sem = 1.0 if bool(semantic_success) else 0.0
    actual_fail = 0.0 if str(unified_failure_type or "none").strip().lower() in {"", "none"} else 1.0
    actual_effect = 1.0 if bool(state_diff.get("effect_occurred")) else 0.0
    actual_significance = _clamp01(float(state_diff.get("significance_score") or 0.0))

    if top is None:
        divergence_score = 0.65 if world_summary else 0.0
        deltas = {"semantic": None, "failure": None, "effect": None, "drift": None}
        reasons = ["missing_predicted_trajectory_scores"] if world_summary else ["no_prediction_and_no_world_model_summary"]
    else:
        exp_sem = _clamp01(float(top.get("semantic_success_likelihood") or 0.0))
        exp_fail = _clamp01(float(top.get("unified_failure_risk") or 0.0))
        exp_effect = _clamp01(float(top.get("environment_effect_score") or 0.0))
        exp_drift = _clamp01(float(top.get("structural_drift_risk") or 0.0))
        delta_sem = abs(exp_sem - actual_sem)
        delta_fail = abs(exp_fail - actual_fail)
        delta_effect = abs(exp_effect - actual_effect)
        delta_drift = abs(exp_drift - actual_significance)
        # Penalize confident-but-wrong predictions more strongly.
        confidence_multiplier = 0.7 + (0.6 * prediction_confidence)
        divergence_score = _clamp01(
            confidence_multiplier
            * (
                0.35 * delta_sem
                + 0.35 * delta_fail
                + 0.2 * delta_effect
                + 0.1 * delta_drift
            )
        )
        deltas = {
            "semantic": round(delta_sem, 6),
            "failure": round(delta_fail, 6),
            "effect": round(delta_effect, 6),
            "drift": round(delta_drift, 6),
        }
        reasons = []
        if delta_sem >= 0.5:
            reasons.append("semantic_mismatch")
        if delta_fail >= 0.5:
            reasons.append("failure_risk_mismatch")
        if delta_effect >= 0.5:
            reasons.append("effect_mismatch")
        if delta_drift >= 0.5:
            reasons.append("drift_mismatch")
        if not reasons:
            reasons.append("within_tolerance")

    severity = _severity_from_divergence(divergence_score)
    return {
        "prediction_valid": bool(prediction_valid),
        "prediction_confidence": round(prediction_confidence, 6),
        "divergence_score": round(divergence_score, 6),
        "divergence_severity": severity,
        "divergence_reasons": reasons,
        "predicted_top_path_id": (top.get("path_id") if isinstance(top, dict) else None),
        "predicted_top_hierarchical_rank": (top.get("hierarchical_rank") if isinstance(top, dict) else None),
        "actual_observation": {
            "semantic_success": bool(semantic_success),
            "unified_failure_type": str(unified_failure_type or "none"),
            "observable_effect_occurred": bool(state_diff.get("effect_occurred")),
            "observable_state_diff_significance": actual_significance,
        },
        "delta_components": deltas,
        "world_model_similarity": round(_clamp01(float(world_summary.get("mean_prediction_similarity") or 0.0)), 6),
        "hierarchical_context_present": bool(hier),
        "hierarchical_mode": str(hier.get("mode") or ""),
        "hierarchical_best_path": ((hier.get("score_propagation") or {}).get("best_hierarchical_path") if isinstance(hier.get("score_propagation"), dict) else None),
    }


def decide_recovery_strategy(
    *,
    divergence_report: dict[str, Any],
    config: HierarchicalPlanningConfig,
    automation_mode: bool,
    has_alternative_path: bool,
) -> dict[str, Any]:
    """Deterministic recovery strategy from divergence report + config."""
    enabled = bool(config.enable_executor_divergence_recovery)
    thresholds = config.recovery_thresholds
    divergence = _clamp01(float((divergence_report or {}).get("divergence_score") or 0.0))
    prediction_valid = bool((divergence_report or {}).get("prediction_valid"))
    confidence = _clamp01(float((divergence_report or {}).get("prediction_confidence") or 0.0))
    action = "none"
    reasons: list[str] = []
    triggered: list[str] = []

    if not enabled:
        reasons.append("recovery_disabled")
    else:
        if not prediction_valid and bool(thresholds.invalid_prediction_replan):
            action = "replan"
            triggered.append("invalid_prediction_replan")
        elif divergence >= float(thresholds.abort_divergence) and confidence >= 0.5:
            action = "abort_task"
            triggered.append("abort_divergence")
        elif divergence >= float(thresholds.wait_human_divergence):
            action = "wait_for_human_approval" if not automation_mode else "replan"
            triggered.append("wait_human_divergence")
        elif divergence >= float(thresholds.replan_divergence):
            action = "replan"
            triggered.append("replan_divergence")
        elif divergence >= float(thresholds.retry_with_alternative_divergence):
            action = "retry_with_alternative" if has_alternative_path else "replan"
            triggered.append("retry_with_alternative_divergence")
        else:
            action = "none"
            reasons.append("divergence_within_tolerance")

    if action != "none" and not reasons:
        reasons.append(f"selected:{action}")

    return {
        "enabled": enabled,
        "enforcement_mode": str(config.recovery_enforcement_mode),
        "selected_recovery_action": action,
        "triggered_thresholds": triggered,
        "prediction_valid": prediction_valid,
        "prediction_confidence": round(confidence, 6),
        "divergence_score": round(divergence, 6),
        "advisory_only": str(config.recovery_enforcement_mode) != "active",
        "reasons": reasons,
    }


def update_incremental_world_model_loop(
    existing_summary: dict[str, Any] | None,
    *,
    world_model_delta_summary: dict[str, Any] | Any | None,  # noqa: ANN401
    divergence_report: dict[str, Any],
) -> dict[str, Any]:
    """Track gradual per-action world-model update loop deterministically."""
    existing = dict(existing_summary or {})
    count = int(existing.get("update_count") or 0) + 1
    total_div = float(existing.get("total_divergence") or 0.0) + float((divergence_report or {}).get("divergence_score") or 0.0)
    max_div = max(float(existing.get("max_divergence") or 0.0), float((divergence_report or {}).get("divergence_score") or 0.0))
    streak = int(existing.get("divergence_streak") or 0)
    if float((divergence_report or {}).get("divergence_score") or 0.0) >= 0.45:
        streak += 1
    else:
        streak = 0
    world_summary = _as_dict(world_model_delta_summary)
    transition_count = int(world_summary.get("transition_count") or 0)
    return {
        "update_count": count,
        "last_transition_count": transition_count,
        "mean_prediction_similarity": float(world_summary.get("mean_prediction_similarity") or 0.0),
        "recent_prediction_similarity": float(world_summary.get("recent_prediction_similarity") or 0.0),
        "last_divergence_score": float((divergence_report or {}).get("divergence_score") or 0.0),
        "divergence_streak": streak,
        "max_divergence": round(max_div, 6),
        "mean_divergence": round(total_div / max(1, count), 6),
        "total_divergence": round(total_div, 6),
    }


def _normalize_predicted_scores(rows: list[Any] | None) -> list[dict[str, Any]]:  # noqa: ANN401
    out: list[dict[str, Any]] = []
    for row in list(rows or []):
        payload = _as_dict(row)
        if not payload:
            continue
        if "path_id" not in payload and "candidate_id" in payload:
            payload["path_id"] = payload.get("candidate_id")
        out.append(payload)
    return out


def _as_dict(value: Any) -> dict[str, Any]:  # noqa: ANN401
    if value is None:
        return {}
    if hasattr(value, "model_dump"):
        try:
            payload = value.model_dump(mode="json")
            return payload if isinstance(payload, dict) else {}
        except Exception:
            return {}
    return dict(value) if isinstance(value, dict) else {}


def _severity_from_divergence(score: float) -> str:
    s = _clamp01(score)
    if s >= 0.9:
        return "critical"
    if s >= 0.7:
        return "high"
    if s >= 0.45:
        return "medium"
    if s > 0.0:
        return "low"
    return "none"


def _clamp01(value: float) -> float:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return 0.0
    if v < 0.0:
        return 0.0
    if v > 1.0:
        return 1.0
    return v

