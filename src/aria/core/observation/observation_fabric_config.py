from __future__ import annotations

import hashlib
import json
from typing import Any, Literal

from pydantic import BaseModel, Field


class ObservationCapturePolicy(BaseModel):
    enabled: bool = False
    rollout_mode: Literal["disabled", "advisory", "active_guarded"] = "disabled"
    diagnostics_mode: Literal["compact", "verbose"] = "compact"
    redaction_mode: Literal["standard", "strict", "none"] = "standard"
    repeated_capture_strategy: Literal["disabled", "bounded"] = "disabled"
    repeated_capture_count: int = Field(default=1, ge=1, le=5)
    repeated_capture_window_ms: int = Field(default=0, ge=0, le=10000)
    payload_max_bytes: int = Field(default=4096, ge=512, le=131072)
    payload_max_channel_count: int = Field(default=12, ge=1, le=64)
    payload_max_signals_per_channel: int = Field(default=24, ge=1, le=256)
    payload_max_list_items: int = Field(default=8, ge=1, le=256)
    payload_max_str_chars: int = Field(default=256, ge=32, le=8192)
    stability_selected_keys: dict[str, list[str]] = Field(default_factory=dict)
    enabled_channels_by_env: dict[str, list[str]] = Field(default_factory=dict)
    strict_mode: bool = False


class ObservationFabricConfig(BaseModel):
    enabled: bool = False
    rollout_mode: Literal["disabled", "advisory", "active_guarded"] = "disabled"
    schema_version: str = "phase55.observation_bundle.v1"
    engine_version: str = "phase55.observation_fabric_engine.v1"
    summary_schema_version: str = "phase55.observation_fabric.summary.v1"
    capture_policy: ObservationCapturePolicy = Field(default_factory=ObservationCapturePolicy)
    environment_overrides: dict[str, ObservationCapturePolicy] = Field(default_factory=dict)

    def policy_for(self, environment_family: str) -> ObservationCapturePolicy:
        env = str(environment_family or "generic").lower()
        override = self.environment_overrides.get(env)
        if isinstance(override, ObservationCapturePolicy):
            return override
        if isinstance(override, dict):
            try:
                return ObservationCapturePolicy.model_validate(override)
            except Exception:  # noqa: BLE001
                pass
        return self.capture_policy

    def config_fingerprint(self) -> str:
        payload = self.model_dump(mode="json")
        raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def _extract_candidate_payload(state_or_context: dict[str, Any] | None) -> dict[str, Any]:
    payload = dict(state_or_context or {})
    if any(k in payload for k in ("enabled", "rollout_mode", "capture_policy", "environment_overrides")):
        return payload
    user_prefs = payload.get("user_preferences")
    if isinstance(user_prefs, dict):
        candidate = user_prefs.get("observation_fabric_phase55") or user_prefs.get("observation_fabric")
        if isinstance(candidate, dict):
            return candidate
    memory_context = payload.get("memory_context")
    if isinstance(memory_context, dict):
        candidate = memory_context.get("observation_fabric_phase55_config")
        if isinstance(candidate, dict):
            return candidate
    return {}


def _clamp_int(value: Any, lo: int, hi: int, default: int) -> int:
    try:
        iv = int(value)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, iv))


def load_observation_fabric_config(state_or_context: dict[str, Any] | None) -> ObservationFabricConfig:
    raw = _extract_candidate_payload(state_or_context)
    enabled = bool(raw.get("enabled", False))
    rollout_mode = str(raw.get("rollout_mode") or ("advisory" if enabled else "disabled")).strip().lower()
    if rollout_mode not in {"disabled", "advisory", "active_guarded"}:
        rollout_mode = "disabled"
    policy_raw = raw.get("capture_policy") if isinstance(raw.get("capture_policy"), dict) else dict(raw)
    diagnostics_mode = str(policy_raw.get("diagnostics_mode") or "compact").strip().lower()
    if diagnostics_mode not in {"compact", "verbose"}:
        diagnostics_mode = "compact"
    redaction_mode = str(policy_raw.get("redaction_mode") or "standard").strip().lower()
    if redaction_mode not in {"standard", "strict", "none"}:
        redaction_mode = "standard"
    rep_strategy = str(policy_raw.get("repeated_capture_strategy") or "disabled").strip().lower()
    if rep_strategy not in {"disabled", "bounded"}:
        rep_strategy = "disabled"
    rep_count = _clamp_int(policy_raw.get("repeated_capture_count"), 1, 5, 1)
    if rep_strategy == "disabled":
        rep_count = 1
    policy_payload = {
        "enabled": enabled and rollout_mode != "disabled",
        "rollout_mode": rollout_mode,
        "diagnostics_mode": diagnostics_mode,
        "redaction_mode": redaction_mode,
        "repeated_capture_strategy": rep_strategy,
        "repeated_capture_count": rep_count,
        "repeated_capture_window_ms": _clamp_int(policy_raw.get("repeated_capture_window_ms"), 0, 10000, 0),
        "payload_max_bytes": _clamp_int(policy_raw.get("payload_max_bytes"), 512, 131072, 4096),
        "payload_max_channel_count": _clamp_int(policy_raw.get("payload_max_channel_count"), 1, 64, 12),
        "payload_max_signals_per_channel": _clamp_int(policy_raw.get("payload_max_signals_per_channel"), 1, 256, 24),
        "payload_max_list_items": _clamp_int(policy_raw.get("payload_max_list_items"), 1, 256, 8),
        "payload_max_str_chars": _clamp_int(policy_raw.get("payload_max_str_chars"), 32, 8192, 256),
        "strict_mode": bool(policy_raw.get("strict_mode", False)),
        "stability_selected_keys": policy_raw.get("stability_selected_keys") if isinstance(policy_raw.get("stability_selected_keys"), dict) else {},
        "enabled_channels_by_env": policy_raw.get("enabled_channels_by_env") if isinstance(policy_raw.get("enabled_channels_by_env"), dict) else {},
    }
    if policy_payload["strict_mode"] and rollout_mode == "disabled":
        policy_payload["strict_mode"] = False
    cfg_payload = {
        "enabled": enabled and rollout_mode != "disabled",
        "rollout_mode": rollout_mode,
        "capture_policy": policy_payload,
        "environment_overrides": raw.get("environment_overrides") if isinstance(raw.get("environment_overrides"), dict) else {},
    }
    try:
        return ObservationFabricConfig.model_validate(cfg_payload)
    except Exception:  # noqa: BLE001
        return ObservationFabricConfig(enabled=False, rollout_mode="disabled")
