"""Planner heuristic / policy learning config (Phase 51/51.2, additive + deterministic)."""

from __future__ import annotations

import hashlib
import json
from typing import Any, Literal

from pydantic import BaseModel, Field


class PolicyLearningSources(BaseModel):
    """Toggle feedback sources used by the policy learning engine."""

    simulation_feedback: bool = True
    teacher_feedback: bool = True
    qlora_feedback: bool = True
    runtime_outcomes: bool = True


class PolicyLearningThresholds(BaseModel):
    """Thresholds controlling safe policy updates and fallback behavior."""

    min_feedback_confidence_for_update: float = Field(default=0.2, ge=0.0, le=1.0)
    divergence_guard_threshold: float = Field(default=0.85, ge=0.0, le=1.0)
    freeze_update_if_low_confidence_and_high_divergence: bool = True
    safe_bias_divergence_threshold: float = Field(default=0.65, ge=0.0, le=1.0)
    signal_conflict_threshold: float = Field(default=0.55, ge=0.0, le=1.0)
    high_confidence_signal_threshold: float = Field(default=0.7, ge=0.0, le=1.0)
    max_weight_delta_per_update: float = Field(default=0.25, ge=0.0, le=3.0)
    max_cumulative_delta_budget_per_cycle: float = Field(default=0.9, ge=0.0, le=10.0)
    payload_summary_max_bytes: int = Field(default=4096, ge=512, le=65536)
    payload_summary_max_list_items: int = Field(default=8, ge=1, le=200)
    payload_summary_max_str_chars: int = Field(default=256, ge=32, le=8192)


class PolicyLearningConfig(BaseModel):
    """Top-level deterministic config for planner policy learning."""

    enabled: bool = False
    mode: str = "disabled"  # disabled | advisory | active
    rollout_mode: Literal[
        "disabled",
        "advisory_only",
        "planner_weight_override_only",
        "planner_and_executor_feedback_loop",
    ] = "disabled"
    diagnostics_mode: Literal["compact", "verbose"] = "compact"
    strict_mode: bool = False
    learning_rate: float = Field(default=0.15, ge=0.0, le=1.0)
    td_discount: float = Field(default=0.9, ge=0.0, le=1.0)
    reward_momentum: float = Field(default=0.35, ge=0.0, le=1.0)
    adaptive_weight_min: float = Field(default=0.05, ge=0.0)
    adaptive_weight_max: float = Field(default=3.0, gt=0.0)
    max_recent_execution_records: int = Field(default=12, ge=1, le=200)
    max_teacher_feedback_items: int = Field(default=12, ge=1, le=200)
    max_qlora_runs: int = Field(default=12, ge=1, le=200)
    sources: PolicyLearningSources = Field(default_factory=PolicyLearningSources)
    thresholds: PolicyLearningThresholds = Field(default_factory=PolicyLearningThresholds)
    teacher_feedback_path: str = "data/teacher/feedback.jsonl"
    qlora_runs_path: str = "data/qlora/runs.json"

    def config_fingerprint(self) -> str:
        payload = self.model_dump(mode="json")
        raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def _normalize_rollout_mode(raw: dict[str, Any]) -> str:
    explicit = str(raw.get("rollout_mode") or "").strip().lower()
    if explicit:
        mapping = {
            "disabled": "disabled",
            "advisory_only": "advisory_only",
            "planner_weight_override_only": "planner_weight_override_only",
            "planner_and_executor_feedback_loop": "planner_and_executor_feedback_loop",
        }
        return mapping.get(explicit, "disabled")
    legacy_mode = str(raw.get("mode") or "").strip().lower()
    if legacy_mode == "disabled" or not bool(raw.get("enabled")):
        return "disabled"
    if legacy_mode == "advisory":
        # Backward-compatible: Phase51 advisory previously included planner + executor feedback loop.
        return "planner_and_executor_feedback_loop"
    if legacy_mode == "active":
        return "planner_and_executor_feedback_loop"
    return "disabled"


