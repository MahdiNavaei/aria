"""Phase 52 skill extraction / reuse / API synthesis config (additive + deterministic)."""

from __future__ import annotations

import hashlib
import json
from typing import Any, Literal

from pydantic import BaseModel, Field


class SkillLibraryThresholds(BaseModel):
    """Safe thresholds for admission, retrieval, composition, and payload summaries."""

    min_active_success_count: int = Field(default=2, ge=1, le=1000)
    min_active_quality_score: float = Field(default=0.68, ge=0.0, le=1.0)
    min_shadow_quality_score: float = Field(default=0.35, ge=0.0, le=1.0)
    max_failure_risk_for_active: float = Field(default=0.35, ge=0.0, le=1.0)
    max_drift_sensitivity_for_active: float = Field(default=0.5, ge=0.0, le=1.0)
    min_api_synthesis_evidence_count: int = Field(default=2, ge=1, le=100)
    max_composition_length: int = Field(default=3, ge=1, le=8)
    max_registry_items: int = Field(default=200, ge=10, le=5000)
    max_candidate_patterns: int = Field(default=64, ge=4, le=1024)
    max_retrieval_candidates: int = Field(default=8, ge=1, le=128)
    payload_summary_max_bytes: int = Field(default=4096, ge=512, le=65536)
    payload_summary_max_list_items: int = Field(default=8, ge=1, le=256)
    payload_summary_max_str_chars: int = Field(default=256, ge=32, le=8192)


class SkillLibraryConfig(BaseModel):
    """Top-level Phase 52 configuration."""

    enabled: bool = False
    mode: str = "disabled"  # disabled | advisory | active
    rollout_mode: Literal[
        "disabled",
        "retrieve_only",
        "retrieve_and_rank",
        "retrieve_and_compose_suggestions",
        "planner_assisted_skill_reuse",
    ] = "disabled"
    diagnostics_mode: Literal["compact", "verbose"] = "compact"
    strict_mode: bool = False
    include_negative_skill_signals: bool = True
    allow_api_synthesis: bool = True
    allow_shadow_reuse_advisory: bool = False
    registry_memory_context_key: str = "skill_library_registry_phase52"
    thresholds: SkillLibraryThresholds = Field(default_factory=SkillLibraryThresholds)

    def config_fingerprint(self) -> str:
        payload = self.model_dump(mode="json")
        raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def _normalize_rollout_mode(raw: dict[str, Any]) -> str:
    explicit = str(raw.get("rollout_mode") or "").strip().lower()
    if explicit in {
        "disabled",
        "retrieve_only",
        "retrieve_and_rank",
        "retrieve_and_compose_suggestions",
        "planner_assisted_skill_reuse",
    }:
        return explicit
    legacy_mode = str(raw.get("mode") or "").strip().lower()
    if not bool(raw.get("enabled")) or legacy_mode == "disabled":
        return "disabled"
    if legacy_mode == "advisory":
        return "retrieve_only"
    if legacy_mode == "active":
        return "retrieve_and_rank"
    return "disabled"


def _sanitize_thresholds_dict(raw_thresholds: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(raw_thresholds, dict):
        return {}
    out = dict(raw_thresholds)

    float_pairs = (
        ("min_active_quality_score", 0.0, 1.0, 0.68),
        ("min_shadow_quality_score", 0.0, 1.0, 0.35),
        ("max_failure_risk_for_active", 0.0, 1.0, 0.35),
        ("max_drift_sensitivity_for_active", 0.0, 1.0, 0.5),
    )
    int_pairs = (
        ("min_active_success_count", 1, 1000, 2),
        ("min_api_synthesis_evidence_count", 1, 100, 2),
        ("max_composition_length", 1, 8, 3),
        ("max_registry_items", 10, 5000, 200),
        ("max_candidate_patterns", 4, 1024, 64),
        ("max_retrieval_candidates", 1, 128, 8),
        ("payload_summary_max_bytes", 512, 65536, 4096),
        ("payload_summary_max_list_items", 1, 256, 8),
        ("payload_summary_max_str_chars", 32, 8192, 256),
    )

    for key, lo, hi, fallback in float_pairs:
        if key not in out:
            continue
        try:
            v = float(out[key])
        except (TypeError, ValueError):
            out[key] = fallback
            continue
        if v != v or v in (float("inf"), float("-inf")):
            out[key] = fallback
            continue
        out[key] = min(hi, max(lo, v))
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


def load_skill_library_phase52_config(
    state_or_context: dict[str, Any] | None,
    *,
    default_enabled: bool = False,
) -> SkillLibraryConfig:
    """Load Phase52 config from state/user_preferences or direct dict."""

    payload = dict(state_or_context or {})
    raw: dict[str, Any] = {}
    if any(
        k in payload
        for k in ("enabled", "mode", "rollout_mode", "diagnostics_mode", "thresholds")
    ):
        raw = payload
    else:
        user_prefs = payload.get("user_preferences")
        if isinstance(user_prefs, dict):
            candidate = user_prefs.get("skill_library_phase52") or user_prefs.get("skill_library")
            if isinstance(candidate, dict):
                raw = dict(candidate)
        if not raw:
            memory_context = payload.get("memory_context")
            if isinstance(memory_context, dict):
                candidate = memory_context.get("skill_library_phase52_config")
                if isinstance(candidate, dict):
                    raw = dict(candidate)

    if "enabled" not in raw:
        raw["enabled"] = bool(default_enabled)
    mode = str(raw.get("mode") or ("active" if raw.get("enabled") else "disabled")).strip().lower()
    if mode not in {"disabled", "advisory", "active"}:
        mode = "disabled"
    raw["mode"] = mode
    raw["rollout_mode"] = _normalize_rollout_mode(raw)
    raw["enabled"] = bool(raw.get("enabled")) and raw["rollout_mode"] != "disabled"

    diagnostics_mode = str(raw.get("diagnostics_mode") or "compact").strip().lower()
    raw["diagnostics_mode"] = diagnostics_mode if diagnostics_mode in {"compact", "verbose"} else "compact"

    thresholds = _sanitize_thresholds_dict(raw.get("thresholds"))
    if thresholds:
        raw["thresholds"] = thresholds

    # strict hardening: if rollout is active but diagnostics disabled/invalid, fall back safely
    if bool(raw.get("strict_mode")) and raw.get("rollout_mode") == "planner_assisted_skill_reuse":
        # planner-assisted reuse stays enabled but shadow reuse must be disabled in strict mode.
        raw["allow_shadow_reuse_advisory"] = False

    try:
        return SkillLibraryConfig.model_validate(raw)
    except Exception:
        return SkillLibraryConfig(enabled=False, mode="disabled", rollout_mode="disabled")

