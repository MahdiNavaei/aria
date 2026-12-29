"""Planner heuristic / policy learning engine (Phase 51, additive + deterministic)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from aria.core.brain.adaptive_planning_config import AdaptivePlanningWeights
from aria.core.brain.policy_learning_config import PolicyLearningConfig


def _as_dict(value: Any) -> dict[str, Any]:  # noqa: ANN401
    if value is None:
        return {}
    if hasattr(value, "model_dump"):
        try:
            payload = value.model_dump(mode="json")
            return payload if isinstance(payload, dict) else {}
        except Exception:
            return {}
    return dict(value) if isinstance(value, dict) else {}


def _clamp01(value: Any) -> float:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return 0.0
    if v != v or v in (float("inf"), float("-inf")):
        return 0.0
    if v < 0.0:
        return 0.0
    if v > 1.0:
        return 1.0
    return v


def _mean(values: list[float]) -> float:
    return (sum(values) / len(values)) if values else 0.0


def _fingerprint(value: Any) -> str:
    try:
        raw = json.dumps(value, sort_keys=True, ensure_ascii=False, default=str, separators=(",", ":"))
    except Exception:
        raw = str(value)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def _normalize_ratio(value: float, refs: list[float]) -> float:
    baseline = max([abs(float(x)) for x in refs if x is not None] + [1.0])
    return _clamp01(float(value) / baseline if baseline > 0 else 0.0)


class PolicyLearningEngine:
    """Deterministic planner policy learning engine."""

    VERSION = "phase51.policy_learning_engine.v1"
    SUMMARY_SCHEMA_VERSION = "phase51.2.summary.v1"

    def __init__(self, config: PolicyLearningConfig) -> None:
        """Initialize engine with validated config."""
        self.config = config

    def _effective_rollout_mode(self) -> str:
        mode = str(getattr(self.config, "rollout_mode", "disabled") or "disabled")
        if mode != "disabled":
            return mode
        # Backward-compatible interpretation for callers constructing PolicyLearningConfig directly.
        if not bool(self.config.enabled):
            return "disabled"
        legacy_mode = str(getattr(self.config, "mode", "disabled") or "disabled")
        if legacy_mode == "advisory":
            return "planner_and_executor_feedback_loop"
        if legacy_mode == "active":
            return "planner_and_executor_feedback_loop"
        return "disabled"

    def _rollout_allows_planner_learning(self) -> bool:
        return bool(self.config.enabled) and self._effective_rollout_mode() in {
            "advisory_only",
            "planner_weight_override_only",
            "planner_and_executor_feedback_loop",
        }

    def _rollout_allows_planner_weight_overrides(self) -> bool:
        return bool(self.config.enabled) and self._effective_rollout_mode() in {
            "planner_weight_override_only",
            "planner_and_executor_feedback_loop",
        }

    def _rollout_allows_executor_feedback_loop(self) -> bool:
        return bool(self.config.enabled) and self._effective_rollout_mode() == "planner_and_executor_feedback_loop"

    def _base_disabled_summary(self, *, reason: str) -> dict[str, Any]:
        return {
            "summary_schema_version": self.SUMMARY_SCHEMA_VERSION,
            "engine_version": self.VERSION,
            "enabled": False,
            "mode": self.config.mode,
            "rollout_mode": self._effective_rollout_mode(),
            "diagnostics_mode": self.config.diagnostics_mode,
            "strict_mode": bool(self.config.strict_mode),
            "config_fingerprint": self.config.config_fingerprint(),
            "policy_state": self._default_policy_state(),
            "adaptive_weight_overrides": None,
            "teacher_feedback_summary": {"enabled": False},
            "qlora_feedback_summary": {"enabled": False},
            "runtime_feedback_summary": {"enabled": False},
            "simulation_feedback_summary": {"enabled": False},
            "signal_quality_summary": {},
            "signal_conflict_diagnostics": {"conflict_detected": False},
            "confidence_propagation": {"planner_feedback_confidence": 0.0},
            "confidence_aggregation_trace": {"components": [], "final_confidence": 0.0},
            "reward_signal": {},
            "reward_shaping_trace": {"components": [], "final_reward_score": 0.0},
            "td_update": {"update_applied": False, "guardrail_decision": "disabled", "freeze_reason": reason},
            "update_applied": False,
            "reason": reason,
            "summary_views": {"compact": None, "verbose": None},
        }

    def _finalize_summary_views(self, summary: dict[str, Any]) -> dict[str, Any]:
        verbose = self._redact_and_truncate_summary(
            summary,
            mode="verbose",
            max_bytes=int(self.config.thresholds.payload_summary_max_bytes) * 4,
            max_list_items=max(8, int(self.config.thresholds.payload_summary_max_list_items) * 4),
            max_str_chars=max(256, int(self.config.thresholds.payload_summary_max_str_chars) * 4),
        )
        compact = self._redact_and_truncate_summary(
            summary,
            mode="compact",
            max_bytes=int(self.config.thresholds.payload_summary_max_bytes),
            max_list_items=int(self.config.thresholds.payload_summary_max_list_items),
            max_str_chars=int(self.config.thresholds.payload_summary_max_str_chars),
        )
        return {"compact": compact, "verbose": verbose}

    def compact_summary_for_payload(self, summary: dict[str, Any] | None) -> dict[str, Any] | None:
        if not isinstance(summary, dict):
            return None
        views = summary.get("summary_views")
        if isinstance(views, dict) and isinstance(views.get("compact"), dict):
            return dict(views.get("compact") or {})
        return self._redact_and_truncate_summary(
            dict(summary),
            mode="compact",
            max_bytes=int(self.config.thresholds.payload_summary_max_bytes),
            max_list_items=int(self.config.thresholds.payload_summary_max_list_items),
            max_str_chars=int(self.config.thresholds.payload_summary_max_str_chars),
        )

    def _ensure_summary_metadata(self, summary: dict[str, Any]) -> dict[str, Any]:
        out = dict(summary)
        out["summary_schema_version"] = self.SUMMARY_SCHEMA_VERSION
        out["engine_version"] = self.VERSION
        out["mode"] = str(self.config.mode)
        out["rollout_mode"] = str(self._effective_rollout_mode())
        out["diagnostics_mode"] = str(self.config.diagnostics_mode)
        out["strict_mode"] = bool(self.config.strict_mode)
        out["config_fingerprint"] = self.config.config_fingerprint()
        return out

    @staticmethod
    def _disabled_source_summary(source_name: str) -> dict[str, Any]:
        return {
            "enabled": False,
            "source": "disabled",
            "source_name": source_name,
            "signal_score": 0.5,
            "reward_score": 0.5,
            "confidence": 0.0,
            "quality_summary": {
                "source_name": source_name,
                "source_enabled": False,
                "source_available": False,
                "source_valid": False,
                "records_seen": 0,
                "records_accepted": 0,
                "records_rejected": 0,
                "rejection_reasons": ["source_disabled"],
            },
        }

    @staticmethod
    def _disabled_quality_summary(source_name: str, *, source_enabled: bool) -> dict[str, Any]:
        return {
            "source_name": source_name,
            "source_enabled": bool(source_enabled),
            "source_available": False,
            "source_valid": False,
            "records_seen": 0,
            "records_accepted": 0,
            "records_rejected": 0,
            "rejection_reasons": (["source_disabled"] if not source_enabled else ["not_provided"]),
        }

    def _extract_quality_summary(self, source_summary: dict[str, Any] | None) -> dict[str, Any]:
        if not isinstance(source_summary, dict):
            return self._disabled_quality_summary("unknown", source_enabled=False)
        q = source_summary.get("quality_summary")
        if isinstance(q, dict):
            return dict(q)
        records_seen = int(source_summary.get("item_count") or source_summary.get("run_count") or source_summary.get("sample_count") or 0)
        accepted = records_seen
        return {
            "source_name": str(source_summary.get("source_name") or source_summary.get("source") or "unknown"),
            "source_enabled": bool(source_summary.get("enabled", True)),
            "source_available": bool(records_seen > 0),
            "source_valid": bool(records_seen > 0),
            "records_seen": records_seen,
            "records_accepted": accepted,
            "records_rejected": max(0, records_seen - accepted),
            "rejection_reasons": [],
        }

    def _compute_signal_conflict_diagnostics(
        self,
        *,
        source_scores: dict[str, Any],
        source_confidences: dict[str, Any],
    ) -> dict[str, Any]:
        accepted: list[tuple[str, float, float]] = []
        rejected: dict[str, str] = {}
        for name, raw_score in dict(source_scores or {}).items():
            if raw_score is None:
                rejected[str(name)] = "missing_score"
                continue
            try:
                score = float(raw_score)
            except (TypeError, ValueError):
                rejected[str(name)] = "invalid_score"
                continue
            conf = _clamp01((dict(source_confidences or {}).get(name)))
            accepted.append((str(name), _clamp01(score), conf))
        if not accepted:
            return {
                "conflict_detected": False,
                "conflict_strength": 0.0,
                "high_confidence_conflict": False,
                "conflicting_sources": [],
                "accepted_sources": [],
                "rejected_sources": rejected,
            }
        scores = [s for _, s, _ in accepted]
        spread = max(scores) - min(scores)
        high_conf_sources = [
            {"source": n, "score": round(s, 6), "confidence": round(c, 6)}
            for n, s, c in accepted
            if c >= float(self.config.thresholds.high_confidence_signal_threshold)
        ]
        conflict_detected = spread >= float(self.config.thresholds.signal_conflict_threshold)
        high_conflict = conflict_detected and len(high_conf_sources) >= 2
        return {
            "conflict_detected": bool(conflict_detected),
            "conflict_strength": round(_clamp01(spread), 6),
            "high_confidence_conflict": bool(high_conflict),
            "conflicting_sources": high_conf_sources if high_conflict else [],
            "accepted_sources": [
                {"source": n, "score": round(s, 6), "confidence": round(c, 6)}
                for n, s, c in accepted
            ],
            "rejected_sources": rejected,
            "conflict_threshold": float(self.config.thresholds.signal_conflict_threshold),
        }

    @staticmethod
    def _build_confidence_trace(inputs: list[tuple[str, float]], final_confidence: float) -> dict[str, Any]:
        return {
            "components": [
                {"source": str(name), "confidence": round(_clamp01(value), 6)}
                for name, value in inputs
            ],
            "aggregation": "mean_clamped",
            "final_confidence": round(_clamp01(final_confidence), 6),
        }

    @staticmethod
    def _build_reward_trace(inputs: list[tuple[str, Any, float]], final_reward: float, *, stage: str) -> dict[str, Any]:
        components: list[dict[str, Any]] = []
        for name, score, weight in inputs:
            if score is None:
                components.append({"source": str(name), "score": None, "weight": round(_clamp01(weight), 6), "contribution": 0.0})
                continue
            s = _clamp01(score)
            w = _clamp01(weight)
            components.append(
                {
                    "source": str(name),
                    "score": round(s, 6),
                    "weight": round(w, 6),
                    "contribution": round(s * w, 6),
                }
            )
        return {
            "stage": stage,
            "components": components,
            "aggregation": "weighted_mean_clamped",
            "final_reward_score": round(_clamp01(final_reward), 6),
        }

    def _redact_and_truncate_summary(
        self,
        summary: dict[str, Any],
        *,
        mode: str,
        max_bytes: int,
        max_list_items: int,
        max_str_chars: int,
    ) -> dict[str, Any]:
        payload = _as_dict(summary)
        if not payload:
            return {}

        core = {
            "summary_schema_version": payload.get("summary_schema_version"),
            "engine_version": payload.get("engine_version"),
            "enabled": payload.get("enabled"),
            "mode": payload.get("mode"),
            "rollout_mode": payload.get("rollout_mode"),
            "diagnostics_mode": payload.get("diagnostics_mode"),
            "strict_mode": payload.get("strict_mode"),
            "config_fingerprint": payload.get("config_fingerprint"),
            "policy_fingerprint": payload.get("policy_fingerprint"),
            "update_applied": payload.get("update_applied"),
            "policy_state": {
                "version": (((payload.get("policy_state") or {}) if isinstance(payload.get("policy_state"), dict) else {}).get("version")),
                "update_count": (((payload.get("policy_state") or {}) if isinstance(payload.get("policy_state"), dict) else {}).get("update_count")),
                "guardrails": (((payload.get("policy_state") or {}) if isinstance(payload.get("policy_state"), dict) else {}).get("guardrails")),
                "adaptive_weight_overrides": (
                    ((payload.get("policy_state") or {}) if isinstance(payload.get("policy_state"), dict) else {}).get("adaptive_weight_overrides")
                ),
            },
            "adaptive_weight_overrides": payload.get("adaptive_weight_overrides"),
            "reward_signal": payload.get("reward_signal"),
            "confidence_propagation": payload.get("confidence_propagation"),
            "td_update": payload.get("td_update"),
            "executor_td_update": payload.get("executor_td_update"),
            "signal_conflict_diagnostics": payload.get("signal_conflict_diagnostics"),
            "signal_quality_summary": payload.get("signal_quality_summary"),
            "policy_recommendation": payload.get("policy_recommendation"),
        }
        if mode == "verbose":
            core["teacher_feedback_summary"] = payload.get("teacher_feedback_summary")
            core["qlora_feedback_summary"] = payload.get("qlora_feedback_summary")
            core["runtime_feedback_summary"] = payload.get("runtime_feedback_summary")
            core["simulation_feedback_summary"] = payload.get("simulation_feedback_summary")
            core["confidence_aggregation_trace"] = payload.get("confidence_aggregation_trace")
            core["reward_shaping_trace"] = payload.get("reward_shaping_trace")
            core["policy_ranked_paths"] = payload.get("policy_ranked_paths")
            core["policy_score_logs"] = payload.get("policy_score_logs")
            core["world_model_feedback_loop"] = payload.get("world_model_feedback_loop")
        else:
            # compact mode keeps only short slices of large arrays.
            core["policy_ranked_paths"] = payload.get("policy_ranked_paths")
            core["policy_score_logs"] = payload.get("policy_score_logs")

        metrics = {
            "mode": mode,
            "truncated": False,
            "truncated_fields": [],
            "max_bytes": int(max_bytes),
            "max_list_items": int(max_list_items),
            "max_str_chars": int(max_str_chars),
        }
        sanitized = self._truncate_json_like(core, metrics=metrics, max_list_items=max_list_items, max_str_chars=max_str_chars)
        sanitized["summary_compaction"] = metrics
        raw = json.dumps(sanitized, ensure_ascii=False, sort_keys=True, default=str, separators=(",", ":")).encode("utf-8")
        if len(raw) > max_bytes:
            metrics["truncated"] = True
            metrics["truncated_fields"].append("size_budget")
            trimmed = dict(sanitized)
            # drop heavier verbose sections first in deterministic order
            for key in [
                "policy_score_logs",
                "policy_ranked_paths",
                "reward_shaping_trace",
                "confidence_aggregation_trace",
                "teacher_feedback_summary",
                "qlora_feedback_summary",
                "runtime_feedback_summary",
                "simulation_feedback_summary",
                "signal_quality_summary",
            ]:
                if key in trimmed:
                    trimmed.pop(key, None)
                    tmp = json.dumps(trimmed, ensure_ascii=False, sort_keys=True, default=str, separators=(",", ":")).encode("utf-8")
                    if len(tmp) <= max_bytes:
                        break
            trimmed["summary_compaction"] = metrics
            sanitized = trimmed
            raw = json.dumps(sanitized, ensure_ascii=False, sort_keys=True, default=str, separators=(",", ":")).encode("utf-8")
        truncated_fields = [str(x) for x in list(metrics.get("truncated_fields") or [])]
        seen: set[str] = set()
        deduped: list[str] = []
        for item in truncated_fields:
            if item in seen:
                continue
            seen.add(item)
            deduped.append(item)
        tf_cap = max(1, int(max_list_items))
        if len(deduped) > tf_cap:
            metrics["truncated"] = True
            overflow = len(deduped) - tf_cap
            deduped = deduped[:tf_cap] + [f"...(+{overflow} more)"]
        metrics["truncated_fields"] = deduped

        def _serialize_current() -> bytes:
            return json.dumps(sanitized, ensure_ascii=False, sort_keys=True, default=str, separators=(",", ":")).encode("utf-8")

        # Fingerprint excludes compaction metrics to avoid self-referential churn.
        metrics["fingerprint"] = _fingerprint(
            {
                "mode": mode,
                "summary_core": {k: v for k, v in sanitized.items() if k != "summary_compaction"},
            }
        )
        metrics["serialized_bytes"] = 0
        for _ in range(4):
            raw = _serialize_current()
            size_now = len(raw)
            if metrics.get("serialized_bytes") == size_now:
                break
            metrics["serialized_bytes"] = size_now

        if len(raw) > max_bytes:
            metrics["truncated"] = True
            if "size_budget_hard_cap" not in metrics["truncated_fields"]:
                metrics["truncated_fields"] = list(metrics["truncated_fields"]) + ["size_budget_hard_cap"]
            for key in [
                "policy_score_logs",
                "policy_ranked_paths",
                "reward_shaping_trace",
                "confidence_aggregation_trace",
                "signal_quality_summary",
                "teacher_feedback_summary",
                "qlora_feedback_summary",
                "runtime_feedback_summary",
                "simulation_feedback_summary",
                "policy_recommendation",
            ]:
                if key in sanitized:
                    sanitized.pop(key, None)
                    raw = _serialize_current()
                    metrics["serialized_bytes"] = len(raw)
                    if len(raw) <= max_bytes:
                        break
            if len(raw) > max_bytes:
                # Final fallback: keep essential summary and slim compaction metadata only.
                essential = {
                    "summary_schema_version": sanitized.get("summary_schema_version"),
                    "engine_version": sanitized.get("engine_version"),
                    "enabled": sanitized.get("enabled"),
                    "mode": sanitized.get("mode"),
                    "rollout_mode": sanitized.get("rollout_mode"),
                    "diagnostics_mode": sanitized.get("diagnostics_mode"),
                    "strict_mode": sanitized.get("strict_mode"),
                    "config_fingerprint": sanitized.get("config_fingerprint"),
                    "policy_fingerprint": sanitized.get("policy_fingerprint"),
                    "update_applied": sanitized.get("update_applied"),
                    "td_update": sanitized.get("td_update"),
                    "executor_td_update": sanitized.get("executor_td_update"),
                }
                slim_metrics = {
                    "mode": mode,
                    "truncated": True,
                    "truncated_fields": ["size_budget_hard_cap"],
                    "max_bytes": int(max_bytes),
                    "serialized_bytes": 0,
                    "fingerprint": metrics.get("fingerprint"),
                }
                essential["summary_compaction"] = slim_metrics
                sanitized = essential
                raw = json.dumps(sanitized, ensure_ascii=False, sort_keys=True, default=str, separators=(",", ":")).encode("utf-8")
                slim_metrics["serialized_bytes"] = len(raw)
                raw = json.dumps(sanitized, ensure_ascii=False, sort_keys=True, default=str, separators=(",", ":")).encode("utf-8")
                if len(raw) > max_bytes:
                    # Extremely defensive final trim.
                    sanitized = {
                        "summary_schema_version": essential.get("summary_schema_version"),
                        "policy_fingerprint": essential.get("policy_fingerprint"),
                        "summary_compaction": {
                            "mode": mode,
                            "truncated": True,
                            "truncated_fields": ["size_budget_hard_cap"],
                            "max_bytes": int(max_bytes),
                            "serialized_bytes": 0,
                            "fingerprint": metrics.get("fingerprint"),
                        },
                    }
                    raw = json.dumps(sanitized, ensure_ascii=False, sort_keys=True, default=str, separators=(",", ":")).encode("utf-8")
                    sanitized["summary_compaction"]["serialized_bytes"] = len(raw)
        return sanitized

    def _truncate_json_like(
        self,
        value: Any,  # noqa: ANN401
        *,
        metrics: dict[str, Any],
        max_list_items: int,
        max_str_chars: int,
        path: str = "root",
    ) -> Any:  # noqa: ANN401
        if isinstance(value, dict):
            out: dict[str, Any] = {}
            for k in sorted(value.keys()):
                out[str(k)] = self._truncate_json_like(
                    value[k],
                    metrics=metrics,
                    max_list_items=max_list_items,
                    max_str_chars=max_str_chars,
                    path=f"{path}.{k}",
                )
            return out
        if isinstance(value, list):
            items = list(value)
            if len(items) > max_list_items:
                metrics["truncated"] = True
                metrics["truncated_fields"].append(path)
                items = items[:max_list_items]
            return [
                self._truncate_json_like(
                    x,
                    metrics=metrics,
                    max_list_items=max_list_items,
                    max_str_chars=max_str_chars,
                    path=f"{path}[]",
                )
                for x in items
            ]
        if isinstance(value, str):
            if len(value) > max_str_chars:
                metrics["truncated"] = True
                metrics["truncated_fields"].append(path)
                return value[: max_str_chars - 3] + "..."
            return value
        if isinstance(value, (int, bool)) or value is None:
            return value
        if isinstance(value, float):
            if value != value or value in (float("inf"), float("-inf")):
                metrics["truncated"] = True
                metrics["truncated_fields"].append(path)
                return None
            return round(value, 6)
        return str(value)

    def prepare_preplan_context(
        self,
        *,
        state: dict[str, Any],
        retrieved_lessons: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Prepare policy state + weight overrides before planner ranking executes."""
        if not self._rollout_allows_planner_learning():
            return self._base_disabled_summary(reason="planner_policy_learning_disabled")

        memory_context = state.get("memory_context") if isinstance(state, dict) else {}
        prior_summary = memory_context.get("planner_policy_learning") if isinstance(memory_context, dict) else None
        prior_state = (prior_summary or {}).get("policy_state") if isinstance(prior_summary, dict) else None
        policy_state = self._coerce_policy_state(prior_state)

        teacher_summary = (
            self._collect_teacher_feedback_signals(state=state, retrieved_lessons=retrieved_lessons)
            if self.config.sources.teacher_feedback
            else self._disabled_source_summary("teacher_feedback")
        )
        qlora_summary = (
            self._collect_qlora_feedback_signals(state=state)
            if self.config.sources.qlora_feedback
            else self._disabled_source_summary("qlora_feedback")
        )
        runtime_summary = (
            self._collect_recent_runtime_feedback(state=state)
            if self.config.sources.runtime_outcomes
            else self._disabled_source_summary("runtime_outcomes")
        )

        signal_quality_summary = {
            "teacher_feedback": self._extract_quality_summary(teacher_summary),
            "qlora_feedback": self._extract_quality_summary(qlora_summary),
            "runtime_outcomes": self._extract_quality_summary(runtime_summary),
            "simulation_feedback": self._disabled_quality_summary(
                "simulation_feedback",
                source_enabled=bool(self.config.sources.simulation_feedback),
            ),
        }
        confidence_inputs = [
            ("teacher_feedback", float((teacher_summary or {}).get("confidence") or 0.0)),
            ("qlora_feedback", float((qlora_summary or {}).get("confidence") or 0.0)),
            ("runtime_outcomes", float((runtime_summary or {}).get("confidence") or 0.0)),
        ]
        planner_feedback_confidence = self._aggregate_confidence(
            [v for _, v in confidence_inputs]
        )
        reward_inputs = [
            ("teacher_feedback", (teacher_summary or {}).get("signal_score"), float((teacher_summary or {}).get("confidence") or 0.0)),
            ("qlora_feedback", (qlora_summary or {}).get("signal_score"), float((qlora_summary or {}).get("confidence") or 0.0)),
            ("runtime_outcomes", (runtime_summary or {}).get("reward_score"), float((runtime_summary or {}).get("confidence") or 0.0)),
        ]
        reward_score = self._aggregate_weighted_scores(
            [(score, weight) for _, score, weight in reward_inputs],
            fallback=0.5,
        )
        divergence_risk = _clamp01(float((runtime_summary or {}).get("divergence_risk") or 0.0))
        conflict = self._compute_signal_conflict_diagnostics(
            source_scores={
                "teacher_feedback": (teacher_summary or {}).get("signal_score"),
                "qlora_feedback": (qlora_summary or {}).get("signal_score"),
                "runtime_outcomes": (runtime_summary or {}).get("reward_score"),
            },
            source_confidences={
                "teacher_feedback": (teacher_summary or {}).get("confidence"),
                "qlora_feedback": (qlora_summary or {}).get("confidence"),
                "runtime_outcomes": (runtime_summary or {}).get("confidence"),
            },
        )
        updated_state, td_diag = self._update_policy_weights(
            policy_state=policy_state,
            reward_score=reward_score,
            feedback_confidence=planner_feedback_confidence,
            divergence_risk=divergence_risk,
            simulation_context=None,
            teacher_summary=teacher_summary,
            qlora_summary=qlora_summary,
            runtime_summary=runtime_summary,
            signal_conflict_diagnostics=conflict,
            update_stage="preplan",
        )
        if not self._rollout_allows_planner_weight_overrides():
            updated_state = self._coerce_policy_state(policy_state)
            td_diag = {
                **dict(td_diag or {}),
                "update_applied": False,
                "guardrail_decision": "rollout_mode_no_planner_weight_override",
                "freeze_reason": "rollout_mode_no_planner_weight_override",
            }

        out = {
            "enabled": True,
            "policy_state": updated_state,
            "adaptive_weight_overrides": (
                dict(updated_state.get("adaptive_weight_overrides") or {})
                if self._rollout_allows_planner_weight_overrides()
                else None
            ),
            "teacher_feedback_summary": teacher_summary,
            "qlora_feedback_summary": qlora_summary,
            "runtime_feedback_summary": runtime_summary,
            "confidence_propagation": {"planner_feedback_confidence": round(planner_feedback_confidence, 6)},
            "confidence_aggregation_trace": self._build_confidence_trace(confidence_inputs, planner_feedback_confidence),
            "reward_signal": {"preplan_reward_score": round(reward_score, 6)},
            "reward_shaping_trace": self._build_reward_trace(reward_inputs, reward_score, stage="preplan"),
            "signal_quality_summary": signal_quality_summary,
            "signal_conflict_diagnostics": conflict,
            "td_update": td_diag,
            "update_applied": bool(td_diag.get("update_applied")),
        }
        out = self._ensure_summary_metadata(out)
        out["summary_views"] = self._finalize_summary_views(out)
        return out

    def finalize_planner_cycle(
        self,
        *,
        state: dict[str, Any],
        plan: Any,  # noqa: ANN401
        world_model_advisory: dict[str, Any] | None,
        adaptive_decision: dict[str, Any] | None,
        hierarchical_planning: dict[str, Any] | None,
        preplan_context: dict[str, Any] | None,
    ) -> dict[str, Any]:
        """Update policy state from planner simulation outputs and return diagnostics."""
        pre = dict(preplan_context or {})
        if not bool(pre.get("enabled")):
            return pre if pre else self._base_disabled_summary(reason="planner_policy_learning_disabled")

        policy_state = self._coerce_policy_state((pre or {}).get("policy_state"))
        simulation_summary = self._collect_simulation_feedback_signals(
            world_model_advisory=world_model_advisory,
            adaptive_decision=adaptive_decision,
            hierarchical_planning=hierarchical_planning,
        )
        signal_quality_summary = dict(pre.get("signal_quality_summary") or {})
        signal_quality_summary["simulation_feedback"] = self._extract_quality_summary(simulation_summary)
        confidence_inputs = [
            ("preplan_feedback", float(((pre.get("confidence_propagation") or {}).get("planner_feedback_confidence") or 0.0))),
            ("simulation_prediction_confidence", float((simulation_summary or {}).get("prediction_confidence_score") or 0.0)),
            ("world_model_similarity", float((simulation_summary or {}).get("world_model_similarity") or 0.0)),
        ]
        planner_feedback_confidence = self._aggregate_confidence(
            [v for _, v in confidence_inputs]
        )
        reward_inputs = [
            ("preplan_reward", (pre.get("reward_signal") or {}).get("preplan_reward_score"), 0.4),
            ("simulation_feedback", (simulation_summary or {}).get("simulation_reward_score"), 0.6),
        ]
        reward_score = self._aggregate_weighted_scores(
            [((pre.get("reward_signal") or {}).get("preplan_reward_score"), 0.4), ((simulation_summary or {}).get("simulation_reward_score"), 0.6)],
            fallback=0.5,
        )
        divergence_risk = _clamp01(float((simulation_summary or {}).get("divergence_risk") or 0.0))
        conflict = self._compute_signal_conflict_diagnostics(
            source_scores={
                "teacher_feedback": ((pre.get("teacher_feedback_summary") or {}).get("signal_score") if isinstance(pre.get("teacher_feedback_summary"), dict) else None),
                "qlora_feedback": ((pre.get("qlora_feedback_summary") or {}).get("signal_score") if isinstance(pre.get("qlora_feedback_summary"), dict) else None),
                "runtime_outcomes": ((pre.get("runtime_feedback_summary") or {}).get("reward_score") if isinstance(pre.get("runtime_feedback_summary"), dict) else None),
                "simulation_feedback": (simulation_summary or {}).get("simulation_reward_score"),
            },
            source_confidences={
                "teacher_feedback": ((pre.get("teacher_feedback_summary") or {}).get("confidence") if isinstance(pre.get("teacher_feedback_summary"), dict) else None),
                "qlora_feedback": ((pre.get("qlora_feedback_summary") or {}).get("confidence") if isinstance(pre.get("qlora_feedback_summary"), dict) else None),
                "runtime_outcomes": ((pre.get("runtime_feedback_summary") or {}).get("confidence") if isinstance(pre.get("runtime_feedback_summary"), dict) else None),
                "simulation_feedback": (simulation_summary or {}).get("prediction_confidence_score"),
            },
        )
        updated_state, td_diag = self._update_policy_weights(
            policy_state=policy_state,
            reward_score=reward_score,
            feedback_confidence=planner_feedback_confidence,
            divergence_risk=divergence_risk,
            simulation_context=simulation_summary,
            teacher_summary=(pre.get("teacher_feedback_summary") if isinstance(pre.get("teacher_feedback_summary"), dict) else {}),
            qlora_summary=(pre.get("qlora_feedback_summary") if isinstance(pre.get("qlora_feedback_summary"), dict) else {}),
            runtime_summary=(pre.get("runtime_feedback_summary") if isinstance(pre.get("runtime_feedback_summary"), dict) else {}),
            signal_conflict_diagnostics=conflict,
            update_stage="planner_cycle",
        )
        policy_rankings = self._rank_planner_candidates_with_learned_policy(
            adaptive_decision=adaptive_decision,
            hierarchical_planning=hierarchical_planning,
            policy_state=updated_state,
        )

        out = {
            "enabled": True,
            "policy_state": updated_state,
            "adaptive_weight_overrides": (
                dict(updated_state.get("adaptive_weight_overrides") or {})
                if self._rollout_allows_planner_weight_overrides()
                else None
            ),
            "teacher_feedback_summary": pre.get("teacher_feedback_summary"),
            "qlora_feedback_summary": pre.get("qlora_feedback_summary"),
            "runtime_feedback_summary": pre.get("runtime_feedback_summary"),
            "simulation_feedback_summary": simulation_summary,
            "signal_quality_summary": signal_quality_summary,
            "signal_conflict_diagnostics": conflict,
            "confidence_propagation": {
                "preplan_feedback_confidence": round(float(((pre.get("confidence_propagation") or {}).get("planner_feedback_confidence") or 0.0)), 6),
                "planner_feedback_confidence": round(planner_feedback_confidence, 6),
                "prediction_confidence_score": round(float((simulation_summary or {}).get("prediction_confidence_score") or 0.0), 6),
            },
            "confidence_aggregation_trace": self._build_confidence_trace(confidence_inputs, planner_feedback_confidence),
            "reward_signal": {
                "preplan_reward_score": round(float(((pre.get("reward_signal") or {}).get("preplan_reward_score") or 0.0)), 6),
                "planner_reward_score": round(reward_score, 6),
            },
            "reward_shaping_trace": self._build_reward_trace(reward_inputs, reward_score, stage="planner_cycle"),
            "td_update": td_diag,
            "policy_ranked_paths": policy_rankings.get("ranked_paths"),
            "policy_score_logs": policy_rankings.get("score_logs"),
            "policy_recommendation": policy_rankings.get("recommendation"),
            "world_model_feedback_loop": {
                "world_model_advisory_present": isinstance(world_model_advisory, dict),
                "adaptive_decision_present": isinstance(adaptive_decision, dict),
                "hierarchical_planning_present": isinstance(hierarchical_planning, dict),
            },
            "planner_goal": getattr(plan, "goal", None) if hasattr(plan, "goal") else None,
        }
        out = self._ensure_summary_metadata(out)
        out["policy_fingerprint"] = _fingerprint({k: v for k, v in out.items() if k != "policy_fingerprint"})
        out["summary_views"] = self._finalize_summary_views(out)
        return out

    def _collect_teacher_feedback_signals(
        self,
        *,
        state: dict[str, Any],
        retrieved_lessons: list[dict[str, Any]] | None,
    ) -> dict[str, Any]:
        raw_lessons = list(retrieved_lessons or [])
        lessons = [dict(x) for x in raw_lessons if isinstance(x, dict)]
        rejected_reasons: dict[str, int] = {}
        if len(raw_lessons) > len(lessons):
            rejected_reasons["non_dict_retrieved_lesson"] = len(raw_lessons) - len(lessons)
        memory_context = state.get("memory_context") if isinstance(state, dict) else {}
        inline_feedback = (memory_context or {}).get("teacher_feedback") if isinstance(memory_context, dict) else None
        if isinstance(inline_feedback, list):
            before = len(lessons)
            lessons.extend(dict(x) for x in inline_feedback if isinstance(x, dict))
            if len(inline_feedback) > (len(lessons) - before):
                rejected_reasons["non_dict_inline_feedback"] = rejected_reasons.get("non_dict_inline_feedback", 0) + (
                    len(inline_feedback) - (len(lessons) - before)
                )
        file_items, file_quality = self._read_recent_teacher_feedback_file(state)
        items = lessons[: self.config.max_teacher_feedback_items] + file_items[: self.config.max_teacher_feedback_items]
        if not items:
            return {
                "enabled": True,
                "source_name": "teacher_feedback",
                "item_count": 0,
                "signal_score": 0.5,
                "confidence": 0.0,
                "positive_count": 0,
                "negative_count": 0,
                "decision_counts": {},
                "source": "none",
                "quality_summary": self._disabled_quality_summary("teacher_feedback", source_enabled=True),
            }

        scores: list[float] = []
        confidences: list[float] = []
        positive = 0
        negative = 0
        decisions: dict[str, int] = {}
        accepted_count = 0
        for row in items:
            if not isinstance(row, dict):
                rejected_reasons["non_dict_item"] = rejected_reasons.get("non_dict_item", 0) + 1
                continue
            decision = str(
                row.get("decision")
                or row.get("teacher_action")
                or ((row.get("feedback") or {}).get("decision") if isinstance(row.get("feedback"), dict) else "")
                or ""
            ).strip().lower()
            if decision:
                decisions[decision] = decisions.get(decision, 0) + 1
            learning_weight = row.get("learning_weight")
            if learning_weight is None and isinstance(row.get("feedback"), dict):
                learning_weight = (row.get("feedback") or {}).get("learning_weight")
            raw_conf = row.get("confidence")
            if raw_conf is None and isinstance(row.get("feedback"), dict):
                raw_conf = (row.get("feedback") or {}).get("confidence")
            if raw_conf is not None and not isinstance(raw_conf, (int, float, str)):
                rejected_reasons["invalid_confidence_type"] = rejected_reasons.get("invalid_confidence_type", 0) + 1
            confidence = _clamp01(raw_conf if raw_conf is not None else 0.5)
            base = self._teacher_decision_to_score(decision)
            if learning_weight is not None:
                try:
                    base = _clamp01((base + float(learning_weight)) / 2.0)
                except (TypeError, ValueError):
                    pass
            scores.append(base)
            confidences.append(confidence)
            if base >= 0.55:
                positive += 1
            elif base <= 0.45:
                negative += 1
            accepted_count += 1

        signal_score = self._aggregate_weighted_scores([(s, c) for s, c in zip(scores, confidences, strict=False)], fallback=0.5)
        confidence = self._aggregate_confidence(confidences)
        quality_summary = {
            "source_name": "teacher_feedback",
            "source_enabled": True,
            "source_available": bool(file_quality.get("source_available")) or bool(lessons),
            "source_valid": bool(accepted_count > 0),
            "records_seen": int(len(raw_lessons) + (len(inline_feedback) if isinstance(inline_feedback, list) else 0) + int(file_quality.get("records_seen") or 0)),
            "records_accepted": int(accepted_count),
            "records_rejected": int(sum(int(v) for v in rejected_reasons.values()) + int(file_quality.get("records_rejected") or 0)),
            "rejection_reasons": sorted(
                list(rejected_reasons.keys()) + list(file_quality.get("rejection_reasons") or [])
            ),
        }
        return {
            "enabled": True,
            "source_name": "teacher_feedback",
            "item_count": len(items),
            "signal_score": round(signal_score, 6),
            "confidence": round(confidence, 6),
            "positive_count": positive,
            "negative_count": negative,
            "decision_counts": dict(sorted(decisions.items())),
            "source": "memory+file" if file_items and lessons else ("file" if file_items else "memory"),
            "sample_feedback_ids": [str(x.get("feedback_id") or x.get("id") or "") for x in items[:3]],
            "quality_summary": quality_summary,
        }

    def _collect_qlora_feedback_signals(self, *, state: dict[str, Any]) -> dict[str, Any]:
        items, qlora_quality = self._read_qlora_runs(state)
        if not items:
            return {
                "enabled": True,
                "source_name": "qlora_feedback",
                "run_count": 0,
                "signal_score": 0.5,
                "confidence": 0.0,
                "status_counts": {},
                "source": "none",
                "quality_summary": self._disabled_quality_summary("qlora_feedback", source_enabled=True),
            }
        status_counts: dict[str, int] = {}
        scores: list[float] = []
        confidences: list[float] = []
        accepted_count = 0
        rejected_reasons: dict[str, int] = {}
        for row in items[: self.config.max_qlora_runs]:
            if not isinstance(row, dict):
                rejected_reasons["non_dict_run"] = rejected_reasons.get("non_dict_run", 0) + 1
                continue
            status = str(row.get("status") or row.get("state") or "unknown").strip().lower()
            status_counts[status] = status_counts.get(status, 0) + 1
            eval_score = row.get("eval_score")
            if eval_score is None:
                eval_score = row.get("quality_score")
            if eval_score is None and isinstance(row.get("metrics"), dict):
                eval_score = (row.get("metrics") or {}).get("eval_score")
            base = self._qlora_status_to_score(status)
            if eval_score is not None:
                try:
                    base = _clamp01((base + float(eval_score)) / 2.0)
                except (TypeError, ValueError):
                    rejected_reasons["invalid_eval_score"] = rejected_reasons.get("invalid_eval_score", 0) + 1
            conf = 0.75 if status in {"promoted", "succeeded", "completed", "evaluated"} else 0.55
            if status in {"failed", "rejected", "aborted"}:
                conf = 0.8
            scores.append(base)
            confidences.append(conf)
            accepted_count += 1
        signal_score = self._aggregate_weighted_scores([(s, c) for s, c in zip(scores, confidences, strict=False)], fallback=0.5)
        confidence = self._aggregate_confidence(confidences)
        quality_summary = {
            "source_name": "qlora_feedback",
            "source_enabled": True,
            "source_available": bool(qlora_quality.get("source_available")) or bool(items),
            "source_valid": bool(accepted_count > 0),
            "records_seen": int(qlora_quality.get("records_seen") or len(items)),
            "records_accepted": int(accepted_count),
            "records_rejected": int(sum(int(v) for v in rejected_reasons.values()) + int(qlora_quality.get("records_rejected") or 0)),
            "rejection_reasons": sorted(list(rejected_reasons.keys()) + list(qlora_quality.get("rejection_reasons") or [])),
        }
        return {
            "enabled": True,
            "source_name": "qlora_feedback",
            "run_count": min(len(items), int(self.config.max_qlora_runs)),
            "signal_score": round(signal_score, 6),
            "confidence": round(confidence, 6),
            "status_counts": dict(sorted(status_counts.items())),
            "latest_run_ids": [str(x.get("run_id") or x.get("id") or "") for x in items[:3]],
            "source": "file",
            "quality_summary": quality_summary,
        }

    def _collect_recent_runtime_feedback(self, *, state: dict[str, Any]) -> dict[str, Any]:
        rows = list(state.get("execution_history") or [])[-int(self.config.max_recent_execution_records) :]
        if not rows:
            return {
                "enabled": True,
                "source_name": "runtime_outcomes",
                "sample_count": 0,
                "reward_score": 0.5,
                "confidence": 0.0,
                "divergence_risk": 0.0,
                "quality_summary": self._disabled_quality_summary("runtime_outcomes", source_enabled=True),
            }
        semantic_scores: list[float] = []
        failure_scores: list[float] = []
        effect_scores: list[float] = []
        divergence_scores: list[float] = []
        sample_count = 0
        rejected = 0
        for row in rows:
            payload = _as_dict(row)
            if not payload:
                rejected += 1
                continue
            sample_count += 1
            result_payload = payload.get("result") if isinstance(payload.get("result"), dict) else {}
            semantic = result_payload.get("semantic_success")
            if semantic is None:
                semantic = payload.get("success")
            semantic_scores.append(1.0 if bool(semantic) else 0.0)
            unified = str(result_payload.get("unified_failure_type") or payload.get("unified_failure_type") or "none").strip().lower()
            failure_scores.append(0.0 if unified in {"", "none"} else 1.0)
            effect = ((result_payload.get("state_diff_report") or {}) if isinstance(result_payload, dict) else {}).get("effect_occurred")
            effect_scores.append(1.0 if bool(effect) else 0.0)
            div = (((result_payload.get("simulation_divergence_summary") or {}) if isinstance(result_payload, dict) else {}).get("divergence_score"))
            divergence_scores.append(_clamp01(div if div is not None else 0.0))
        if sample_count == 0:
            return {
                "enabled": True,
                "source_name": "runtime_outcomes",
                "sample_count": 0,
                "reward_score": 0.5,
                "confidence": 0.0,
                "divergence_risk": 0.0,
                "quality_summary": {
                    "source_name": "runtime_outcomes",
                    "source_enabled": True,
                    "source_available": bool(rows),
                    "source_valid": False,
                    "records_seen": len(rows),
                    "records_accepted": 0,
                    "records_rejected": rejected or len(rows),
                    "rejection_reasons": ["non_dict_execution_history_row"],
                },
            }
        semantic_rate = _mean(semantic_scores)
        failure_rate = _mean(failure_scores)
        effect_rate = _mean(effect_scores)
        divergence_risk = _mean(divergence_scores)
        reward_score = _clamp01(0.45 * semantic_rate + 0.25 * effect_rate + 0.30 * (1.0 - failure_rate))
        confidence = _clamp01(sample_count / max(1.0, float(self.config.max_recent_execution_records)))
        return {
            "enabled": True,
            "source_name": "runtime_outcomes",
            "sample_count": sample_count,
            "semantic_success_rate": round(semantic_rate, 6),
            "failure_rate": round(failure_rate, 6),
            "observable_effect_rate": round(effect_rate, 6),
            "divergence_risk": round(divergence_risk, 6),
            "reward_score": round(reward_score, 6),
            "confidence": round(confidence, 6),
            "quality_summary": {
                "source_name": "runtime_outcomes",
                "source_enabled": True,
                "source_available": True,
                "source_valid": bool(sample_count > 0),
                "records_seen": len(rows),
                "records_accepted": sample_count,
                "records_rejected": max(0, len(rows) - sample_count),
                "rejection_reasons": (["non_dict_execution_history_row"] if len(rows) > sample_count else []),
            },
        }

    def _collect_simulation_feedback_signals(
        self,
        *,
        world_model_advisory: dict[str, Any] | None,
        adaptive_decision: dict[str, Any] | None,
        hierarchical_planning: dict[str, Any] | None,
    ) -> dict[str, Any]:
        wm = dict(world_model_advisory or {})
        adaptive = dict(adaptive_decision or {})
        hier = dict(hierarchical_planning or {})
        adaptive_rank_report = adaptive.get("rank_report") if isinstance(adaptive.get("rank_report"), dict) else {}
        top_adaptive = float(adaptive_rank_report.get("top_score") or adaptive.get("top_score") or 0.0)
        current_adaptive = float(adaptive_rank_report.get("current_score") or adaptive.get("current_score") or 0.0)
        adaptive_top_norm = _normalize_ratio(top_adaptive, [current_adaptive, top_adaptive, 1.0])

        best_hier = ((hier.get("score_propagation") or {}).get("best_hierarchical_path") if isinstance(hier.get("score_propagation"), dict) else {}) or {}
        hierarchical_score = _clamp01(float(best_hier.get("hierarchical_composite_score") or hier.get("top_hierarchical_composite_score") or 0.0))
        cross_view_summary = hier.get("cross_view_summary") if isinstance(hier.get("cross_view_summary"), dict) else {}
        cross_view_top = _clamp01(float(cross_view_summary.get("top_cross_view_final_score") or 0.0))
        cross_view_alignment = _clamp01(float(cross_view_summary.get("top_cross_view_alignment_score") or 0.0))
        prediction_confidence = _clamp01(float(cross_view_summary.get("top_prediction_confidence_score") or 0.0))
        world_delta = wm.get("world_model_delta_summary") if isinstance(wm.get("world_model_delta_summary"), dict) else {}
        world_similarity = _clamp01(float(world_delta.get("mean_prediction_similarity") or 0.0))

        divergence_risk = _clamp01(
            0.45 * (1.0 - cross_view_alignment if cross_view_summary else 0.0)
            + 0.25 * (1.0 - prediction_confidence if cross_view_summary else 0.0)
            + 0.30 * (1.0 - world_similarity if world_delta else 0.0)
        )
        simulation_reward = _clamp01(
            0.25 * adaptive_top_norm + 0.25 * hierarchical_score + 0.2 * cross_view_top + 0.15 * cross_view_alignment + 0.15 * world_similarity
        )
        return {
            "enabled": True,
            "source_name": "simulation_feedback",
            "simulation_reward_score": round(simulation_reward, 6),
            "adaptive_top_score_normalized": round(adaptive_top_norm, 6),
            "hierarchical_top_composite_score": round(hierarchical_score, 6),
            "cross_view_final_score": round(cross_view_top, 6),
            "cross_view_alignment_score": round(cross_view_alignment, 6),
            "prediction_confidence_score": round(prediction_confidence, 6),
            "world_model_similarity": round(world_similarity, 6),
            "divergence_risk": round(divergence_risk, 6),
            "cross_view_fallback_type": (((cross_view_summary.get("fallback") or {}) if isinstance(cross_view_summary, dict) else {}).get("type")),
            "source_presence": {
                "world_model_advisory": bool(wm),
                "adaptive_decision": bool(adaptive),
                "hierarchical_planning": bool(hier),
                "cross_view_summary": bool(cross_view_summary),
            },
            "quality_summary": {
                "source_name": "simulation_feedback",
                "source_enabled": bool(self.config.sources.simulation_feedback),
                "source_available": bool(wm or adaptive or hier),
                "source_valid": bool(wm or adaptive or hier),
                "records_seen": int(sum(1 for x in (wm, adaptive, hier) if x)),
                "records_accepted": int(sum(1 for x in (wm, adaptive, hier) if x)),
                "records_rejected": 0,
                "rejection_reasons": [],
            },
        }

    def _collect_runtime_outcome_from_payload(self, *, capability: str, payload: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(payload, dict):
            return {
                **self._disabled_source_summary("runtime_outcomes"),
                "enabled": True,
                "source": "payload",
                "capability": str(capability or ""),
                "quality_summary": {
                    "source_name": "runtime_outcomes",
                    "source_enabled": True,
                    "source_available": False,
                    "source_valid": False,
                    "records_seen": 1,
                    "records_accepted": 0,
                    "records_rejected": 1,
                    "rejection_reasons": ["payload_not_dict"],
                },
            }
        semantic_success = bool(payload.get("semantic_success", payload.get("success", False)))
        semantic_score = _clamp01(float(payload.get("semantic_score") or (1.0 if semantic_success else 0.0)))
        unified_failure_type = str(payload.get("unified_failure_type") or "none").strip().lower()
        failure_penalty = 0.0 if unified_failure_type in {"", "none"} else 1.0
        divergence = _clamp01(float((((payload.get("simulation_divergence_summary") or {}).get("divergence_score")) or 0.0)))
        effect_score = 1.0 if bool(((payload.get("state_diff_report") or {}).get("effect_occurred"))) else 0.0
        mv_conf = _clamp01(float((((payload.get("multi_view_prediction_summary") or {}).get("prediction_confidence_score")) or 0.0)))
        cv_align = _clamp01(float((((payload.get("multi_view_prediction_summary") or {}).get("cross_view_alignment_score")) or 0.0)))
        reward_score = _clamp01(0.35 * semantic_score + 0.2 * effect_score + 0.15 * mv_conf + 0.1 * cv_align + 0.2 * (1.0 - failure_penalty) - 0.2 * divergence)
        confidence = _clamp01(0.4 + 0.3 * mv_conf + 0.3 * (1.0 - divergence))
        return {
            "enabled": True,
            "source_name": "runtime_outcomes",
            "capability": str(capability or ""),
            "semantic_success": semantic_success,
            "semantic_score": round(semantic_score, 6),
            "unified_failure_type": unified_failure_type,
            "observable_effect_occurred": bool(effect_score),
            "divergence_risk": round(divergence, 6),
            "multi_view_prediction_confidence_score": round(mv_conf, 6),
            "cross_view_alignment_score": round(cv_align, 6),
            "reward_score": round(reward_score, 6),
            "confidence": round(confidence, 6),
            "quality_summary": {
                "source_name": "runtime_outcomes",
                "source_enabled": True,
                "source_available": True,
                "source_valid": True,
                "records_seen": 1,
                "records_accepted": 1,
                "records_rejected": 0,
                "rejection_reasons": [],
            },
        }

    def _rank_planner_candidates_with_learned_policy(
        self,
        *,
        adaptive_decision: dict[str, Any] | None,
        hierarchical_planning: dict[str, Any] | None,
        policy_state: dict[str, Any],
    ) -> dict[str, Any]:
        hier = dict(hierarchical_planning or {})
        adaptive = dict(adaptive_decision or {})
        rows: list[dict[str, Any]] = []
        if isinstance(hier.get("cross_view_ranked_paths"), list) and hier.get("cross_view_ranked_paths"):
            rows = [dict(x) for x in hier.get("cross_view_ranked_paths") if isinstance(x, dict)]
        elif isinstance(adaptive.get("ranked_plan_list"), list):
            rows = [dict(x) for x in adaptive.get("ranked_plan_list") if isinstance(x, dict)]
        if not rows:
            return {"ranked_paths": [], "score_logs": [], "recommendation": {"selected_path_id": None}}

        w = dict(policy_state.get("adaptive_weight_overrides") or {})
        ranked: list[dict[str, Any]] = []
        score_logs: list[dict[str, Any]] = []
        for idx, row in enumerate(rows):
            semantic = _clamp01(float(row.get("semantic_success_likelihood") or 0.0))
            risk = _clamp01(float(row.get("unified_failure_risk") or 0.0))
            effect = _clamp01(float(row.get("environment_effect_score") or row.get("cross_view_final_score") or 0.0))
            drift = _clamp01(float(row.get("structural_drift_risk") or (1.0 - float(row.get("cross_view_alignment_score") or 0.0))))
            obs_conf = _clamp01(float(row.get("prediction_confidence_score") or row.get("prediction_confidence") or 0.0))
            obs_sig = _clamp01(float(row.get("observable_state_diff_significance") or row.get("prediction_uncertainty") or 0.0))
            mem_sim = _clamp01(float(row.get("memory_similarity") or 0.0))
            policy_score = (
                float(w.get("semantic_success", 1.0)) * semantic
                + float(w.get("unified_failure_risk", 1.0)) * (1.0 - risk)
                + float(w.get("predicted_effect_value", 0.4)) * effect
                + float(w.get("structural_drift_stability", 0.4)) * (1.0 - drift)
                + float(w.get("observable_effect_confidence", 0.3)) * obs_conf
                + float(w.get("observable_state_diff_significance", 0.2)) * (1.0 - obs_sig)
                + float(w.get("memory_similarity", 0.3)) * mem_sim
            )
            path_id = str(row.get("path_id") or row.get("candidate_id") or f"row_{idx}")
            ranked.append(
                {
                    "path_id": path_id,
                    "policy_score": round(policy_score, 6),
                    "base_rank": int(row.get("cross_view_rank") or row.get("hierarchical_rank") or row.get("rank") or (idx + 1)),
                    "semantic_success_likelihood": round(semantic, 6),
                    "unified_failure_risk": round(risk, 6),
                    "cross_view_alignment_score": round(_clamp01(float(row.get("cross_view_alignment_score") or 0.0)), 6),
                    "prediction_confidence_score": round(obs_conf, 6),
                    "source": str(row.get("source") or "planner"),
                }
            )
            score_logs.append(
                {
                    "event_name": "PLANNER_POLICY_SCORE_EMITTED",
                    "path_id": path_id,
                    "policy_score": round(policy_score, 6),
                    "signals": {
                        "semantic_success_likelihood": round(semantic, 6),
                        "unified_failure_risk": round(risk, 6),
                        "predicted_effect_value": round(effect, 6),
                        "prediction_confidence_score": round(obs_conf, 6),
                        "memory_similarity": round(mem_sim, 6),
                    },
                }
            )
        ranked.sort(key=lambda r: (-float(r["policy_score"]), int(r["base_rank"]), str(r["path_id"])))
        for i, row in enumerate(ranked, start=1):
            row["policy_rank"] = i
        top = ranked[0] if ranked else {}
        return {
            "ranked_paths": ranked[:5],
            "score_logs": score_logs[:10],
            "recommendation": {
                "selected_path_id": top.get("path_id"),
                "selected_policy_rank": top.get("policy_rank"),
                "selected_policy_score": top.get("policy_score"),
                "safe_bias_active": bool((policy_state.get("guardrails") or {}).get("safe_bias_active")),
            },
        }

    def _update_policy_weights(
        self,
        *,
        policy_state: dict[str, Any],
        reward_score: float,
        feedback_confidence: float,
        divergence_risk: float,
        simulation_context: dict[str, Any] | None,
        teacher_summary: dict[str, Any],
        qlora_summary: dict[str, Any],
        runtime_summary: dict[str, Any],
        signal_conflict_diagnostics: dict[str, Any] | None = None,
        update_stage: str = "unknown",
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        prev = dict(policy_state or {})
        weights = dict(prev.get("adaptive_weight_overrides") or self._default_policy_state()["adaptive_weight_overrides"])
        running_reward = _clamp01(float(prev.get("running_reward_ema") or 0.5))
        predicted_value = _clamp01(float(prev.get("last_predicted_value") or running_reward))
        future_estimate = _clamp01(float((simulation_context or {}).get("simulation_reward_score") or reward_score))
        td_error = max(-1.0, min(1.0, (float(reward_score) + float(self.config.td_discount) * future_estimate) - predicted_value))
        feedback_confidence = _clamp01(feedback_confidence)
        divergence_risk = _clamp01(divergence_risk)

        freeze_update = False
        freeze_reason: str | None = None
        guardrail_decision = "update_allowed"
        if (
            self.config.thresholds.freeze_update_if_low_confidence_and_high_divergence
            and feedback_confidence < float(self.config.thresholds.min_feedback_confidence_for_update)
            and divergence_risk >= float(self.config.thresholds.divergence_guard_threshold)
        ):
            freeze_update = True
            freeze_reason = "low_confidence_high_divergence_guard"
            guardrail_decision = "freeze"

        conflict_detected = bool((signal_conflict_diagnostics or {}).get("conflict_detected"))
        high_conflict = bool((signal_conflict_diagnostics or {}).get("high_confidence_conflict"))
        if self.config.strict_mode and (high_conflict or (conflict_detected and feedback_confidence < 0.5)):
            freeze_update = True
            freeze_reason = freeze_reason or "strict_mode_signal_integrity_guard"
            guardrail_decision = "freeze"

        teacher_signal = _clamp01(float((teacher_summary or {}).get("signal_score") or 0.5))
        qlora_signal = _clamp01(float((qlora_summary or {}).get("signal_score") or 0.5))
        runtime_reward = _clamp01(float((runtime_summary or {}).get("reward_score") or reward_score))
        simulation_reward = _clamp01(float((simulation_context or {}).get("simulation_reward_score") or reward_score))
        prediction_conf = _clamp01(float((simulation_context or {}).get("prediction_confidence_score") or 0.0))
        alignment = _clamp01(float((simulation_context or {}).get("cross_view_alignment_score") or 0.0))
        world_similarity = _clamp01(float((simulation_context or {}).get("world_model_similarity") or 0.0))
        alpha = float(self.config.learning_rate) * feedback_confidence

        feature_push = {
            "semantic_success": (teacher_signal + runtime_reward + simulation_reward) / 3.0 - 0.5,
            "unified_failure_risk": (divergence_risk + (1.0 - runtime_reward)) / 2.0 - 0.5,
            "predicted_effect_value": (simulation_reward + alignment) / 2.0 - 0.5,
            "structural_drift_stability": ((1.0 - divergence_risk) + world_similarity) / 2.0 - 0.5,
            "observable_effect_confidence": (prediction_conf + feedback_confidence) / 2.0 - 0.5,
            "observable_state_diff_significance": (divergence_risk + (1.0 - alignment)) / 2.0 - 0.5,
            "memory_similarity": (teacher_signal + qlora_signal + world_similarity) / 3.0 - 0.5,
        }
        safe_bias_active = divergence_risk >= float(self.config.thresholds.safe_bias_divergence_threshold)
        if safe_bias_active:
            feature_push["unified_failure_risk"] += 0.2
            feature_push["structural_drift_stability"] += 0.15

        deltas: dict[str, float] = {}
        raw_deltas: dict[str, float] = {}
        max_delta = float(self.config.thresholds.max_weight_delta_per_update)
        if not freeze_update:
            for key, current in list(weights.items()):
                push = float(feature_push.get(key, 0.0))
                delta = alpha * td_error * push
                if key == "unified_failure_risk":
                    delta += alpha * 0.1 * divergence_risk
                raw_deltas[key] = round(delta, 6)
                if delta > max_delta:
                    delta = max_delta
                elif delta < -max_delta:
                    delta = -max_delta
                new_v = float(current) + delta
                new_v = max(float(self.config.adaptive_weight_min), min(float(self.config.adaptive_weight_max), new_v))
                deltas[key] = round(new_v - float(current), 6)
                weights[key] = round(new_v, 6)
        else:
            deltas = {k: 0.0 for k in weights}
            raw_deltas = {k: 0.0 for k in weights}

        cumulative_abs_delta = round(sum(abs(float(v)) for v in deltas.values()), 6)
        cumulative_budget = float(self.config.thresholds.max_cumulative_delta_budget_per_cycle)
        cumulative_budget_triggered = False
        if not freeze_update and cumulative_abs_delta > cumulative_budget and cumulative_abs_delta > 0:
            cumulative_budget_triggered = True
            scale = cumulative_budget / cumulative_abs_delta
            for key, current in list(weights.items()):
                scaled_delta = round(float(deltas.get(key, 0.0)) * scale, 6)
                new_v = float(current) - float(deltas.get(key, 0.0)) + scaled_delta
                new_v = max(float(self.config.adaptive_weight_min), min(float(self.config.adaptive_weight_max), new_v))
                weights[key] = round(new_v, 6)
                deltas[key] = round(new_v - (float(current) - float(deltas.get(key, 0.0))), 6)
            cumulative_abs_delta = round(sum(abs(float(v)) for v in deltas.values()), 6)
            guardrail_decision = "scaled_to_cumulative_delta_budget"

        updated = {
            "version": self.VERSION,
            "update_count": int(prev.get("update_count") or 0) + 1,
            "adaptive_weight_overrides": weights,
            "running_reward_ema": round(_clamp01(float(self.config.reward_momentum) * running_reward + (1.0 - float(self.config.reward_momentum)) * _clamp01(reward_score)), 6),
            "last_reward": round(_clamp01(reward_score), 6),
            "last_predicted_value": round(_clamp01(future_estimate), 6),
            "last_td_error": round(float(td_error), 6),
            "last_feedback_confidence": round(feedback_confidence, 6),
            "guardrails": {
                "safe_bias_active": bool(safe_bias_active),
                "freeze_update": bool(freeze_update),
                "freeze_reason": freeze_reason,
                "guardrail_decision": guardrail_decision,
                "divergence_risk": round(divergence_risk, 6),
                "strict_mode": bool(self.config.strict_mode),
                "signal_conflict_detected": bool(conflict_detected),
                "high_confidence_conflict": bool(high_conflict),
                "max_weight_delta_per_update": round(max_delta, 6),
                "max_cumulative_delta_budget_per_cycle": round(cumulative_budget, 6),
                "cumulative_delta_budget_triggered": bool(cumulative_budget_triggered),
                "cumulative_abs_delta": cumulative_abs_delta,
            },
            "feedback_source_counts": {
                "teacher": int((teacher_summary or {}).get("item_count") or 0),
                "qlora": int((qlora_summary or {}).get("run_count") or 0),
                "runtime": int((runtime_summary or {}).get("sample_count") or 0),
                "simulation": 1 if simulation_context else 0,
            },
        }
        updated["policy_state_fingerprint"] = _fingerprint({k: v for k, v in updated.items() if k != "policy_state_fingerprint"})
        td_diag = {
            "update_applied": not freeze_update,
            "update_stage": update_stage,
            "guardrail_decision": guardrail_decision,
            "alpha_effective": round(alpha, 6),
            "reward_score": round(_clamp01(reward_score), 6),
            "predicted_value": round(predicted_value, 6),
            "future_estimate": round(_clamp01(future_estimate), 6),
            "td_error": round(float(td_error), 6),
            "feedback_confidence": round(feedback_confidence, 6),
            "divergence_risk": round(divergence_risk, 6),
            "weight_deltas": deltas,
            "raw_weight_deltas": raw_deltas,
            "max_weight_delta_per_update": round(max_delta, 6),
            "cumulative_abs_delta": cumulative_abs_delta,
            "max_cumulative_delta_budget_per_cycle": round(cumulative_budget, 6),
            "cumulative_delta_budget_triggered": bool(cumulative_budget_triggered),
            "strict_mode": bool(self.config.strict_mode),
            "signal_conflict_detected": bool(conflict_detected),
            "high_confidence_conflict": bool(high_conflict),
            "safe_bias_active": bool(safe_bias_active),
            "freeze_reason": freeze_reason,
        }
        return updated, td_diag

    def _default_policy_state(self) -> dict[str, Any]:
        base = {
            "version": self.VERSION,
            "update_count": 0,
            "adaptive_weight_overrides": AdaptivePlanningWeights().model_dump(mode="json"),
            "running_reward_ema": 0.5,
            "last_reward": 0.5,
            "last_predicted_value": 0.5,
            "last_td_error": 0.0,
            "last_feedback_confidence": 0.0,
            "guardrails": {"safe_bias_active": False, "freeze_update": False, "freeze_reason": None, "divergence_risk": 0.0},
            "feedback_source_counts": {"teacher": 0, "qlora": 0, "runtime": 0, "simulation": 0},
        }
        base["policy_state_fingerprint"] = _fingerprint(base)
        return base

    def _coerce_policy_state(self, candidate: Any) -> dict[str, Any]:  # noqa: ANN401
        base = self._default_policy_state()
        payload = _as_dict(candidate)
        if not payload:
            return base
        for key in ("update_count", "running_reward_ema", "last_reward", "last_predicted_value", "last_td_error", "last_feedback_confidence"):
            if key in payload:
                base[key] = payload[key]
        if isinstance(payload.get("guardrails"), dict):
            base["guardrails"] = {**base["guardrails"], **dict(payload.get("guardrails") or {})}
        if isinstance(payload.get("feedback_source_counts"), dict):
            base["feedback_source_counts"] = {**base["feedback_source_counts"], **dict(payload.get("feedback_source_counts") or {})}
        if isinstance(payload.get("adaptive_weight_overrides"), dict):
            merged = dict(base["adaptive_weight_overrides"])
            for key, value in payload.get("adaptive_weight_overrides", {}).items():
                if key not in merged:
                    continue
                try:
                    v = float(value)
                except (TypeError, ValueError):
                    continue
                merged[key] = round(max(self.config.adaptive_weight_min, min(self.config.adaptive_weight_max, v)), 6)
            base["adaptive_weight_overrides"] = merged
        base["policy_state_fingerprint"] = _fingerprint({k: v for k, v in base.items() if k != "policy_state_fingerprint"})
        return base

    def _read_recent_teacher_feedback_file(self, state: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        path = self._resolve_teacher_feedback_path(state)
        if path is None or not path.exists():
            return [], {
                "source_name": "teacher_feedback",
                "source_available": False,
                "records_seen": 0,
                "records_rejected": 0,
                "rejection_reasons": ["file_missing"],
            }
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except Exception:
            return [], {
                "source_name": "teacher_feedback",
                "source_available": True,
                "records_seen": 0,
                "records_rejected": 0,
                "rejection_reasons": ["file_unreadable"],
            }
        out: list[dict[str, Any]] = []
        records_seen = 0
        rejected_reasons: dict[str, int] = {}
        for line in reversed(lines[-max(1, int(self.config.max_teacher_feedback_items) * 3) :]):
            if not line.strip():
                continue
            records_seen += 1
            try:
                payload = json.loads(line)
            except Exception:
                rejected_reasons["malformed_json_line"] = rejected_reasons.get("malformed_json_line", 0) + 1
                continue
            if isinstance(payload, dict):
                out.append(payload)
            else:
                rejected_reasons["non_dict_json_line"] = rejected_reasons.get("non_dict_json_line", 0) + 1
            if len(out) >= int(self.config.max_teacher_feedback_items):
                break
        return out, {
            "source_name": "teacher_feedback",
            "source_available": True,
            "records_seen": records_seen,
            "records_rejected": int(sum(rejected_reasons.values())),
            "rejection_reasons": sorted(rejected_reasons.keys()),
        }

    def _read_qlora_runs(self, state: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        path = self._resolve_qlora_runs_path(state)
        if path is None or not path.exists():
            return [], {
                "source_name": "qlora_feedback",
                "source_available": False,
                "records_seen": 0,
                "records_rejected": 0,
                "rejection_reasons": ["file_missing"],
            }
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return [], {
                "source_name": "qlora_feedback",
                "source_available": True,
                "records_seen": 0,
                "records_rejected": 1,
                "rejection_reasons": ["malformed_json_root"],
            }
        rows: list[dict[str, Any]]
        records_seen = 0
        rejected_reasons: list[str] = []
        if isinstance(payload, list):
            records_seen = len(payload)
            rows = [dict(x) for x in payload if isinstance(x, dict)]
            if len(rows) < len(payload):
                rejected_reasons.append("non_dict_run_row")
        elif isinstance(payload, dict) and isinstance(payload.get("runs"), list):
            seq = list(payload.get("runs") or [])
            records_seen = len(seq)
            rows = [dict(x) for x in seq if isinstance(x, dict)]
            if len(rows) < len(seq):
                rejected_reasons.append("non_dict_run_row")
        elif isinstance(payload, dict) and isinstance(payload.get("items"), list):
            seq = list(payload.get("items") or [])
            records_seen = len(seq)
            rows = [dict(x) for x in seq if isinstance(x, dict)]
            if len(rows) < len(seq):
                rejected_reasons.append("non_dict_run_row")
        else:
            rows = []
            rejected_reasons.append("unsupported_root_shape")
        rows.sort(
            key=lambda r: (
                str(r.get("updated_at") or r.get("completed_at") or r.get("created_at") or ""),
                str(r.get("run_id") or r.get("id") or ""),
            ),
            reverse=True,
        )
        trimmed = rows[: int(self.config.max_qlora_runs)]
        return trimmed, {
            "source_name": "qlora_feedback",
            "source_available": True,
            "records_seen": int(records_seen or len(rows)),
            "records_rejected": max(0, int(records_seen or len(rows)) - len(rows)) if "unsupported_root_shape" not in rejected_reasons else int(records_seen),
            "rejection_reasons": sorted(set(rejected_reasons)),
        }

    def _resolve_teacher_feedback_path(self, state: dict[str, Any]) -> Path | None:
        user_prefs = state.get("user_preferences") if isinstance(state, dict) else {}
        candidate = None
        if isinstance(user_prefs, dict):
            pll = user_prefs.get("planner_policy_learning")
            if isinstance(pll, dict):
                candidate = pll.get("teacher_feedback_path")
        return Path(str(candidate or self.config.teacher_feedback_path)).expanduser()

    def _resolve_qlora_runs_path(self, state: dict[str, Any]) -> Path | None:
        user_prefs = state.get("user_preferences") if isinstance(state, dict) else {}
        candidate = None
        if isinstance(user_prefs, dict):
            pll = user_prefs.get("planner_policy_learning")
            if isinstance(pll, dict):
                candidate = pll.get("qlora_runs_path")
        return Path(str(candidate or self.config.qlora_runs_path)).expanduser()

    @staticmethod
    def _teacher_decision_to_score(decision: str) -> float:
        d = str(decision or "").strip().lower()
        if d in {"promote", "approve", "accepted", "accept"}:
            return 0.9
        if d in {"partial", "revise", "needs_changes"}:
            return 0.6
        if d in {"reject", "deny", "rejected"}:
            return 0.1
        if d in {"observe", "inspect", "hold"}:
            return 0.45
        return 0.5

    @staticmethod
    def _qlora_status_to_score(status: str) -> float:
        s = str(status or "").strip().lower()
        if s in {"promoted"}:
            return 0.95
        if s in {"completed", "succeeded", "evaluated"}:
            return 0.8
        if s in {"queued", "pending", "running"}:
            return 0.55
        if s in {"failed", "rejected", "aborted"}:
            return 0.2
        return 0.5

    @staticmethod
    def _aggregate_confidence(values: list[float]) -> float:
        clean = [_clamp01(v) for v in values if v is not None]
        if not clean:
            return 0.0
        return _clamp01(sum(clean) / len(clean))

    @staticmethod
    def _aggregate_weighted_scores(weighted_values: list[tuple[Any, float]], *, fallback: float) -> float:
        num = 0.0
        den = 0.0
        for raw_score, raw_weight in weighted_values:
            if raw_score is None:
                continue
            score = _clamp01(raw_score)
            weight = _clamp01(raw_weight)
            if weight <= 0.0:
                continue
            num += score * weight
            den += weight
        if den <= 0.0:
            return _clamp01(fallback)
        return _clamp01(num / den)

    def finalize_execution_feedback(
        self,
        *,
        state: dict[str, Any],
        capability: str,
        execution_result_payload: dict[str, Any] | None,
        existing_summary: dict[str, Any] | None,
    ) -> dict[str, Any]:
        """Close feedback loop after execution and update planner policy state."""
        if not self.config.enabled or self.config.mode == "disabled":
            return self._base_disabled_summary(reason="planner_policy_learning_disabled")
        if not self._rollout_allows_executor_feedback_loop():
            base = dict(existing_summary or {})
            base = self._ensure_summary_metadata(base if base else {"enabled": True})
            base["executor_feedback_summary"] = self._disabled_source_summary("runtime_outcomes")
            base["executor_td_update"] = {
                "update_applied": False,
                "guardrail_decision": "rollout_mode_no_executor_feedback_loop",
                "freeze_reason": "rollout_mode_no_executor_feedback_loop",
            }
            base["summary_views"] = self._finalize_summary_views(base)
            return base
        summary = dict(existing_summary or {})
        policy_state = self._coerce_policy_state(summary.get("policy_state"))
        runtime_reward = self._collect_runtime_outcome_from_payload(capability=capability, payload=dict(execution_result_payload or {}))
        signal_quality_summary = dict(summary.get("signal_quality_summary") or {})
        signal_quality_summary["runtime_outcomes"] = self._extract_quality_summary(runtime_reward)
        confidence_inputs = [
            ("planner_feedback", float(((summary.get("confidence_propagation") or {}).get("planner_feedback_confidence") or 0.0))),
            ("executor_runtime_outcome", float((runtime_reward or {}).get("confidence") or 0.0)),
        ]
        planner_feedback_confidence = self._aggregate_confidence(
            [v for _, v in confidence_inputs]
        )
        reward_inputs = [
            ("planner_reward", (summary.get("reward_signal") or {}).get("planner_reward_score"), 0.6),
            ("executor_runtime_outcome", (runtime_reward or {}).get("reward_score"), 0.4),
        ]
        reward_score = self._aggregate_weighted_scores(
            [((summary.get("reward_signal") or {}).get("planner_reward_score"), 0.6), ((runtime_reward or {}).get("reward_score"), 0.4)],
            fallback=float((runtime_reward or {}).get("reward_score") or 0.5),
        )
        divergence_risk = _clamp01(float((runtime_reward or {}).get("divergence_risk") or 0.0))
        conflict = self._compute_signal_conflict_diagnostics(
            source_scores={
                "planner_reward": ((summary.get("reward_signal") or {}).get("planner_reward_score") if isinstance(summary.get("reward_signal"), dict) else None),
                "executor_runtime_outcome": (runtime_reward or {}).get("reward_score"),
            },
            source_confidences={
                "planner_feedback": ((summary.get("confidence_propagation") or {}).get("planner_feedback_confidence") if isinstance(summary.get("confidence_propagation"), dict) else None),
                "executor_runtime_outcome": (runtime_reward or {}).get("confidence"),
            },
        )
        updated_state, td_diag = self._update_policy_weights(
            policy_state=policy_state,
            reward_score=reward_score,
            feedback_confidence=planner_feedback_confidence,
            divergence_risk=divergence_risk,
            simulation_context=(summary.get("simulation_feedback_summary") if isinstance(summary.get("simulation_feedback_summary"), dict) else {}),
            teacher_summary=(summary.get("teacher_feedback_summary") if isinstance(summary.get("teacher_feedback_summary"), dict) else {}),
            qlora_summary=(summary.get("qlora_feedback_summary") if isinstance(summary.get("qlora_feedback_summary"), dict) else {}),
            runtime_summary=runtime_reward,
            signal_conflict_diagnostics=conflict,
            update_stage="executor_feedback",
        )
        out = {
            **summary,
            "enabled": True,
            "mode": self.config.mode,
            "policy_state": updated_state,
            "adaptive_weight_overrides": (
                dict(updated_state.get("adaptive_weight_overrides") or {})
                if self._rollout_allows_planner_weight_overrides()
                else None
            ),
            "executor_feedback_summary": runtime_reward,
            "signal_quality_summary": signal_quality_summary,
            "signal_conflict_diagnostics": conflict,
            "confidence_propagation": {
                **(summary.get("confidence_propagation") if isinstance(summary.get("confidence_propagation"), dict) else {}),
                "executor_feedback_confidence": round(planner_feedback_confidence, 6),
            },
            "confidence_aggregation_trace": self._build_confidence_trace(confidence_inputs, planner_feedback_confidence),
            "reward_signal": {
                **(summary.get("reward_signal") if isinstance(summary.get("reward_signal"), dict) else {}),
                "executor_reward_score": round(reward_score, 6),
            },
            "reward_shaping_trace": self._build_reward_trace(reward_inputs, reward_score, stage="executor_feedback"),
            "executor_td_update": td_diag,
        }
        out = self._ensure_summary_metadata(out)
        out["policy_fingerprint"] = _fingerprint({k: v for k, v in out.items() if k != "policy_fingerprint"})
        out["summary_views"] = self._finalize_summary_views(out)
        return out
