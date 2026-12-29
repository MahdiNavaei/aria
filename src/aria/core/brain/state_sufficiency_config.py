"""Phase 54 State Sufficiency Engine config loader and sanitization."""

from __future__ import annotations

import hashlib
import json
from typing import Any, Literal

from pydantic import BaseModel, Field

from aria.core.brain.state_sufficiency_profiles import (
    StateSufficiencyProfile,
    default_profile_required_signals,
    default_profile_thresholds,
    default_profile_weights,
)


class StateSufficiencyProfilePolicy(BaseModel):
    """Per-profile thresholds and weighting policy."""

    required_signals: list[str] = Field(default_factory=list)
    optional_signals: list[str] = Field(default_factory=list)
    signal_weights: dict[str, float] = Field(default_factory=dict)
    sufficient_score: float = Field(default=0.7, ge=0.0, le=1.0)
    confidence_min: float = Field(default=0.4, ge=0.0, le=1.0)
    timeout_ms: int = Field(default=3000, ge=0, le=120000)
    retry_budget: int = Field(default=1, ge=0, le=20)


class StateSufficiencyConfig(BaseModel):
    """Top-level deterministic config for state sufficiency evaluation."""

    enabled: bool = False
    rollout_mode: Literal["disabled", "advisory", "active_guarded"] = "disabled"
    strict_mode: bool = False
    diagnostics_mode: Literal["compact", "verbose"] = "compact"
    max_assessment_age_ms: int = Field(default=5000, ge=100, le=300000)
    reassess_budget: int = Field(default=1, ge=0, le=10)
    payload_diagnostics_max_bytes: int = Field(default=2048, ge=256, le=65536)
    payload_max_list_items: int = Field(default=8, ge=1, le=256)
    payload_max_str_chars: int = Field(default=256, ge=32, le=8192)
    profile_policies: dict[str, StateSufficiencyProfilePolicy] = Field(default_factory=dict)
    schema_version: str = "phase54.state_sufficiency.v1"
    engine_version: str = "phase54.state_sufficiency_engine.v1"

    def config_fingerprint(self) -> str:
        raw = json.dumps(self.model_dump(mode="json"), sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]

    def policy_for(self, profile: StateSufficiencyProfile | str) -> StateSufficiencyProfilePolicy:
        key = str(getattr(profile, "value", profile))
        stored = self.profile_policies.get(key)
        if isinstance(stored, StateSufficiencyProfilePolicy):
            return stored
        if isinstance(stored, dict):
            try:
                return StateSufficiencyProfilePolicy.model_validate(stored)
            except Exception:  # noqa: BLE001
                pass
        defaults = default_profile_thresholds(key)
        return StateSufficiencyProfilePolicy(
            required_signals=default_profile_required_signals(key),
            signal_weights=default_profile_weights(key),
            sufficient_score=float(defaults.get("sufficient_score", 0.7)),
            confidence_min=float(defaults.get("confidence_min", 0.4)),
        )


def _clamp_float(value: Any, lo: float, hi: float, fallback: float) -> float:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return fallback
    if v != v or v in (float("inf"), float("-inf")):
        return fallback
    return min(hi, max(lo, v))


def _clamp_int(value: Any, lo: int, hi: int, fallback: int) -> int:
    try:
        v = int(value)
    except (TypeError, ValueError):
        return fallback
    return min(hi, max(lo, v))


def _sanitize_profile_policy_dict(profile_key: str, raw: dict[str, Any] | None) -> dict[str, Any]:
    data = dict(raw or {})
    defaults = default_profile_thresholds(profile_key)
    req = data.get("required_signals")
    if not isinstance(req, list):
        req = default_profile_required_signals(profile_key)
    else:
        req = [str(x) for x in req if str(x).strip()]
    opt = data.get("optional_signals")
    if not isinstance(opt, list):
        opt = []
    else:
        opt = [str(x) for x in opt if str(x).strip()]
    weights_raw = data.get("signal_weights")
    weights = default_profile_weights(profile_key)
    if isinstance(weights_raw, dict):
        for k, v in weights_raw.items():
            key = str(k)
            try:
                fv = float(v)
            except (TypeError, ValueError):
                continue
            if fv != fv or fv in (float("inf"), float("-inf")):
                continue
            weights[key] = max(-5.0, min(5.0, fv))
    return {
        "required_signals": req,
        "optional_signals": opt,
        "signal_weights": weights,
        "sufficient_score": _clamp_float(data.get("sufficient_score"), 0.0, 1.0, float(defaults["sufficient_score"])),
        "confidence_min": _clamp_float(data.get("confidence_min"), 0.0, 1.0, float(defaults["confidence_min"])),
        "timeout_ms": _clamp_int(data.get("timeout_ms"), 0, 120000, 3000),
        "retry_budget": _clamp_int(data.get("retry_budget"), 0, 20, 1),
    }


