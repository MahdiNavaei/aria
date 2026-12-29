"""Phase 53 learning-driven planner integration config (additive + deterministic)."""

from __future__ import annotations

import hashlib
import json
from typing import Any, Literal

from pydantic import BaseModel, Field


class LearningDrivenPlannerThresholds(BaseModel):
    """Safe thresholds for signal fusion, policy gating, and payload summaries."""

    min_signal_quality_for_policy_apply: float = Field(default=0.6, ge=0.0, le=1.0)
    min_signal_quality_for_selective_apply: float = Field(default=0.7, ge=0.0, le=1.0)
    max_policy_update_magnitude_for_apply: float = Field(default=0.35, ge=0.0, le=10.0)
    min_world_model_confidence_for_influence: float = Field(default=0.45, ge=0.0, le=1.0)
    max_world_model_uncertainty_for_influence: float = Field(default=0.65, ge=0.0, le=1.0)
    min_skill_reuse_confidence_for_influence: float = Field(default=0.55, ge=0.0, le=1.0)
    max_shadow_candidates: int = Field(default=5, ge=1, le=32)
    payload_summary_max_bytes: int = Field(default=4096, ge=512, le=65536)
    payload_summary_max_list_items: int = Field(default=8, ge=1, le=256)
    payload_summary_max_str_chars: int = Field(default=256, ge=32, le=8192)


class LearningDrivenPlannerConfig(BaseModel):
    """Top-level Phase53 configuration."""

    enabled: bool = False
    mode: Literal["disabled", "advisory_only", "rank_only", "selective_apply"] = "disabled"
    diagnostics_mode: Literal["compact", "verbose"] = "compact"
    strict_mode: bool = False
    shadow_mode_ab: bool = True
    allow_policy_application: bool = True
    allow_skill_influence: bool = True
    allow_world_model_influence: bool = True
    thresholds: LearningDrivenPlannerThresholds = Field(default_factory=LearningDrivenPlannerThresholds)

    def config_fingerprint(self) -> str:
        payload = self.model_dump(mode="json")
        raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def _sanitize_float(raw: dict[str, Any], key: str, lo: float, hi: float, fallback: float) -> None:
    if key not in raw:
        return
    try:
        value = float(raw[key])
    except (TypeError, ValueError):
        raw[key] = fallback
        return
    if value != value or value in (float("inf"), float("-inf")):
        raw[key] = fallback
        return
    raw[key] = min(hi, max(lo, value))


def _sanitize_int(raw: dict[str, Any], key: str, lo: int, hi: int, fallback: int) -> None:
    if key not in raw:
        return
    try:
        value = int(raw[key])
    except (TypeError, ValueError):
        raw[key] = fallback
        return
    raw[key] = min(hi, max(lo, value))


def _sanitize_thresholds(raw_thresholds: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(raw_thresholds, dict):
        return {}
    out = dict(raw_thresholds)
    _sanitize_float(out, "min_signal_quality_for_policy_apply", 0.0, 1.0, 0.6)
    _sanitize_float(out, "min_signal_quality_for_selective_apply", 0.0, 1.0, 0.7)
    _sanitize_float(out, "max_policy_update_magnitude_for_apply", 0.0, 10.0, 0.35)
    _sanitize_float(out, "min_world_model_confidence_for_influence", 0.0, 1.0, 0.45)
    _sanitize_float(out, "max_world_model_uncertainty_for_influence", 0.0, 1.0, 0.65)
    _sanitize_float(out, "min_skill_reuse_confidence_for_influence", 0.0, 1.0, 0.55)
    _sanitize_int(out, "max_shadow_candidates", 1, 32, 5)
    _sanitize_int(out, "payload_summary_max_bytes", 512, 65536, 4096)
    _sanitize_int(out, "payload_summary_max_list_items", 1, 256, 8)
    _sanitize_int(out, "payload_summary_max_str_chars", 32, 8192, 256)
    return out


def load_learning_driven_planner_phase53_config(
    state_or_context: dict[str, Any] | None,
    *,
    default_enabled: bool = False,
) -> LearningDrivenPlannerConfig:
    """Load Phase53 config from state/user_preferences or direct config dict."""
    payload = dict(state_or_context or {})
    raw: dict[str, Any] = {}

    if any(k in payload for k in ("enabled", "mode", "diagnostics_mode", "thresholds")):
        raw = payload
    else:
        user_prefs = payload.get("user_preferences")
        if isinstance(user_prefs, dict):
            candidate = user_prefs.get("learning_driven_planner_phase53") or user_prefs.get("phase53_learning_driven_planner")
            if isinstance(candidate, dict):
                raw = dict(candidate)
        if not raw and isinstance(payload.get("memory_context"), dict):
            candidate = payload["memory_context"].get("learning_driven_planner_phase53_config")
            if isinstance(candidate, dict):
                raw = dict(candidate)

    if "enabled" not in raw:
        raw["enabled"] = bool(default_enabled)
    mode = str(raw.get("mode") or ("advisory_only" if raw.get("enabled") else "disabled")).strip().lower()
    if mode not in {"disabled", "advisory_only", "rank_only", "selective_apply"}:
        # backward compatibility: map generic advisory/active modes if present
        if mode == "advisory":
            mode = "advisory_only"
        elif mode == "active":
            mode = "rank_only"
        else:
            mode = "disabled"
    raw["mode"] = mode
    raw["enabled"] = bool(raw.get("enabled")) and mode != "disabled"

    diagnostics_mode = str(raw.get("diagnostics_mode") or "compact").strip().lower()
    raw["diagnostics_mode"] = diagnostics_mode if diagnostics_mode in {"compact", "verbose"} else "compact"

    thresholds = _sanitize_thresholds(raw.get("thresholds"))
    if thresholds:
        raw["thresholds"] = thresholds

    if bool(raw.get("strict_mode")) and raw.get("mode") == "selective_apply":
        # strict mode keeps selective_apply but forces shadow mode evidence on
        raw["shadow_mode_ab"] = True

    try:
        return LearningDrivenPlannerConfig.model_validate(raw)
    except Exception:
        return LearningDrivenPlannerConfig(enabled=False, mode="disabled")

