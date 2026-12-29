"""Phase 54 State Sufficiency Engine (cross-environment, deterministic, additive)."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from pydantic import BaseModel, Field

from aria.core.brain.state_sufficiency_config import StateSufficiencyConfig
from aria.core.brain.state_sufficiency_observation_adapters import adapt_observation_bundle
from aria.core.brain.state_sufficiency_profiles import (
    StateSufficiencyProfile,
    infer_profile_from_capability,
    profile_environment_hint,
)
from aria.core.brain.state_sufficiency_signals import StateSufficiencySignal, clamp01, deterministic_signal_sort


class StateSufficiencyVerdict(str):
    SUFFICIENT = "SUFFICIENT"
    INSUFFICIENT = "INSUFFICIENT"
    UNKNOWN = "UNKNOWN"


class StateSufficiencyAssessment(BaseModel):
    """Typed sufficiency assessment result."""

    profile: str
    sufficiency_score: float = Field(default=0.0, ge=0.0, le=1.0)
    verdict: str = StateSufficiencyVerdict.UNKNOWN
    blocking_reasons: list[str] = Field(default_factory=list)
    supporting_signals: list[StateSufficiencySignal] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    capture_attempt_index: int = 0
    evaluation_mode: str = "advisory"
    evaluator_version: str = "phase54.state_sufficiency_engine.v1"
    schema_version: str = "phase54.state_sufficiency.v1"
    diagnostics_compact: dict[str, Any] = Field(default_factory=dict)
    diagnostics_verbose: dict[str, Any] | None = None


def _canon(value: Any) -> str:
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    except Exception:  # noqa: BLE001
        return str(value)


def _fp(value: Any) -> str:
    return hashlib.sha256(_canon(value).encode("utf-8")).hexdigest()[:24]


def _coerce_profile(value: StateSufficiencyProfile | str) -> StateSufficiencyProfile | None:
    try:
        return value if isinstance(value, StateSufficiencyProfile) else StateSufficiencyProfile(str(value))
    except ValueError:
        return None


def _round_float(value: Any, default: float = 0.0) -> float:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return default
    if v != v or v in (float("inf"), float("-inf")):
        return default
    return round(v, 6)


class StateSufficiencyEngine:
    """Deterministic sufficiency evaluator with compact/verbose summaries."""

    VERSION = "phase54.state_sufficiency_engine.v1"
    SUMMARY_SCHEMA_VERSION = "phase54.state_sufficiency.summary.v1"

    def __init__(self, config: StateSufficiencyConfig) -> None:
        self.config = config

    @staticmethod
    def sanitize_summary(value: Any) -> dict[str, Any] | None:  # noqa: ANN401
        if not isinstance(value, dict):
            return None

        def _walk(v: Any) -> Any:  # noqa: ANN401
            if isinstance(v, dict):
                return {str(k): _walk(v[k]) for k in sorted(v)}
            if isinstance(v, list):
                return [_walk(x) for x in v[:64]]
            if isinstance(v, str):
                return v[:2048]
            if isinstance(v, float):
                return None if (v != v or v in (float("inf"), float("-inf"))) else round(v, 6)
            if isinstance(v, (bool, int)) or v is None:
                return v
            return str(v)

        out = _walk(value)
        return out if isinstance(out, dict) else None

    def compact_summary_for_payload(self, summary: dict[str, Any] | None) -> dict[str, Any] | None:
        if not isinstance(summary, dict):
            return None
        max_bytes = int(self.config.payload_diagnostics_max_bytes)
        max_list = int(self.config.payload_max_list_items)
        max_str = int(self.config.payload_max_str_chars)
        metrics: dict[str, Any] = {"truncated": False, "truncated_fields": []}

        def _walk(v: Any, path: str = "root") -> Any:  # noqa: ANN401
            if isinstance(v, dict):
                return {str(k): _walk(v[k], f"{path}.{k}") for k in sorted(v)}
            if isinstance(v, list):
                if len(v) > max_list:
                    metrics["truncated"] = True
                    metrics["truncated_fields"].append(path)
                return [_walk(x, f"{path}[]") for x in v[:max_list]]
            if isinstance(v, str):
                if len(v) > max_str:
                    metrics["truncated"] = True
                    metrics["truncated_fields"].append(path)
                    return v[: max(8, max_str) - 3] + "..."
                return v
            if isinstance(v, float):
                if v != v or v in (float("inf"), float("-inf")):
                    return None
                return round(v, 6)
            if isinstance(v, (bool, int)) or v is None:
                return v
            return str(v)

        compact = _walk(summary)
        if not isinstance(compact, dict):
            return None
        raw = _canon(compact).encode("utf-8")
        if len(raw) > max_bytes:
            metrics["truncated"] = True
            metrics["truncated_fields"].append("size_budget")
            compact = {
                "summary_schema_version": compact.get("summary_schema_version"),
                "engine_version": compact.get("engine_version"),
                "enabled": compact.get("enabled"),
                "rollout_mode": compact.get("rollout_mode"),
                "evaluation_mode": compact.get("evaluation_mode"),
                "profile": compact.get("profile"),
                "assessment": compact.get("assessment"),
                "decision": compact.get("decision"),
                "config_fingerprint": compact.get("config_fingerprint"),
                "summary_fingerprint": compact.get("summary_fingerprint"),
            }
            raw = _canon(compact).encode("utf-8")
        compact["summary_compaction"] = {
            "truncated": bool(metrics["truncated"]),
            "truncated_fields": sorted(set(str(x) for x in metrics["truncated_fields"])),
            "serialized_bytes": int(len(raw)),
            "max_bytes": max_bytes,
        }
        return compact

    def _score_signals(
        self,
        *,
        profile: StateSufficiencyProfile | None,
        signals_map: dict[str, Any],
    ) -> tuple[list[StateSufficiencySignal], float]:
        policy = self.config.policy_for(profile.value if isinstance(profile, StateSufficiencyProfile) else str(profile or ""))
        typed: list[StateSufficiencySignal] = []
        positive_weight_total = 0.0
        weighted_sum = 0.0
        for name, raw_value in sorted(signals_map.items()):
            sig = StateSufficiencySignal.from_raw(name=name, value=raw_value, source="adapter")
            weight = float(policy.signal_weights.get(sig.name, 0.0))
            sig.weight = round(weight, 6)
            normalized = sig.normalized if isinstance(sig.normalized, float) else 0.0
            sig.contribution = round(normalized * abs(weight), 6)
            typed.append(sig)
            if weight >= 0:
                positive_weight_total += abs(weight)
                weighted_sum += normalized * abs(weight)
            else:
                # negative weights are treated as penalties (instability / stale / skeletons)
                penalty = (1.0 - normalized) * abs(weight)
                positive_weight_total += abs(weight)
                weighted_sum += penalty
        score = 0.0 if positive_weight_total <= 0 else (weighted_sum / positive_weight_total)
        return deterministic_signal_sort(typed), clamp01(score, default=0.0)

    def _blocking_reasons(
        self,
        *,
        profile: StateSufficiencyProfile | None,
        signals: list[StateSufficiencySignal],
        adapted: dict[str, Any],
        score: float,
        confidence: float,
    ) -> list[str]:
        if profile is None:
            return ["S-STATE-INSUFFICIENT-UNKNOWN-PROFILE"]
        policy = self.config.policy_for(profile.value)
        signal_index = {s.name: s for s in signals}
        blockers: list[str] = []
        missing = [k for k in policy.required_signals if not signal_index.get(k) or not bool(signal_index[k].present)]
        if missing:
            blockers.append("S-STATE-INSUFFICIENT-MISSING-REQUIRED-SIGNALS")
        age_ms = adapted.get("signals", {}).get("observation_age_ms")
        try:
            age = float(age_ms) if age_ms is not None else None
        except (TypeError, ValueError):
            age = None
        if age is not None and age > float(self.config.max_assessment_age_ms):
            blockers.append("S-STATE-INSUFFICIENT-UNSTABLE-OBSERVATION")
        if profile in {StateSufficiencyProfile.SEARCH_RESULTS_READY, StateSufficiencyProfile.LIST_EXTRACT_READY}:
            result_count = adapted.get("signals", {}).get("result_count")
            skeleton_count = adapted.get("signals", {}).get("skeleton_count")
            try:
                rc = float(result_count) if result_count is not None else 0.0
            except (TypeError, ValueError):
                rc = 0.0
            try:
                sk = float(skeleton_count) if skeleton_count is not None else 0.0
            except (TypeError, ValueError):
                sk = 0.0
            if rc <= 0 and sk > 0:
                blockers.append("S-STATE-INSUFFICIENT-EARLY-CAPTURE")
            consistency = signal_index.get("repeated_capture_consistency")
            if consistency and isinstance(consistency.normalized, float) and consistency.normalized < 0.5:
                blockers.append("S-STATE-INSUFFICIENT-UNSTABLE-OBSERVATION")
        if profile == StateSufficiencyProfile.FILE_WRITE_COMPLETE:
            stable = signal_index.get("file_size_stable")
            if not stable or not bool(stable.value):
                blockers.append("S-STATE-INSUFFICIENT-FILE-NOT-STABLE")
        if profile in {StateSufficiencyProfile.CLI_COMMAND_SETTLED, StateSufficiencyProfile.TOOL_RESPONSE_STABLE, StateSufficiencyProfile.IDE_TASK_COMPLETE}:
            out_stable = signal_index.get("stdout_stable")
            terminal = signal_index.get("connector_status_terminal")
            exit_present = signal_index.get("exit_code_present")
            if (out_stable and not bool(out_stable.value)) or (terminal and not bool(terminal.value)) or (exit_present and not bool(exit_present.value)):
                blockers.append("S-STATE-INSUFFICIENT-TOOL-OUTPUT-NOT-SETTLED")
        if score < float(policy.sufficient_score) and not blockers:
            blockers.append("S-STATE-INSUFFICIENT-UNSTABLE-OBSERVATION")
        if score >= float(policy.sufficient_score) and confidence >= float(policy.confidence_min):
            # warnings-only code when sufficient but imperfect
            if any(
                s.name in {"skeleton_count", "dom_mutation_rate", "observation_age_ms"}
                and isinstance(s.normalized, float)
                and s.normalized < 0.7
                for s in signals
            ):
                blockers.append("S-STATE-SUFFICIENT-WITH-WARNINGS")
        return sorted(set(blockers))

    def _confidence(self, signals: list[StateSufficiencySignal], *, adapted: dict[str, Any], profile: StateSufficiencyProfile | None) -> float:
        if profile is None:
            return 0.0
        policy = self.config.policy_for(profile.value)
        present_required = 0
        total_required = max(1, len(policy.required_signals))
        signal_index = {s.name: s for s in signals}
        for name in policy.required_signals:
            sig = signal_index.get(name)
            if sig and sig.present:
                present_required += 1
        consistency = signal_index.get("repeated_capture_consistency")
        consistency_score = consistency.normalized if (consistency and isinstance(consistency.normalized, float)) else 0.5
        freshness = signal_index.get("observation_age_ms")
        freshness_score = freshness.normalized if (freshness and isinstance(freshness.normalized, float)) else 0.5
        return clamp01(((present_required / total_required) * 0.5) + (consistency_score * 0.3) + (freshness_score * 0.2))

    def assess(
        self,
        *,
        profile: StateSufficiencyProfile | str,
        observation_bundle: dict[str, Any] | None,
        capture_attempt_index: int = 0,
        evaluation_mode: str | None = None,
    ) -> StateSufficiencyAssessment:
        """Deterministically assess sufficiency for a profile and observation bundle."""

        mode = str(evaluation_mode or self.config.rollout_mode or "advisory")
        adapted = adapt_observation_bundle(profile=profile, observation_bundle=observation_bundle)
        prof = _coerce_profile(profile)
        typed_signals, score = self._score_signals(profile=prof, signals_map=dict(adapted.get("signals") or {}))
        confidence = self._confidence(typed_signals, adapted=adapted, profile=prof)
        blockers = self._blocking_reasons(profile=prof, signals=typed_signals, adapted=adapted, score=score, confidence=confidence)
        if prof is None:
            verdict = StateSufficiencyVerdict.UNKNOWN
        else:
            policy = self.config.policy_for(prof.value)
            if score >= float(policy.sufficient_score) and confidence >= float(policy.confidence_min):
                verdict = StateSufficiencyVerdict.SUFFICIENT
            else:
                verdict = StateSufficiencyVerdict.INSUFFICIENT

        verbose = {
            "summary_schema_version": self.SUMMARY_SCHEMA_VERSION,
            "engine_version": self.VERSION,
            "enabled": bool(self.config.enabled),
            "rollout_mode": str(self.config.rollout_mode),
            "evaluation_mode": str(mode),
            "profile": str(getattr(prof, "value", profile)),
            "config_fingerprint": self.config.config_fingerprint(),
            "assessment": {
                "sufficiency_score": _round_float(score),
                "verdict": str(verdict),
                "confidence": _round_float(confidence),
                "blocking_reasons": list(blockers),
                "capture_attempt_index": int(capture_attempt_index),
                "required_signals_present": sum(
                    1
                    for x in typed_signals
                    if x.name in set(self.config.policy_for(getattr(prof, "value", str(profile))).required_signals) and x.present
                ),
            },
            "signals": [s.model_dump(mode="json") for s in typed_signals],
            "adapter": {
                "environment": adapted.get("environment"),
                "readiness_hints": adapted.get("readiness_hints") or {},
                "evidence_summary": adapted.get("evidence_summary") or {},
                "fingerprint": adapted.get("fingerprint"),
            },
            "decision": self._active_mode_decision(
                verdict=str(verdict),
                blockers=blockers,
                profile=str(getattr(prof, "value", profile)),
                evaluation_mode=str(mode),
                capture_attempt_index=int(capture_attempt_index),
            ),
        }
        verbose["summary_fingerprint"] = _fp(verbose)
        compact = self.compact_summary_for_payload(verbose) or {"enabled": bool(self.config.enabled), "profile": str(profile)}
        assessment = StateSufficiencyAssessment(
            profile=str(getattr(prof, "value", profile)),
            sufficiency_score=clamp01(score),
            verdict=str(verdict),
            blocking_reasons=list(blockers),
            supporting_signals=typed_signals,
            confidence=clamp01(confidence),
            capture_attempt_index=int(capture_attempt_index),
            evaluation_mode=str(mode),
            evaluator_version=self.VERSION,
            schema_version=self.SUMMARY_SCHEMA_VERSION,
            diagnostics_compact=compact,
            diagnostics_verbose=verbose if self.config.diagnostics_mode == "verbose" else None,
        )
        return assessment

    def _active_mode_decision(
        self,
        *,
        verdict: str,
        blockers: list[str],
        profile: str,
        evaluation_mode: str,
        capture_attempt_index: int,
    ) -> dict[str, Any]:
        """Bounded guarded action recommendation; no security gate bypass."""

        if not bool(self.config.enabled) or str(self.config.rollout_mode) == "disabled":
            return {"selected_action": "disabled", "action_applied": False}
        if str(self.config.rollout_mode) == "advisory":
            return {"selected_action": "annotate_only", "action_applied": False}
        # active_guarded: bounded and non-privileged recommendations only
        if verdict == StateSufficiencyVerdict.SUFFICIENT:
            return {"selected_action": "proceed", "action_applied": False}
        # bounded defer / recapture recommendation
        can_reassess = int(capture_attempt_index) < int(self.config.reassess_budget)
        if can_reassess:
            return {
                "selected_action": "request_reassess_capture",
                "action_applied": True,
                "bounded": True,
                "attempts_remaining": int(self.config.reassess_budget) - int(capture_attempt_index),
                "non_privileged": True,
            }
        return {
            "selected_action": "annotate_insufficient_no_reassess_budget",
            "action_applied": False,
            "bounded": True,
            "attempts_remaining": 0,
            "non_privileged": True,
        }

    @staticmethod
    def _merge_phase55_signals_into_data(
        *,
        data: dict[str, Any],
        phase55_payload: dict[str, Any] | None,
    ) -> dict[str, Any]:
        out = dict(data or {})
        if not isinstance(phase55_payload, dict):
            return out
        signals_map = phase55_payload.get("phase55_observation_signals")
        if not isinstance(signals_map, dict):
            compact = phase55_payload.get("observation_fabric_summary")
            if isinstance(compact, dict):
                maybe_signals = compact.get("signal_values")
                if isinstance(maybe_signals, dict):
                    signals_map = maybe_signals
        if isinstance(signals_map, dict):
            for key, value in sorted(signals_map.items()):
                if out.get(key) is None:
                    out[key] = value
        stability = phase55_payload.get("phase55_observation_stability")
        if not isinstance(stability, dict):
            compact = phase55_payload.get("observation_fabric_summary")
            if isinstance(compact, dict) and isinstance(compact.get("stability"), dict):
                stability = compact.get("stability")
        if isinstance(stability, dict):
            if out.get("repeated_capture_consistency") is None:
                out["repeated_capture_consistency"] = stability.get("consistency_score")
            if out.get("observation_age_ms") is None and isinstance(phase55_payload.get("observation_fabric_summary"), dict):
                cap = ((phase55_payload.get("observation_fabric_summary") or {}).get("capture") or {})
                if isinstance(cap, dict):
                    # Phase55 compact already normalized capture metadata; age may still be absent.
                    out["phase55_repeated_capture_used"] = cap.get("repeated_capture_used")
        return out

    def build_planner_context(
        self,
        *,
        state: dict[str, Any],
        plan: Any,  # noqa: ANN401
    ) -> dict[str, Any]:
        """Planner advisory context (safe-by-default)."""

        current_obs = state.get("current_observation")
        memory_context = state.get("memory_context") if isinstance(state.get("memory_context"), dict) else {}
        phase55_runtime = (memory_context or {}).get("observation_fabric_phase55_runtime")
        phase55_handshake = (
            phase55_runtime.get("phase54_handshake")
            if isinstance(phase55_runtime, dict) and isinstance(phase55_runtime.get("phase54_handshake"), dict)
            else None
        )
        bundle = {
            "environment": "web" if str(state.get("domain") or "").lower() in {"job_apply", "web", "browser"} else "generic",
            "captured_at_ms": (current_obs or {}).get("captured_at_ms") if isinstance(current_obs, dict) else None,
            "capture_attempt_index": int((memory_context or {}).get("state_sufficiency_phase54_attempt", 0)),
            "data": self._merge_phase55_signals_into_data(
                data=(dict(current_obs or {}) if isinstance(current_obs, dict) else {}),
                phase55_payload=phase55_handshake,
            ),
        }
        next_cap = ""
        try:
            next_step = getattr(plan, "current_step", None)
            next_cap = str(getattr(next_step, "capability", "") or "")
        except Exception:  # noqa: BLE001
            next_cap = ""
        profile = infer_profile_from_capability(next_cap or "generic", getattr(getattr(plan, "current_step", None), "parameters", {}) or {})
        assessment = self.assess(profile=profile, observation_bundle=bundle, capture_attempt_index=int(bundle["capture_attempt_index"]), evaluation_mode=self.config.rollout_mode)
        verbose = assessment.diagnostics_verbose or self.sanitize_summary(assessment.diagnostics_compact) or {}
        compact = assessment.diagnostics_compact
        return {
            "selected_plan": plan,
            "state_sufficiency_summary_verbose": verbose,
            "state_sufficiency_summary_compact": compact,
            "state_sufficiency_assessment": assessment.model_dump(mode="json"),
            "state_sufficiency_runtime": {
                "profile": assessment.profile,
                "verdict": assessment.verdict,
                "blocking_reasons": list(assessment.blocking_reasons),
                "sufficiency_score": assessment.sufficiency_score,
                "confidence": assessment.confidence,
                "planner_decision": (compact.get("decision") if isinstance(compact, dict) else {}),
            },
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
        """Executor feedback assessment based on execution payload + observation summaries."""

        payload = dict(execution_result_payload or {})
        # Infer environment from capability + available structural fields.
        if str(capability or "").startswith("web."):
            env = "web"
        elif "file" in str(capability or "") or payload.get("artifact_path") or payload.get("file_path"):
            env = "filesystem"
        elif "command" in str(capability or "") or "cli" in str(capability or ""):
            env = "tool"
        else:
            env = str(((payload.get("structured_observation") or {}).get("domain")) or "generic")
        data = self._build_executor_observation_data(
            state=state,
            capability=str(capability or ""),
            parameters=dict(parameters or {}),
            payload=payload,
            execution_success=bool(execution_success),
            environment=env,
        )
        profile = infer_profile_from_capability(str(capability or ""), dict(parameters or {}))
        memory_context = state.get("memory_context") if isinstance(state.get("memory_context"), dict) else {}
        capture_attempt_index = int(((memory_context or {}).get("state_sufficiency_phase54_runtime") or {}).get("capture_attempt_index", 0))
        assessment = self.assess(
            profile=profile,
            observation_bundle={"environment": env, "data": data, "capture_attempt_index": capture_attempt_index},
            capture_attempt_index=capture_attempt_index,
            evaluation_mode=self.config.rollout_mode,
        )
        verbose = assessment.diagnostics_verbose or self.sanitize_summary(assessment.diagnostics_compact) or {}
        compact = assessment.diagnostics_compact
        return {
            "state_sufficiency_summary_verbose": verbose,
            "state_sufficiency_summary_compact": compact,
            "state_sufficiency_assessment": assessment.model_dump(mode="json"),
            "state_sufficiency_runtime": {
                "last_updated_at": state.get("last_update").isoformat() if getattr(state.get("last_update"), "isoformat", None) else None,
                "capability": str(capability or ""),
                "profile": assessment.profile,
                "verdict": assessment.verdict,
                "capture_attempt_index": capture_attempt_index + 1,
                "blocking_reasons": list(assessment.blocking_reasons),
            },
        }

    @staticmethod
    def _build_executor_observation_data(
        *,
        state: dict[str, Any],
        capability: str,
        parameters: dict[str, Any],
        payload: dict[str, Any],
        execution_success: bool,
        environment: str,
    ) -> dict[str, Any]:
        data: dict[str, Any] = {}
        if environment == "web":
            obs = payload.get("observation") if isinstance(payload.get("observation"), dict) else {}
            data.update(obs if isinstance(obs, dict) else {})
            data["current_url"] = data.get("current_url") or data.get("page_url") or ((state.get("current_observation") or {}).get("page_url") if isinstance(state.get("current_observation"), dict) else None)
            data["title"] = data.get("title") or ((state.get("current_observation") or {}).get("title") if isinstance(state.get("current_observation"), dict) else None)
            if data.get("result_count") is None:
                offers = payload.get("offers")
                rows = payload.get("rows")
                links = payload.get("links")
                if isinstance(offers, list):
                    data["result_count"] = len(offers)
                elif isinstance(rows, list):
                    data["result_count"] = len(rows)
                elif isinstance(links, list):
                    data["links"] = links
            data["active_url_stable"] = payload.get("active_url_stable", True if execution_success else None)
            data["repeated_capture_consistency"] = payload.get("repeated_capture_consistency")
            data["network_quiet_window_ms"] = payload.get("network_quiet_window_ms")
            data["dom_mutation_rate"] = payload.get("dom_mutation_rate")
            data["skeleton_count"] = payload.get("skeleton_count")
            data["target_keyword_presence"] = payload.get("target_keyword_presence")
        elif environment == "filesystem":
            data["file_exists"] = payload.get("file_exists", bool(payload.get("artifact_path") or payload.get("path")))
            data["file_size_stable"] = payload.get("file_size_stable")
            data["file_parse_success"] = payload.get("file_parse_success", bool(payload.get("parse_success")))
            data["sheet_count"] = payload.get("sheet_count")
            data["expected_columns_present"] = payload.get("expected_columns_present")
            data["artifact_hash"] = payload.get("artifact_hash")
            data["path"] = payload.get("artifact_path") or payload.get("path")
        elif environment == "tool":
            data["stdout_stable"] = payload.get("stdout_stable")
            data["exit_code"] = payload.get("exit_code")
            data["exit_code_present"] = payload.get("exit_code") is not None
            data["connector_status"] = payload.get("connector_status")
            data["connector_status_terminal"] = payload.get("connector_status_terminal")
            data["artifact_hash_present"] = bool(payload.get("artifact_hash"))
            data["stdout_hash"] = payload.get("stdout_hash")
            data["previous_stdout_hash"] = payload.get("previous_stdout_hash")
        else:
            data["target_keyword_presence"] = payload.get("target_keyword_presence")
            data["artifact_hash_present"] = bool(payload.get("artifact_hash"))
            data["connector_status_terminal"] = payload.get("connector_status_terminal")
        # State diff/age signals if present
        state_diff = payload.get("state_diff_report")
        if isinstance(state_diff, dict):
            data["repeated_capture_consistency"] = data.get("repeated_capture_consistency", 1.0 if not state_diff.get("changes") else 0.5)
        data["observation_age_ms"] = payload.get("observation_age_ms")
        return StateSufficiencyEngine._merge_phase55_signals_into_data(data=data, phase55_payload=payload)
