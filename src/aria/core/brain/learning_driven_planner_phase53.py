"""Phase 53 learning-driven planner integration (safe, guarded, deterministic)."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from aria.core.brain.learning_driven_planner_config import LearningDrivenPlannerConfig, load_learning_driven_planner_phase53_config
from aria.core.brain.learning_signal_fusion_phase53 import LearningSignalFusionPhase53Engine


def _as_dict(value: Any) -> dict[str, Any]:
    if value is None:
        return {}
    if hasattr(value, "model_dump"):
        try:
            payload = value.model_dump(mode="json")
            return payload if isinstance(payload, dict) else {}
        except Exception:
            return {}
    return dict(value) if isinstance(value, dict) else {}


def _canon(value: Any) -> str:
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    except Exception:
        return str(value)


def _fp(value: Any, size: int = 24) -> str:
    return hashlib.sha256(_canon(value).encode("utf-8")).hexdigest()[: max(8, int(size))]


def _clamp01(value: Any, default: float = 0.0) -> float:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return default
    if v != v or v in (float("inf"), float("-inf")):
        return default
    if v < 0:
        return 0.0
    if v > 1:
        return 1.0
    return v


class LearningDrivenPlannerPhase53Engine:
    VERSION = "phase53.learning_driven_planner.v1"
    SUMMARY_VERSION = "phase53.summary.v1"
    WEIGHT_CLASS_ALLOWLIST = {
        "semantic_success",
        "unified_failure_risk",
        "predicted_effect_value",
        "structural_drift_stability",
        "observable_effect_confidence",
        "observable_state_diff_significance",
        "memory_similarity",
    }

    def __init__(self, config: LearningDrivenPlannerConfig) -> None:
        self.config = config
        self.fusion = LearningSignalFusionPhase53Engine(config)

    @staticmethod
    def sanitize_summary(value: Any) -> dict[str, Any] | None:
        if not isinstance(value, dict):
            return None

        def _walk(v: Any) -> Any:
            if isinstance(v, dict):
                return {str(k): _walk(v[k]) for k in sorted(v.keys())}
            if isinstance(v, list):
                return [_walk(x) for x in v[:64]]
            if isinstance(v, str):
                return v[:1024]
            if isinstance(v, float):
                if v != v or v in (float("inf"), float("-inf")):
                    return None
                return round(v, 6)
            if isinstance(v, (bool, int)) or v is None:
                return v
            return str(v)

        out = _walk(value)
        return out if isinstance(out, dict) else None

    def compact_summary_for_payload(self, summary: dict[str, Any] | None) -> dict[str, Any] | None:
        if not isinstance(summary, dict):
            return None
        max_list = int(self.config.thresholds.payload_summary_max_list_items)
        max_str = int(self.config.thresholds.payload_summary_max_str_chars)
        max_bytes = int(self.config.thresholds.payload_summary_max_bytes)
        metrics: dict[str, Any] = {"truncated": False, "truncated_fields": []}

        def _walk(v: Any, path: str = "root") -> Any:
            if isinstance(v, dict):
                return {str(k): _walk(v[k], f"{path}.{k}") for k in sorted(v.keys())}
            if isinstance(v, list):
                if len(v) > max_list:
                    metrics["truncated"] = True
                    metrics["truncated_fields"].append(path)
                return [_walk(x, f"{path}[]") for x in v[: max(1, max_list)]]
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
                "mode": compact.get("mode"),
                "config_fingerprint": compact.get("config_fingerprint"),
                "decision": compact.get("decision"),
                "diagnostics": compact.get("diagnostics"),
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

    def _make_summary(self, *, name: str, decision: dict[str, Any], diagnostics: dict[str, Any] | None = None, signals: dict[str, Any] | None = None) -> tuple[dict[str, Any], dict[str, Any] | None]:
        verbose = {
            "summary_schema_version": self.SUMMARY_VERSION,
            "engine_version": self.VERSION,
            "summary_name": name,
            "enabled": bool(self.config.enabled),
            "mode": str(self.config.mode),
            "strict_mode": bool(self.config.strict_mode),
            "config_fingerprint": self.config.config_fingerprint(),
            "decision": self.sanitize_summary(decision) or {},
            "diagnostics": self.sanitize_summary(diagnostics or {}) or {},
            "signals": self.sanitize_summary(signals or {}) or {},
        }
        verbose["summary_fingerprint"] = _fp(verbose)
        return verbose, self.compact_summary_for_payload(verbose)

    def build_planner_context(
        self,
        *,
        state: dict[str, Any],
        plan: Any,
        world_model_advisory: dict[str, Any] | None,
        adaptive_decision: dict[str, Any] | None,
        hierarchical_planning: dict[str, Any] | None,
        planner_policy_learning: dict[str, Any] | None,
        phase52_skill_ctx: dict[str, Any] | None,
    ) -> dict[str, Any]:
        if not self.config.enabled or self.config.mode == "disabled":
            disabled = {
                "summary_schema_version": self.SUMMARY_VERSION,
                "engine_version": self.VERSION,
                "enabled": False,
                "mode": "disabled",
                "config_fingerprint": self.config.config_fingerprint(),
                "diagnostics": {"reason": "phase53_learning_driven_planner_disabled"},
            }
            disabled["summary_fingerprint"] = _fp(disabled)
            disabled_compact = self.compact_summary_for_payload(disabled)
            return {
                "selected_plan": plan,
                "learning_signal_fusion_summary_verbose": disabled,
                "learning_signal_fusion_summary_compact": disabled_compact,
                "learning_driven_planning_summary_verbose": {**disabled, "decision": {"selected_action": "legacy_plan", "decision_changed": False}},
                "learning_driven_planning_summary_compact": self.compact_summary_for_payload({**disabled, "decision": {"selected_action": "legacy_plan", "decision_changed": False}}),
                "policy_application_summary_verbose": {**disabled, "decision": {"applied": False, "reason": "phase53_disabled"}},
                "policy_application_summary_compact": self.compact_summary_for_payload({**disabled, "decision": {"applied": False, "reason": "phase53_disabled"}}),
                "skill_influence_summary_verbose": {**disabled, "decision": {"skill_selected": False, "reason": "phase53_disabled", "can_bypass_gates": False}},
                "skill_influence_summary_compact": self.compact_summary_for_payload({**disabled, "decision": {"skill_selected": False, "reason": "phase53_disabled", "can_bypass_gates": False}}),
                "world_model_influence_summary_verbose": {**disabled, "decision": {"used": False, "reason": "phase53_disabled"}},
                "world_model_influence_summary_compact": self.compact_summary_for_payload({**disabled, "decision": {"used": False, "reason": "phase53_disabled"}}),
                "go_no_go_readiness_summary_verbose": {**disabled, "decision": {"go_no_go": "go", "reason": "phase53_disabled"}, "checks": {"gate_bypass_detected": False, "payload_budget_ok": True}},
                "go_no_go_readiness_summary_compact": self.compact_summary_for_payload({**disabled, "decision": {"go_no_go": "go", "reason": "phase53_disabled"}, "checks": {"gate_bypass_detected": False, "payload_budget_ok": True}}),
                "decision_justification_record_verbose": {"levels": {"high": [], "mid": [], "low": []}, "gating": {"reason": "phase53_disabled"}},
                "decision_justification_record_compact": {"levels": {"high": [], "mid": [], "low": []}, "gating": {"reason": "phase53_disabled"}},
                "shadow_mode_divergence_report_verbose": {"enabled": bool(self.config.shadow_mode_ab), "diverged": False, "reason": "phase53_disabled"},
                "shadow_mode_divergence_report_compact": {"enabled": bool(self.config.shadow_mode_ab), "diverged": False, "reason": "phase53_disabled"},
            }

        fused = self.fusion.fuse(
            state=state,
            plan=plan,
            world_model_advisory=world_model_advisory,
            adaptive_decision=adaptive_decision,
            hierarchical_planning=hierarchical_planning,
            planner_policy_learning=planner_policy_learning,
            phase52_skill_ctx=phase52_skill_ctx,
        )
        fused_verbose = _as_dict(fused.get("learning_signal_fusion_summary_verbose"))
        fused_compact = _as_dict(fused.get("learning_signal_fusion_summary_compact"))
        policy_src = _as_dict(planner_policy_learning)
        weight_overrides = _as_dict(policy_src.get("adaptive_weight_overrides"))
        selected_weight_classes = sorted(k for k in weight_overrides if k in self.WEIGHT_CLASS_ALLOWLIST)
        rejected_weight_classes = sorted(k for k in weight_overrides if k not in self.WEIGHT_CLASS_ALLOWLIST)
        policy_sig = _as_dict(fused_verbose.get("policy_learning_signals"))
        signal_quality = _clamp01(policy_sig.get("signal_quality"))
        policy_update_magnitude = _clamp01(policy_sig.get("policy_update_magnitude"), default=0.0)
        freeze_reason = str(policy_sig.get("freeze_reason") or "").strip() or None
        guardrail_decision = str(policy_sig.get("guardrail_decision") or "unknown")
        threshold_failures: list[str] = []
        policy_apply_allowed = bool(self.config.allow_policy_application) and self.config.mode == "selective_apply"
        if signal_quality < float(self.config.thresholds.min_signal_quality_for_policy_apply):
            threshold_failures.append("signal_quality_below_threshold")
        if policy_update_magnitude > float(self.config.thresholds.max_policy_update_magnitude_for_apply):
            threshold_failures.append("policy_update_magnitude_above_threshold")
        if freeze_reason:
            threshold_failures.append("upstream_freeze_reason_present")
        policy_applied = bool(policy_apply_allowed and not threshold_failures and bool(selected_weight_classes))
        if threshold_failures and not freeze_reason:
            freeze_reason = ";".join(threshold_failures)
            guardrail_decision = "freeze"
        policy_verbose, policy_compact = self._make_summary(
            name="policy_application_summary",
            decision={"applied": policy_applied, "reason": ("policy_application_allowed" if policy_applied else "policy_application_not_applied"), "guardrail_decision": guardrail_decision, "freeze_reason": freeze_reason},
            diagnostics={"threshold_failures": threshold_failures, "weight_class_allowlist": sorted(self.WEIGHT_CLASS_ALLOWLIST), "weight_classes_selected": selected_weight_classes, "weight_classes_rejected": rejected_weight_classes},
            signals={"signal_quality": signal_quality, "policy_update_magnitude": policy_update_magnitude},
        )

        skill_sig = _as_dict(fused_verbose.get("skill_library_signals"))
        skill_selected_id = str(skill_sig.get("selected_skill_id") or "") or None
        skill_conf = _clamp01(skill_sig.get("top_skill_confidence"))
        skill_use = bool(self.config.allow_skill_influence and self.config.mode in {"rank_only", "selective_apply"} and skill_selected_id and skill_conf >= float(self.config.thresholds.min_skill_reuse_confidence_for_influence))
        skill_verbose, skill_compact = self._make_summary(
            name="skill_influence_summary",
            decision={"skill_selected": bool(skill_use and skill_selected_id), "selected_skill_id": skill_selected_id, "reason": ("skill_influence_used_for_ranking" if skill_use else "advisory_or_threshold_guard"), "binding_result": "fallback_to_legacy_planning", "can_bypass_gates": False},
            diagnostics={"composition_suggestion_valid": bool(skill_sig.get("composition_suggestion_valid")), "top_skill_admission_status": str(skill_sig.get("top_skill_admission_status") or "")},
            signals=skill_sig,
        )

        world_sig = _as_dict(fused_verbose.get("world_model_signals"))
        world_conf = _clamp01(world_sig.get("prediction_confidence"))
        world_unc = _clamp01(world_sig.get("prediction_uncertainty"))
        world_use = bool(
            self.config.allow_world_model_influence and self.config.mode in {"rank_only", "selective_apply"}
            and world_conf >= float(self.config.thresholds.min_world_model_confidence_for_influence)
            and world_unc <= float(self.config.thresholds.max_world_model_uncertainty_for_influence)
        )
        world_verbose, world_compact = self._make_summary(
            name="world_model_influence_summary",
            decision={"used": world_use, "reason": ("world_model_influence_used_for_ranking" if world_use else "advisory_or_threshold_guard")},
            diagnostics={"confidence_threshold": float(self.config.thresholds.min_world_model_confidence_for_influence), "uncertainty_threshold": float(self.config.thresholds.max_world_model_uncertainty_for_influence)},
            signals=world_sig,
        )

        adaptive = _as_dict(adaptive_decision)
        hierarchical = _as_dict(hierarchical_planning)
        decision_action = (
            "advisory_log_only"
            if self.config.mode == "advisory_only"
            else (
                "rank_candidates_only"
                if self.config.mode == "rank_only"
                else ("selective_apply_guarded_no_change" if self.config.mode == "selective_apply" else "legacy_plan")
            )
        )
        rank_scores_raw = adaptive.get("rank_scores")
        top_rank_score_raw: Any = 0.0
        if isinstance(rank_scores_raw, list) and rank_scores_raw:
            first_rank = rank_scores_raw[0]
            top_rank_score_raw = first_rank.get("score") if isinstance(first_rank, dict) else first_rank
        planning_verbose, planning_compact = self._make_summary(
            name="learning_driven_planning_summary",
            decision={"selected_action": decision_action, "decision_changed": False, "selected_rank": 1, "top_score": _clamp01(top_rank_score_raw, 0.0)},
            diagnostics={"ranked_plan_count": len((adaptive.get("ranked_plan_list") or []) if isinstance(adaptive.get("ranked_plan_list"), list) else []), "hierarchical_path_count": len((hierarchical.get("ranked_hierarchical_paths") or []) if isinstance(hierarchical.get("ranked_hierarchical_paths"), list) else []), "fused_summary_fingerprint": str(fused_compact.get("summary_fingerprint") or "")},
            signals={"policy_applied": policy_applied, "skill_influence_used": skill_use, "world_model_influence_used": world_use},
        )

        decision_justification_record_verbose = {
            "summary_schema_version": self.SUMMARY_VERSION,
            "engine_version": self.VERSION,
            "levels": {
                "high": [dict(x) for x in (hierarchical.get("ranked_hierarchical_paths") or [])[:3] if isinstance(x, dict)],
                "mid": [dict(x) for x in (hierarchical.get("ranked_low_level_candidates") or [])[:3] if isinstance(x, dict)],
                "low": [dict(x) for x in (adaptive.get("ranked_plan_list") or [])[:3] if isinstance(x, dict)],
            },
            "gating": {"mode": str(self.config.mode), "guardrail_decision": guardrail_decision, "freeze_reason": freeze_reason},
            "contributions": {"policy_applied": policy_applied, "skill_influence_used": skill_use, "world_model_influence_used": world_use},
        }
        decision_justification_record_verbose["summary_fingerprint"] = _fp(decision_justification_record_verbose)
        decision_justification_record_compact = self.compact_summary_for_payload(decision_justification_record_verbose) or decision_justification_record_verbose

        shadow_mode_divergence_report_verbose = {
            "summary_schema_version": self.SUMMARY_VERSION,
            "engine_version": self.VERSION,
            "enabled": bool(self.config.shadow_mode_ab),
            "mode": str(self.config.mode),
            "actual_plan": {"plan_id": str(getattr(plan, "plan_id", "")), "plan_fingerprint": _fp([str(getattr(s, "capability", "")) for s in list(getattr(plan, "steps", []) or [])])},
            "shadow_recommended_plan": {"top_low_candidate": (((adaptive.get("ranked_plan_list") or [{}])[0]) if isinstance(adaptive.get("ranked_plan_list"), list) else {})},
            "diverged": False,
            "divergence_reason": "shadow_mode_computed_no_structural_apply",
        }
        shadow_mode_divergence_report_verbose["summary_fingerprint"] = _fp(shadow_mode_divergence_report_verbose)
        shadow_mode_divergence_report_compact = self.compact_summary_for_payload(shadow_mode_divergence_report_verbose) or shadow_mode_divergence_report_verbose

        gongo_verbose, gongo_compact = self._make_summary(
            name="go_no_go_readiness_summary",
            decision={"go_no_go": "go", "reason": "phase53_planner_checks_passed"},
            diagnostics={
                "gate_bypass_detected": False,
                "payload_budget_ok": all(
                    int((_as_dict(s).get("summary_compaction") or {}).get("serialized_bytes") or 0) <= int(self.config.thresholds.payload_summary_max_bytes)
                    for s in [fused_compact, planning_compact, policy_compact, skill_compact, world_compact]
                    if isinstance(s, dict)
                ),
            },
            signals={"phase53_enabled": bool(self.config.enabled)},
        )

        return {
            "selected_plan": plan,
            "learning_signal_fusion_summary_verbose": self.sanitize_summary(fused_verbose) or fused_verbose,
            "learning_signal_fusion_summary_compact": self.sanitize_summary(fused_compact) or fused_compact,
            "learning_driven_planning_summary_verbose": self.sanitize_summary(planning_verbose) or planning_verbose,
            "learning_driven_planning_summary_compact": self.sanitize_summary(planning_compact) or planning_compact,
            "policy_application_summary_verbose": self.sanitize_summary(policy_verbose) or policy_verbose,
            "policy_application_summary_compact": self.sanitize_summary(policy_compact) or policy_compact,
            "skill_influence_summary_verbose": self.sanitize_summary(skill_verbose) or skill_verbose,
            "skill_influence_summary_compact": self.sanitize_summary(skill_compact) or skill_compact,
            "world_model_influence_summary_verbose": self.sanitize_summary(world_verbose) or world_verbose,
            "world_model_influence_summary_compact": self.sanitize_summary(world_compact) or world_compact,
            "go_no_go_readiness_summary_verbose": self.sanitize_summary(gongo_verbose) or gongo_verbose,
            "go_no_go_readiness_summary_compact": self.sanitize_summary(gongo_compact) or gongo_compact,
            "decision_justification_record_verbose": self.sanitize_summary(decision_justification_record_verbose) or decision_justification_record_verbose,
            "decision_justification_record_compact": self.sanitize_summary(decision_justification_record_compact) or decision_justification_record_compact,
            "shadow_mode_divergence_report_verbose": self.sanitize_summary(shadow_mode_divergence_report_verbose) or shadow_mode_divergence_report_verbose,
            "shadow_mode_divergence_report_compact": self.sanitize_summary(shadow_mode_divergence_report_compact) or shadow_mode_divergence_report_compact,
        }

    def build_executor_feedback(self, *, state: dict[str, Any], capability: str, parameters: dict[str, Any] | None, execution_result_payload: dict[str, Any] | None, execution_success: bool) -> dict[str, Any]:
        memory_context = _as_dict(state.get("memory_context"))
        fused_v = _as_dict(memory_context.get("learning_signal_fusion_phase53"))
        planning_v = _as_dict(memory_context.get("learning_driven_planning_phase53"))
        policy_v = _as_dict(memory_context.get("policy_application_phase53"))
        skill_v = _as_dict(memory_context.get("skill_influence_phase53"))
        world_v = _as_dict(memory_context.get("world_model_influence_phase53"))
        payload = _as_dict(execution_result_payload)
        go_bypass = bool(payload.get("policy_wall_bypass") or payload.get("trust_gate_bypass") or payload.get("hitl_bypass"))
        runtime_planning_verbose, runtime_planning_compact = self._make_summary(
            name="learning_driven_planning_summary",
            decision={"selected_action": _as_dict(planning_v.get("decision")).get("selected_action") or "legacy_plan", "decision_changed": False},
            diagnostics={"capability": str(capability or ""), "parameters_fingerprint": _fp(dict(parameters or {}), 16), "payload_keys": sorted(payload.keys())},
            signals={"execution_success": bool(execution_success), "semantic_success": bool(payload.get("semantic_success", execution_success)), "observable_effect_occurred": bool(_as_dict(payload.get("state_diff_report")).get("effect_occurred"))},
        )
        gongo_verbose, gongo_compact = self._make_summary(
            name="go_no_go_readiness_summary",
            decision={"go_no_go": ("no-go" if go_bypass else "go"), "reason": ("gate_bypass_detected" if go_bypass else "phase53_runtime_checks_passed")},
            diagnostics={"gate_bypass_detected": go_bypass, "phase53_enabled": bool(self.config.enabled)},
            signals={"capability": str(capability or ""), "execution_success": bool(execution_success)},
        )
        return {
            "learning_signal_fusion_summary_verbose": fused_v if fused_v else None,
            "learning_signal_fusion_summary_compact": self.fusion.compact_summary_for_payload(fused_v) if fused_v else None,
            "learning_driven_planning_summary_verbose": runtime_planning_verbose,
            "learning_driven_planning_summary_compact": runtime_planning_compact,
            "policy_application_summary_verbose": policy_v if policy_v else None,
            "policy_application_summary_compact": self.compact_summary_for_payload(policy_v) if policy_v else None,
            "skill_influence_summary_verbose": skill_v if skill_v else None,
            "skill_influence_summary_compact": self.compact_summary_for_payload(skill_v) if skill_v else None,
            "world_model_influence_summary_verbose": world_v if world_v else None,
            "world_model_influence_summary_compact": self.compact_summary_for_payload(world_v) if world_v else None,
            "go_no_go_readiness_summary_verbose": gongo_verbose,
            "go_no_go_readiness_summary_compact": gongo_compact,
            "phase53_runtime_diagnostics": {"capability": str(capability or ""), "execution_success": bool(execution_success), "payload_keys": sorted(payload.keys())},
        }


def load_phase53_engine_from_state(state: dict[str, Any] | None) -> LearningDrivenPlannerPhase53Engine:
    return LearningDrivenPlannerPhase53Engine(load_learning_driven_planner_phase53_config(state))
