"""Hierarchical / long-horizon planning config (Phase 49, additive + deterministic)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class HierarchicalScoreWeights(BaseModel):
    """Weights for score propagation across hierarchy levels."""

    high_level_score: float = 0.35
    mid_level_score: float = 0.35
    low_level_score: float = 0.3
    prediction_confidence: float = 0.25
    uncertainty_penalty: float = 0.35
    divergence_penalty: float = 0.4


class HierarchicalRecoveryThresholds(BaseModel):
    """Deterministic divergence thresholds for recovery strategy selection."""

    retry_with_alternative_divergence: float = 0.45
    replan_divergence: float = 0.7
    wait_human_divergence: float = 0.85
    abort_divergence: float = 0.97
    invalid_prediction_replan: bool = True


class HierarchicalPlanningConfig(BaseModel):
    """Top-level config for hierarchical/long-horizon model-based planning."""

    enabled: bool = False
    mode: str = "disabled"  # disabled | advisory | active
    long_horizon_steps: int = Field(default=6, ge=1, le=24)
    mid_level_step_span: int = Field(default=2, ge=1, le=8)
    high_level_mid_groups: int = Field(default=2, ge=1, le=6)
    max_hierarchical_candidates: int = Field(default=8, ge=1, le=32)
    top_n_hierarchical_paths: int = Field(default=5, ge=1, le=20)
    enable_planner_hierarchical_selection: bool = True
    enable_executor_divergence_recovery: bool = True
    recovery_enforcement_mode: str = "advisory"  # advisory | active
    attach_world_model_api_contract: bool = True
    weights: HierarchicalScoreWeights = Field(default_factory=HierarchicalScoreWeights)
    recovery_thresholds: HierarchicalRecoveryThresholds = Field(default_factory=HierarchicalRecoveryThresholds)


def load_hierarchical_planning_config(
    state_or_context: dict[str, Any] | None,
    *,
    default_enabled: bool = False,
) -> HierarchicalPlanningConfig:
    """Load hierarchical planning config from state/user_preferences/memory_context."""
    raw: dict[str, Any] = {}
    payload = dict(state_or_context or {})
    if any(
        k in payload
        for k in (
            "enabled",
            "mode",
            "long_horizon_steps",
            "mid_level_step_span",
            "high_level_mid_groups",
            "weights",
            "recovery_thresholds",
        )
    ):
        raw = payload
    else:
        user_prefs = payload.get("user_preferences")
        if isinstance(user_prefs, dict):
            candidate = (
                user_prefs.get("hierarchical_long_horizon_planning")
                or user_prefs.get("hierarchical_planning")
                or user_prefs.get("phase49_hierarchical_planning")
            )
            if isinstance(candidate, dict):
                raw = dict(candidate)
        memory_context = payload.get("memory_context")
        if not raw and isinstance(memory_context, dict):
            candidate = memory_context.get("hierarchical_planning_config")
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

    enforcement = str(raw.get("recovery_enforcement_mode") or "advisory").strip().lower()
    if enforcement not in {"advisory", "active"}:
        raw["recovery_enforcement_mode"] = "advisory"
    else:
        raw["recovery_enforcement_mode"] = enforcement

    return HierarchicalPlanningConfig.model_validate(raw)

