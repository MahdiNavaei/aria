"""Adaptive model-based planning config (Phase 48, additive + deterministic)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class AdaptivePlanningWeights(BaseModel):
    """Signal weights for deterministic adaptive decision policy."""

    semantic_success: float = 1.0
    unified_failure_risk: float = 1.0
    predicted_effect_value: float = 0.4
    structural_drift_stability: float = 0.4
    observable_effect_confidence: float = 0.3
    observable_state_diff_significance: float = 0.2
    memory_similarity: float = 0.3


class AdaptivePlanningThresholds(BaseModel):
    """Deterministic thresholds controlling action selection and guardrails."""

    replan_risk: float = 0.8
    wait_human_risk: float = 0.9
    abort_risk: float = 0.98
    alternate_path_min_score_delta: float = 0.1
    exploration_retry_risk_min: float = 0.65


class AdaptivePlanningConfig(BaseModel):
    """Top-level config for model-based adaptive planning layer."""

    enabled: bool = False
    mode: str = "disabled"  # disabled | advisory | active
    simulation_horizon: int = Field(default=3, ge=1, le=8)
    top_n_candidates: int = Field(default=5, ge=1, le=20)
    max_plan_alternatives: int = Field(default=5, ge=1, le=20)
    allow_executor_branching: bool = True
    allow_executor_replan: bool = True
    allow_executor_wait_human: bool = True
    allow_executor_abort: bool = True
    weights: AdaptivePlanningWeights = Field(default_factory=AdaptivePlanningWeights)
    thresholds: AdaptivePlanningThresholds = Field(default_factory=AdaptivePlanningThresholds)


def load_adaptive_planning_config(
    state_or_context: dict[str, Any] | None,
    *,
    default_enabled: bool = False,
) -> AdaptivePlanningConfig:
    """Load config from state/user_preferences or direct config dict deterministically."""
    raw: dict[str, Any] = {}
    payload = dict(state_or_context or {})
    if any(k in payload for k in ("enabled", "mode", "weights", "thresholds", "simulation_horizon")):
        raw = payload
    else:
        user_prefs = payload.get("user_preferences")
        if isinstance(user_prefs, dict):
            candidate = user_prefs.get("adaptive_model_based_planning") or user_prefs.get("adaptive_planning")
            if isinstance(candidate, dict):
                raw = dict(candidate)
        memory_context = payload.get("memory_context")
        if not raw and isinstance(memory_context, dict):
            candidate = memory_context.get("adaptive_model_based_planning_config")
            if isinstance(candidate, dict):
                raw = dict(candidate)

    if "enabled" not in raw:
        raw["enabled"] = bool(default_enabled)
    mode = str(raw.get("mode") or ("active" if raw.get("enabled") else "disabled")).strip().lower()
    if mode not in {"disabled", "advisory", "active"}:
        mode = "disabled"
    raw["mode"] = mode
    if mode == "disabled":
        raw["enabled"] = False
    return AdaptivePlanningConfig.model_validate(raw)