def _extract_raw_config(state_or_context: dict[str, Any] | None) -> dict[str, Any]:
    payload = dict(state_or_context or {})
    if any(k in payload for k in ("enabled", "rollout_mode", "profile_policies", "max_assessment_age_ms")):
        return payload
    user_prefs = payload.get("user_preferences")
    if isinstance(user_prefs, dict):
        candidate = user_prefs.get("state_sufficiency_phase54") or user_prefs.get("state_sufficiency")
        if isinstance(candidate, dict):
            return dict(candidate)
    memory_context = payload.get("memory_context")
    if isinstance(memory_context, dict):
        candidate = memory_context.get("state_sufficiency_phase54_config")
        if isinstance(candidate, dict):
            return dict(candidate)
    return {}


def load_state_sufficiency_config(
    state_or_context: dict[str, Any] | None,
    *,
    default_enabled: bool = False,
) -> StateSufficiencyConfig:
    """Load config deterministically with safe fallback and sanitization."""

    raw = _extract_raw_config(state_or_context)
    enabled = bool(raw.get("enabled", default_enabled))
    rollout_mode = str(raw.get("rollout_mode") or ("advisory" if enabled else "disabled")).strip().lower()
    if rollout_mode not in {"disabled", "advisory", "active_guarded"}:
        rollout_mode = "disabled"
    if rollout_mode == "disabled":
        enabled = False
    diagnostics_mode = str(raw.get("diagnostics_mode") or "compact").strip().lower()
    if diagnostics_mode not in {"compact", "verbose"}:
        diagnostics_mode = "compact"

    profile_policies_raw = raw.get("profile_policies")
    profile_policies: dict[str, Any] = {}
    if isinstance(profile_policies_raw, dict):
        for k, v in profile_policies_raw.items():
            profile_key = str(k)
            if not profile_key:
                continue
            profile_policies[profile_key] = _sanitize_profile_policy_dict(profile_key, v if isinstance(v, dict) else {})
    # Ensure all known profiles are present with deterministic defaults.
    for profile in StateSufficiencyProfile:
        profile_policies.setdefault(profile.value, _sanitize_profile_policy_dict(profile.value, {}))

    sanitized = {
        "enabled": enabled,
        "rollout_mode": rollout_mode,
        "strict_mode": bool(raw.get("strict_mode", False)),
        "diagnostics_mode": diagnostics_mode,
        "max_assessment_age_ms": _clamp_int(raw.get("max_assessment_age_ms"), 100, 300000, 5000),
        "reassess_budget": _clamp_int(raw.get("reassess_budget"), 0, 10, 1),
        "payload_diagnostics_max_bytes": _clamp_int(raw.get("payload_diagnostics_max_bytes"), 256, 65536, 2048),
        "payload_max_list_items": _clamp_int(raw.get("payload_max_list_items"), 1, 256, 8),
        "payload_max_str_chars": _clamp_int(raw.get("payload_max_str_chars"), 32, 8192, 256),
        "profile_policies": profile_policies,
    }
    # Invalid strict combo hardening: strict+active_guarded with no reassess budget => force one reassess.
    if sanitized["strict_mode"] and sanitized["rollout_mode"] == "active_guarded" and sanitized["reassess_budget"] == 0:
        sanitized["reassess_budget"] = 1
    try:
        return StateSufficiencyConfig.model_validate(sanitized)
    except Exception:  # noqa: BLE001
        return StateSufficiencyConfig(enabled=False, rollout_mode="disabled")

