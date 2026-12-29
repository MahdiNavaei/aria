from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from typing import Any

from aria.core.observation.observation_bundle_models import (
    ObservationBundle,
    ObservationChannel,
    ObservationStabilitySummary,
)
from aria.core.observation.observation_channels import build_channels_for_environment
from aria.core.observation.observation_fabric_config import ObservationFabricConfig
from aria.core.observation.observation_integration_helpers import (
    build_executor_observation_payload,
    build_planner_observation_payload,
    build_source_context,
    infer_environment_family,
)
from aria.core.observation.observation_normalization import canonical_json, normalize_observation_value
from aria.core.observation.observation_redaction import redact_observation_value
from aria.core.observation.observation_serialization import (
    deterministic_fingerprint,
    parse_bundle_best_effort,
    sanitize_compact_summary,
)
from aria.core.observation.observation_stability import analyze_capture_stability


class ObservationFabricEngine:
    VERSION = "phase55.observation_fabric_engine.v1"
    BUNDLE_SCHEMA_VERSION = "phase55.observation_bundle.v1"
    SUMMARY_SCHEMA_VERSION = "phase55.observation_fabric.summary.v1"

    def __init__(self, config: ObservationFabricConfig) -> None:
        self.config = config

    @staticmethod
    def sanitize_summary(value: Any) -> dict[str, Any] | None:  # noqa: ANN401
        return sanitize_compact_summary(value)

    @staticmethod
    def sanitize_bundle(value: Any) -> dict[str, Any] | None:  # noqa: ANN401
        return parse_bundle_best_effort(value)

    def _bundle_compact_summary(self, bundle: ObservationBundle) -> dict[str, Any]:
        policy = self.config.policy_for(bundle.environment_family)
        max_bytes = int(policy.payload_max_bytes)
        max_channels = int(policy.payload_max_channel_count)
        max_signals = int(policy.payload_max_signals_per_channel)
        metrics: dict[str, Any] = {"truncated": False, "truncated_fields": []}

        channels_out: list[dict[str, Any]] = []
        for idx, ch in enumerate(bundle.channels[:max_channels]):
            if idx >= max_channels:
                metrics["truncated"] = True
                metrics["truncated_fields"].append("channels")
                break
            signals = ch.signals[:max_signals]
            if len(ch.signals) > max_signals:
                metrics["truncated"] = True
                metrics["truncated_fields"].append(f"channel:{ch.channel_type}:signals")
            signal_map = {s.key: s.value for s in signals}
            channels_out.append(
                {
                    "channel_type": ch.channel_type,
                    "signal_count": len(ch.signals),
                    "signals": signal_map,
                    "channel_fingerprint": ch.channel_fingerprint,
                    "truncated": ch.truncated or (len(ch.signals) > max_signals),
                }
            )
        all_signal_values: dict[str, Any] = {}
        for ch in channels_out:
            for k, v in sorted((ch.get("signals") or {}).items()):
                all_signal_values[str(k)] = normalize_observation_value(v, max_list_items=policy.payload_max_list_items, max_str_chars=policy.payload_max_str_chars, max_depth=4)

        compact = {
            "summary_schema_version": self.SUMMARY_SCHEMA_VERSION,
            "engine_version": self.VERSION,
            "enabled": bool(self.config.enabled),
            "rollout_mode": str(self.config.rollout_mode),
            "environment_family": str(bundle.environment_family),
            "bundle_fingerprint": bundle.bundle_fingerprint,
            "bundle_id": bundle.bundle_id,
            "channel_set": [c["channel_type"] for c in channels_out],
            "channel_count": len(bundle.channels),
            "channels": channels_out,
            "signal_values": all_signal_values,
            "stability": (bundle.stability_metadata.model_dump(mode="json") if bundle.stability_metadata else None),
            "capture": {
                "capture_sequence_index": int(bundle.capture_sequence_index),
                "attempt_index": int(bundle.attempt_index),
                "capture_timestamp": bundle.capture_timestamp.isoformat() if getattr(bundle.capture_timestamp, "isoformat", None) else str(bundle.capture_timestamp),
                "repeated_capture_used": int((bundle.stability_metadata.repeated_capture_count if bundle.stability_metadata else 1)) > 1,
            },
            "redaction_mode": bundle.redaction_mode,
            "truncation": dict(bundle.truncation or {}),
            "capture_policy_fingerprint": bundle.capture_policy_fingerprint,
        }
        raw = canonical_json(compact).encode("utf-8")
        if len(raw) > max_bytes:
            metrics["truncated"] = True
            metrics["truncated_fields"].append("size_budget")
            compact = {
                "summary_schema_version": compact.get("summary_schema_version"),
                "engine_version": compact.get("engine_version"),
                "enabled": compact.get("enabled"),
                "rollout_mode": compact.get("rollout_mode"),
                "environment_family": compact.get("environment_family"),
                "bundle_fingerprint": compact.get("bundle_fingerprint"),
                "bundle_id": compact.get("bundle_id"),
                "channel_set": compact.get("channel_set"),
                "channel_count": compact.get("channel_count"),
                "signal_values": {k: compact.get("signal_values", {}).get(k) for k in sorted(list((compact.get("signal_values") or {}).keys()))[:16]},
                "stability": compact.get("stability"),
                "capture": compact.get("capture"),
                "redaction_mode": compact.get("redaction_mode"),
                "truncation": compact.get("truncation"),
                "capture_policy_fingerprint": compact.get("capture_policy_fingerprint"),
            }
            raw = canonical_json(compact).encode("utf-8")
        compact["summary_compaction"] = {
            "truncated": bool(metrics["truncated"]),
            "truncated_fields": sorted(set(metrics["truncated_fields"])),
            "serialized_bytes": len(raw),
            "max_bytes": max_bytes,
        }
        compact["summary_fingerprint"] = hashlib.sha256(raw).hexdigest()[:24]
        return compact

    def _verbose_bundle(self, bundle: ObservationBundle) -> dict[str, Any]:
        data = bundle.model_dump(mode="json")
        data["summary_schema_version"] = self.SUMMARY_SCHEMA_VERSION
        data["engine_version"] = self.VERSION
        return data

    def _apply_channel_filters(self, *, environment_family: str, channels: list[ObservationChannel]) -> list[ObservationChannel]:
        policy = self.config.policy_for(environment_family)
        allowed = policy.enabled_channels_by_env.get(str(environment_family).lower()) if isinstance(policy.enabled_channels_by_env, dict) else None
        if not isinstance(allowed, list) or not allowed:
            return channels[: policy.payload_max_channel_count]
        allowed_set = {str(x) for x in allowed}
        return [c for c in channels if c.channel_type in allowed_set][: policy.payload_max_channel_count]

    def capture_bundle(
        self,
        *,
        environment_family: str,
        observation_data: dict[str, Any] | None,
        source_context: dict[str, Any] | None = None,
        capture_sequence_index: int = 0,
        attempt_index: int = 0,
        repeated_capture_observations: list[dict[str, Any]] | None = None,
    ) -> ObservationBundle:
        policy = self.config.policy_for(environment_family)
        redaction_mode = str(policy.redaction_mode)
        normalized_data = redact_observation_value(
            observation_data or {},
            mode=redaction_mode,
            max_list_items=policy.payload_max_list_items,
            max_str_chars=policy.payload_max_str_chars,
        )
        if not isinstance(normalized_data, dict):
            normalized_data = {"raw": normalized_data}
        channels = build_channels_for_environment(
            environment_family=environment_family,
            data=normalized_data,
            capture_policy=policy.model_dump(mode="json"),
        )
        channels = self._apply_channel_filters(environment_family=environment_family, channels=channels)
        # apply per-channel signal caps
        capped_channels: list[ObservationChannel] = []
        for ch in channels:
            if len(ch.signals) > policy.payload_max_signals_per_channel:
                ch.truncated = True
                ch.omitted_sections.append("signals")
                ch.signals = ch.signals[: policy.payload_max_signals_per_channel]
                ch.metadata["omitted_signal_count"] = max(0, len(ch.signals) - policy.payload_max_signals_per_channel)
            ch.channel_fingerprint = deterministic_fingerprint(ch.model_dump(mode="json"))
            capped_channels.append(ch)
        repeated = [dict(normalized_data)]
        if str(policy.repeated_capture_strategy) == "bounded":
            for extra in (repeated_capture_observations or [])[: max(0, policy.repeated_capture_count - 1)]:
                if isinstance(extra, dict):
                    repeated.append(
                        redact_observation_value(extra, mode=redaction_mode, max_list_items=policy.payload_max_list_items, max_str_chars=policy.payload_max_str_chars)
                    )
        stability_keys = None
        if isinstance(policy.stability_selected_keys, dict):
            stability_keys = policy.stability_selected_keys.get(str(environment_family).lower())
        stability = analyze_capture_stability(
            repeated,
            selected_keys=list(stability_keys) if isinstance(stability_keys, list) else None,
            stabilization_window_ms=int(policy.repeated_capture_window_ms),
        )
        bundle = ObservationBundle(
            schema_version=self.BUNDLE_SCHEMA_VERSION,
            environment_family=str(environment_family),
            capture_timestamp=datetime.now(UTC),
            capture_sequence_index=int(capture_sequence_index),
            attempt_index=int(attempt_index),
            source_context=dict(source_context or {}),
            channels=capped_channels,
            stability_metadata=stability,
            redaction_mode=redaction_mode,
            capture_policy_fingerprint=self.config.config_fingerprint(),
        )
        bundle_payload_for_fp = {
            "schema_version": bundle.schema_version,
            "environment_family": bundle.environment_family,
            "capture_sequence_index": bundle.capture_sequence_index,
            "attempt_index": bundle.attempt_index,
            "source_context": normalize_observation_value(bundle.source_context, max_list_items=policy.payload_max_list_items, max_str_chars=policy.payload_max_str_chars, max_depth=4),
            "channels": [c.model_dump(mode="json") for c in bundle.channels],
            "stability_metadata": bundle.stability_metadata.model_dump(mode="json") if bundle.stability_metadata else None,
        }
        bundle.bundle_fingerprint = deterministic_fingerprint(bundle_payload_for_fp)
        bundle.bundle_id = f"obs_{bundle.bundle_fingerprint}"
        bundle.truncation = {
            "channel_cap": int(policy.payload_max_channel_count),
            "signal_cap": int(policy.payload_max_signals_per_channel),
            "payload_max_bytes": int(policy.payload_max_bytes),
        }
        compact = self._bundle_compact_summary(bundle)
        verbose = self._verbose_bundle(bundle)
        bundle.compact_summary = compact
        bundle.verbose_diagnostics = verbose if policy.diagnostics_mode == "verbose" else None
        if policy.diagnostics_mode != "verbose":
            bundle.omitted_sections.append("verbose_diagnostics")
        return bundle

    def _phase54_handshake_payload(self, compact_summary: dict[str, Any] | None) -> dict[str, Any]:
        compact = self.sanitize_summary(compact_summary)
        signal_values = ((compact or {}).get("signal_values") or {}) if isinstance(compact, dict) else {}
        stability = ((compact or {}).get("stability") or {}) if isinstance(compact, dict) else {}
        return {
            "observation_fabric_summary": compact,
            "phase55_observation_signals": dict(signal_values) if isinstance(signal_values, dict) else {},
            "phase55_observation_stability": dict(stability) if isinstance(stability, dict) else {},
        }

    def build_planner_context(self, *, state: dict[str, Any], plan: Any) -> dict[str, Any]:  # noqa: ANN401
        env = infer_environment_family(None, payload={}, state_domain=str(state.get("domain") or ""))
        payload = build_planner_observation_payload(state=state, plan=plan)
        memory_context = state.get("memory_context") if isinstance(state.get("memory_context"), dict) else {}
        prev = (memory_context or {}).get("observation_fabric_phase55_last_data")
        repeated = [prev] if isinstance(prev, dict) else []
        bundle = self.capture_bundle(
            environment_family=env,
            observation_data=payload,
            source_context=build_source_context(state=state, capability=str(payload.get("next_capability") or ""), origin="planner_phase55"),
            capture_sequence_index=int(((memory_context or {}).get("observation_fabric_phase55_runtime") or {}).get("planner_capture_count", 0)),
            attempt_index=int(((memory_context or {}).get("observation_fabric_phase55_runtime") or {}).get("attempt_index", 0)),
            repeated_capture_observations=repeated,
        )
        compact = self.sanitize_summary(bundle.compact_summary)
        verbose = self.sanitize_bundle(bundle.verbose_diagnostics) if isinstance(bundle.verbose_diagnostics, dict) else None
        runtime = {
            "enabled": bool(self.config.enabled),
            "environment_family": env,
            "bundle_fingerprint": bundle.bundle_fingerprint,
            "channel_set": [c.channel_type for c in bundle.channels],
            "planner_capture_count": int(((memory_context or {}).get("observation_fabric_phase55_runtime") or {}).get("planner_capture_count", 0)) + 1,
            "attempt_index": int(bundle.attempt_index),
            "stability": (bundle.stability_metadata.model_dump(mode="json") if bundle.stability_metadata else None),
            "phase54_handshake": self._phase54_handshake_payload(compact),
        }
        return {
            "selected_plan": plan,
            "observation_fabric_summary_verbose": verbose if isinstance(verbose, dict) else (bundle.compact_summary if isinstance(bundle.compact_summary, dict) else {"enabled": False}),
            "observation_fabric_summary_compact": compact if isinstance(compact, dict) else {"enabled": False},
            "observation_fabric_runtime": runtime,
            "observation_fabric_bundle_compact": self.sanitize_bundle(bundle.model_dump(mode="json")),
            "observation_fabric_last_data": payload,
        }

    def build_executor_feedback(
        self,
        *,
        state: dict[str, Any],
        capability: str,
        parameters: dict[str, Any] | None,
        execution_result_payload: dict[str, Any] | None,
        execution_success: bool,
    ) -> dict[str, Any]:
        env = infer_environment_family(capability, payload=execution_result_payload or {}, state_domain=str(state.get("domain") or ""))
        memory_context = state.get("memory_context") if isinstance(state.get("memory_context"), dict) else {}
        payload = build_executor_observation_payload(
            state=state,
            capability=capability,
            parameters=parameters,
            execution_payload=execution_result_payload,
            execution_success=execution_success,
        )
        prev = (memory_context or {}).get("observation_fabric_phase55_last_data")
        repeated = [prev] if isinstance(prev, dict) else []
        bundle = self.capture_bundle(
            environment_family=env,
            observation_data=payload,
            source_context=build_source_context(state=state, capability=capability, origin="executor_phase55"),
            capture_sequence_index=int(((memory_context or {}).get("observation_fabric_phase55_runtime") or {}).get("executor_capture_count", 0)),
            attempt_index=int(((memory_context or {}).get("observation_fabric_phase55_runtime") or {}).get("attempt_index", 0)),
            repeated_capture_observations=repeated,
        )
        compact = self.sanitize_summary(bundle.compact_summary)
        verbose = self.sanitize_bundle(bundle.verbose_diagnostics) if isinstance(bundle.verbose_diagnostics, dict) else None
        runtime_prev = (memory_context or {}).get("observation_fabric_phase55_runtime")
        runtime = {
            "enabled": bool(self.config.enabled),
            "environment_family": env,
            "bundle_fingerprint": bundle.bundle_fingerprint,
            "channel_set": [c.channel_type for c in bundle.channels],
            "executor_capture_count": int((runtime_prev or {}).get("executor_capture_count", 0)) + 1,
            "planner_capture_count": int((runtime_prev or {}).get("planner_capture_count", 0)) if isinstance(runtime_prev, dict) else 0,
            "attempt_index": int(bundle.attempt_index) + 1,
            "stability": (bundle.stability_metadata.model_dump(mode="json") if bundle.stability_metadata else None),
            "phase54_handshake": self._phase54_handshake_payload(compact),
        }
        return {
            "observation_fabric_summary_verbose": verbose if isinstance(verbose, dict) else (bundle.compact_summary if isinstance(bundle.compact_summary, dict) else {"enabled": False}),
            "observation_fabric_summary_compact": compact if isinstance(compact, dict) else {"enabled": False},
            "observation_fabric_runtime": runtime,
            "observation_fabric_bundle_compact": self.sanitize_bundle(bundle.model_dump(mode="json")),
            "observation_fabric_last_data": payload,
        }