def _sanitize_thresholds_dict(thresholds: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(thresholds, dict):
        return {}
    out = dict(thresholds)
    pairs = (
        ("min_feedback_confidence_for_update", 0.0, 1.0, 0.2),
        ("divergence_guard_threshold", 0.0, 1.0, 0.85),
        ("safe_bias_divergence_threshold", 0.0, 1.0, 0.65),
        ("signal_conflict_threshold", 0.0, 1.0, 0.55),
        ("high_confidence_signal_threshold", 0.0, 1.0, 0.7),
        ("max_weight_delta_per_update", 0.0, 3.0, 0.25),
        ("max_cumulative_delta_budget_per_cycle", 0.0, 10.0, 0.9),
    )
    for key, lo, hi, fallback in pairs:
        if key not in out:
            continue
        try:
            v = float(out[key])
        except (TypeError, ValueError):
            out[key] = fallback
            continue
        if v != v or v in (float("inf"), float("-inf")):  # NaN/Inf
            out[key] = fallback
            continue
        out[key] = min(hi, max(lo, v))
    int_pairs = (
        ("payload_summary_max_bytes", 512, 65536, 4096),
        ("payload_summary_max_list_items", 1, 200, 8),
        ("payload_summary_max_str_chars", 32, 8192, 256),
    )
    for key, lo, hi, fallback in int_pairs:
        if key not in out:
            continue
        try:
            v = int(out[key])
        except (TypeError, ValueError):
            out[key] = fallback
            continue
        out[key] = min(hi, max(lo, v))
    return out


def load_policy_learning_config(
    state_or_context: dict[str, Any] | None,
    *,
    default_enabled: bool = False,
) -> PolicyLearningConfig:
    """Load config from state/user_preferences or direct config dict deterministically."""

    raw: dict[str, Any] = {}
    payload = dict(state_or_context or {})
    if any(k in payload for k in ("enabled", "mode", "learning_rate", "sources", "thresholds")):
        raw = payload
    else:
        user_prefs = payload.get("user_preferences")
        if isinstance(user_prefs, dict):
            candidate = user_prefs.get("planner_policy_learning") or user_prefs.get("policy_learning")
            if isinstance(candidate, dict):
                raw = dict(candidate)
        memory_context = payload.get("memory_context")
        if not raw and isinstance(memory_context, dict):
            candidate = memory_context.get("planner_policy_learning_config")
            if isinstance(candidate, dict):
                raw = dict(candidate)

    if "enabled" not in raw:
        raw["enabled"] = bool(default_enabled)
    mode = str(raw.get("mode") or ("active" if raw.get("enabled") else "disabled")).strip().lower()
    if mode not in {"disabled", "advisory", "active"}:
        mode = "disabled"
    raw["mode"] = mode

    raw["rollout_mode"] = _normalize_rollout_mode(raw)
    if raw["rollout_mode"] == "disabled":
        raw["enabled"] = False
    else:
        raw["enabled"] = bool(raw.get("enabled", True))

    diagnostics_mode = str(raw.get("diagnostics_mode") or "compact").strip().lower()
    raw["diagnostics_mode"] = diagnostics_mode if diagnostics_mode in {"compact", "verbose"} else "compact"

    thresholds = _sanitize_thresholds_dict(raw.get("thresholds"))
    if thresholds:
        raw["thresholds"] = thresholds

    # Invalid combination hardening: strict mode without any enabled signal source falls back to advisory-safe no updates.
    sources = raw.get("sources")
    if isinstance(sources, dict):
        enabled_sources = [k for k, v in sources.items() if bool(v)]
    else:
        enabled_sources = ["simulation_feedback", "teacher_feedback", "qlora_feedback", "runtime_outcomes"]
    if bool(raw.get("strict_mode")) and not enabled_sources:
        raw["rollout_mode"] = "advisory_only"
        raw["enabled"] = True

    try:
        cfg = PolicyLearningConfig.model_validate(raw)
    except Exception:
        # Safe fallback path must be deterministic and disabled-by-default.
        cfg = PolicyLearningConfig(enabled=False, mode="disabled", rollout_mode="disabled")
    return cfg
