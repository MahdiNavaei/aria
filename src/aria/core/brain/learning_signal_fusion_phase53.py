"""Phase 53 learning signal fusion (planner-consumable, deterministic, additive)."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from aria.core.brain.learning_driven_planner_config import LearningDrivenPlannerConfig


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


def _canonical_json(value: Any) -> str:
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    except Exception:  # noqa: BLE001
        return str(value)


def _fingerprint(value: Any, *, size: int = 24) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()[: max(8, int(size))]


def _clamp01(value: Any, default: float = 0.0) -> float:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return default
    if v != v or v in (float("inf"), float("-inf")):
        return default
    if v < 0.0:
        return 0.0
    if v > 1.0:
        return 1.0
    return v


class LearningSignalFusionPhase53Engine:
    """Fuses prior-phase learning signals into a single planner-consumable structure."""

    VERSION = "phase53.learning_signal_fusion.v1"
    SUMMARY_VERSION = "phase53.summary.v1"

    def __init__(self, config: LearningDrivenPlannerConfig) -> None:
        self.config = config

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
        max_list_items = int(self.config.thresholds.payload_summary_max_list_items)
        max_str_chars = int(self.config.thresholds.payload_summary_max_str_chars)
        max_bytes = int(self.config.thresholds.payload_summary_max_bytes)
        metrics = {"truncated": False, "truncated_fields": []}

        def _walk(v: Any, path: str = "root") -> Any:
            if isinstance(v, dict):
                return {str(k): _walk(v[k], f"{path}.{k}") for k in sorted(v.keys())}
            if isinstance(v, list):
                if len(v) > max_list_items:
                    metrics["truncated"] = True
                    metrics["truncated_fields"].append(path)
                return [_walk(x, f"{path}[]") for x in list(v)[: max(1, max_list_items)]]
            if isinstance(v, str):
                if len(v) > max_str_chars:
                    metrics["truncated"] = True
                    metrics["truncated_fields"].append(path)
                    return v[: max(8, max_str_chars) - 3] + "..."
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
        raw = _canonical_json(compact).encode("utf-8")
        if len(raw) > max_bytes:
            compact = {
                "summary_schema_version": compact.get("summary_schema_version"),
                "engine_version": compact.get("engine_version"),
                "enabled": compact.get("enabled"),
                "mode": compact.get("mode"),
                "config_fingerprint": compact.get("config_fingerprint"),
                "totals": compact.get("totals"),
                "decision": compact.get("decision"),
                "summary_fingerprint": compact.get("summary_fingerprint"),
            }
            metrics["truncated"] = True
            metrics["truncated_fields"].append("size_budget")
            raw = _canonical_json(compact).encode("utf-8")
        compact["summary_compaction"] = {
            "truncated": bool(metrics["truncated"]),
            "truncated_fields": sorted(set(metrics["truncated_fields"])),
            "serialized_bytes": int(len(raw)),
            "max_bytes": max_bytes,
        }
        return compact

    def fuse(
        self,
        *,
        state: dict[str, Any],
        plan: Any,  # noqa: ANN401
        world_model_advisory: dict[str, Any] | None,
        adaptive_decision: dict[str, Any] | None,
        hierarchical_planning: dict[str, Any] | None,
        planner_policy_learning: dict[str, Any] | None,
        phase52_skill_ctx: dict[str, Any] | None,
    ) -> dict[str, Any]:
        """Build verbose + compact fused learning signals for planner use."""
        memory_context = _as_dict(state.get("memory_context"))
        wm = _as_dict(world_model_advisory)
        adaptive = _as_dict(adaptive_decision)
        hier = _as_dict(hierarchical_planning)
        pll = _as_dict(planner_policy_learning)
        phase52 = _as_dict(phase52_skill_ctx)
        skill_retrieval = _as_dict(phase52.get("skill_retrieval_summary_verbose") or memory_context.get("skill_retrieval_summary_phase52"))
        skill_composition = _as_dict(phase52.get("skill_composition_summary_verbose") or memory_context.get("skill_composition_summary_phase52"))
        skill_planner = _as_dict(phase52.get("planner_phase52_summary_verbose") or memory_context.get("skill_library_phase52"))

        predicted_rows = [dict(x) for x in list(wm.get("predicted_trajectory_scores") or []) if isinstance(x, dict)]
        top_pred = predicted_rows[0] if predicted_rows else {}
        world_delta = _as_dict(wm.get("world_model_delta_summary"))
        multi_view = _as_dict(hier.get("multi_view_world_model"))
        cross_view_score = _as_dict(hier.get("cross_view_score_summary"))

        world_model_signals = {
            "predicted_success_likelihood": _clamp01(top_pred.get("semantic_success_likelihood"), default=0.0),
            "predicted_failure_risk": _clamp01(top_pred.get("failure_risk"), default=0.0),
            "trajectory_scores_count": len(predicted_rows),
            "top_trajectory_score": _clamp01(top_pred.get("score"), default=0.0),
            "prediction_confidence": _clamp01(
                multi_view.get("prediction_confidence_score", cross_view_score.get("planner_confidence_score", 0.0)),
                default=_clamp01(world_delta.get("mean_prediction_similarity"), default=0.0),
            ),
            "prediction_uncertainty": _clamp01(multi_view.get("prediction_uncertainty_score"), default=0.0),
            "cross_view_alignment_score": _clamp01(multi_view.get("cross_view_alignment_score", cross_view_score.get("planner_alignment_score", 0.0)), default=0.0),
            "world_model_transition_count": int(world_delta.get("transition_count") or 0),
            "world_model_fingerprint": str(world_delta.get("update_fingerprint") or ""),
        }

        td_update = _as_dict(pll.get("td_update"))
        exec_td_update = _as_dict(pll.get("executor_td_update"))
        policy_state = _as_dict(pll.get("policy_state"))
        adaptive_weight_overrides = _as_dict(pll.get("adaptive_weight_overrides"))
        confidence_prop = _as_dict(pll.get("confidence_propagation"))
        reward_signal = _as_dict(pll.get("reward_signal"))
        signal_quality = _as_dict(pll.get("signal_quality")) or _as_dict(pll.get("signal_quality_summary"))
        if not signal_quality:
            signal_quality = {
                "planner_feedback_confidence": confidence_prop.get("planner_feedback_confidence"),
                "executor_feedback_confidence": confidence_prop.get("executor_feedback_confidence"),
            }
        policy_learning_signals = {
            "policy_fingerprint": str(pll.get("policy_fingerprint") or ""),
            "guardrail_decision": str(td_update.get("guardrail_decision") or exec_td_update.get("guardrail_decision") or "unknown"),
            "freeze_reason": str(td_update.get("freeze_reason") or exec_td_update.get("freeze_reason") or "") or None,
            "policy_update_magnitude": _clamp01(td_update.get("delta_magnitude"), default=0.0),
            "signal_quality": _clamp01(
                signal_quality.get("planner_feedback_confidence", confidence_prop.get("planner_feedback_confidence", 0.0)),
                default=0.0,
            ),
            "reward_score": _clamp01(reward_signal.get("planner_reward_score"), default=0.0),
            "adaptive_weight_override_count": len(adaptive_weight_overrides),
            "strict_mode": bool(pll.get("strict_mode", False)),
            "policy_guardrails": {
                "safe_bias_active": bool(_as_dict(policy_state.get("guardrails")).get("safe_bias_active", False)),
                "freeze_update": bool(_as_dict(policy_state.get("guardrails")).get("freeze_update", False)),
            },
        }

        ranked_skills = [dict(x) for x in list(skill_retrieval.get("ranked_candidates") or []) if isinstance(x, dict)]
        top_skill = ranked_skills[0] if ranked_skills else {}
        skill_library_signals = {
            "selected_skill_id": str((_as_dict(skill_retrieval.get("decision")).get("selected_skill_id") or "")) or None,
            "retrieved_candidate_count": len(ranked_skills),
            "top_skill_retrieval_score": _clamp01(top_skill.get("retrieval_score"), default=0.0),
            "top_skill_confidence": _clamp01(top_skill.get("confidence"), default=0.0),
            "top_skill_admission_status": str(top_skill.get("admission_status") or ""),
            "composition_suggestion_valid": bool(skill_composition.get("composition_valid", False)),
            "composition_reason": str(skill_composition.get("reason") or "") or None,
            "registry_active_count": int((_as_dict(skill_planner.get("totals")).get("registry_active_count") or 0)),
            "registry_shadow_count": int((_as_dict(skill_planner.get("totals")).get("registry_shadow_count") or 0)),
        }

        lessons = memory_context.get("retrieved_lessons")
        lessons_list = [dict(x) for x in list(lessons or []) if isinstance(x, dict)]
        lesson_fps = []
        for row in lessons_list[:12]:
            fid = str(row.get("lesson_id") or row.get("fingerprint") or "") or _fingerprint(
                {
                    "error_signature": row.get("error_signature"),
                    "first_actions_fingerprint": row.get("first_actions_fingerprint"),
                    "lesson": str(row.get("lesson") or "")[:120],
                },
                size=16,
            )
            lesson_fps.append(fid)
        runtime_lessons_signals = {
            "retrieved_lessons_count": len(lessons_list),
            "retrieved_lessons_fingerprints": sorted(set(lesson_fps))[:12],
            "retrieved_lessons_counts": _as_dict(memory_context.get("retrieved_lessons_counts")),
            "attempt_summaries_present": bool(state.get("attempt_summaries")),
            "recurrence_marker": bool(
                any(bool((_as_dict(x).get("learning_broken_repeated_mistake"))) for x in list(state.get("attempt_summaries") or []))
            ),
        }

        summary = {
            "summary_schema_version": self.SUMMARY_VERSION,
            "engine_version": self.VERSION,
            "enabled": bool(self.config.enabled),
            "mode": str(self.config.mode),
            "diagnostics_mode": str(self.config.diagnostics_mode),
            "strict_mode": bool(self.config.strict_mode),
            "config_fingerprint": self.config.config_fingerprint(),
            "world_model_signals": world_model_signals,
            "policy_learning_signals": policy_learning_signals,
            "skill_library_signals": skill_library_signals,
            "runtime_lessons_signals": runtime_lessons_signals,
            "totals": {
                "plan_step_count": len(getattr(plan, "steps", []) or []) if hasattr(plan, "steps") else 0,
                "hierarchical_ranked_low_level_candidates": len(list(hier.get("ranked_low_level_candidates") or [])),
                "world_predicted_trajectory_count": len(predicted_rows),
            },
        }
        summary["summary_fingerprint"] = _fingerprint(summary)

        compact = self.compact_summary_for_payload(summary)
        return {
            "learning_signal_fusion_summary_verbose": summary,
            "learning_signal_fusion_summary_compact": compact,
        }

