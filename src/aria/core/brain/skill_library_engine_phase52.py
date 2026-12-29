"""Phase 52 skill extraction + retrieval/reuse/composition + API synthesis engine."""

from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import dataclass
from typing import Any

from aria.core.brain.skill_library_config import SkillLibraryConfig
from aria.core.brain.skill_library_phase52 import SkillRecord, SkillRegistryPhase52
from aria.core.hand.capability import Capability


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
        return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)
    except Exception:  # noqa: BLE001
        return str(value)


def _fingerprint(value: Any, *, size: int = 24) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()[: max(8, int(size))]


def _clamp01(value: Any) -> float:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return 0.0
    if v != v or v in (float("inf"), float("-inf")):
        return 0.0
    return 0.0 if v < 0.0 else 1.0 if v > 1.0 else v


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return default
    if v != v or v in (float("inf"), float("-inf")):
        return default
    return v


def _tokenize(text: str) -> list[str]:
    cleaned = "".join(ch if ch.isalnum() or ch in {"_", "-", " "} else " " for ch in str(text or "").lower())
    return [t for t in cleaned.split() if t]


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    union = len(a | b)
    return float(len(a & b) / union) if union else 0.0


def _domain_from_capability(capability: str) -> str:
    cap = str(capability or "")
    if cap.startswith("web."):
        return "web"
    if cap.startswith("desktop."):
        return "desktop"
    if cap.startswith("cursor."):
        return "cli"
    if cap.startswith("ml.") or cap.startswith("api.") or cap.startswith("vendor."):
        return "api"
    if cap.startswith("brain.write") or cap.startswith("document."):
        return "document"
    return "mixed"


def _known_capabilities() -> set[str]:
    return {cap.value for cap in Capability}


def _abstract_param_value(key: str, value: Any) -> dict[str, Any]:
    key_l = str(key).lower()
    if value is None:
        return {"type": "null", "placeholder": f"<{key_l or 'value'}>"}
    if isinstance(value, bool):
        return {"type": "bool"}
    if isinstance(value, int) and not isinstance(value, bool):
        return {"type": "int", "placeholder": f"<{key_l or 'int'}>"}
    if isinstance(value, float):
        return {"type": "float", "placeholder": f"<{key_l or 'float'}>"}
    if isinstance(value, str):
        s = value.strip()
        if "url" in key_l or s.startswith("http://") or s.startswith("https://"):
            return {"type": "url", "placeholder": f"<{key_l or 'url'}>"}
        return {"type": "str", "placeholder": f"<{key_l or 'text'}>", "len_bucket": "long" if len(s) > 80 else "short"}
    if isinstance(value, list):
        return {"type": "list", "item_types": sorted({type(v).__name__ for v in value[:8]}), "len": len(value)}
    if isinstance(value, dict):
        return {"type": "object", "keys": sorted([str(k) for k in value.keys()])[:32]}
    return {"type": type(value).__name__, "placeholder": f"<{key_l or 'value'}>"}


def _schema_from_mapping(mapping: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(mapping, dict):
        payload = {"type": "object", "properties": {}, "required_keys": []}
        payload["schema_fingerprint"] = _fingerprint(payload)
        return payload
    props = {str(k): _abstract_param_value(str(k), mapping.get(k)) for k in sorted(mapping.keys())}
    payload = {"type": "object", "properties": props, "required_keys": sorted([str(k) for k in mapping.keys()])}
    payload["schema_fingerprint"] = _fingerprint(payload)
    return payload


@dataclass(slots=True)
class _ObservedStep:
    idx: int
    step_id: str
    capability: str
    parameters: dict[str, Any]
    result: dict[str, Any]
    success: bool
    semantic_success: bool
    semantic_score: float
    unified_failure_type: str
    policy_violation: bool
    trust_violation: bool
    anti_bot: bool
    drift_significance: float
    state_effect: bool
    state_diff_type: str
    domain: str
    ts: str | None


class SkillLibraryPhase52Engine:
    VERSION = "phase52.skill_library_engine.v1"
    SUMMARY_VERSION = "phase52.summary.v1"

    def __init__(self, config: SkillLibraryConfig) -> None:
        self.config = config

    def _rollout_mode(self) -> str:
        return "disabled" if not bool(self.config.enabled) else str(self.config.rollout_mode or "disabled")

    def _planner_retrieval_enabled(self) -> bool:
        return self._rollout_mode() in {
            "retrieve_only",
            "retrieve_and_rank",
            "retrieve_and_compose_suggestions",
            "planner_assisted_skill_reuse",
        }

    def _reuse_binding_enabled(self) -> bool:
        return self._rollout_mode() == "planner_assisted_skill_reuse"

    @staticmethod
    def sanitize_summary(value: Any) -> dict[str, Any] | None:
        if not isinstance(value, dict):
            return None

        def _walk(v: Any) -> Any:
            if isinstance(v, dict):
                return {str(k): _walk(v[k]) for k in sorted(v.keys())}
            if isinstance(v, list):
                return [_walk(x) for x in v[:32]]
            if isinstance(v, str):
                return v[:512]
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
                "rollout_mode": compact.get("rollout_mode"),
                "config_fingerprint": compact.get("config_fingerprint"),
                "diagnostics": compact.get("diagnostics"),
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

    def _normalize_execution_history(self, state: dict[str, Any]) -> list[_ObservedStep]:
        observed: list[_ObservedStep] = []
        for idx, rec in enumerate(list(state.get("execution_history") or [])):
            row = _as_dict(rec)
            payload = _as_dict(row.get("result"))
            error_text = str(row.get("error") or "")
            state_diff = _as_dict(row.get("state_diff_report") or payload.get("state_diff_report"))
            drift = _as_dict(row.get("drift_report") or payload.get("drift_report"))
            observed.append(
                _ObservedStep(
                    idx=idx,
                    step_id=str(row.get("step_id") or f"h{idx}"),
                    capability=str(row.get("capability") or ""),
                    parameters=_as_dict(row.get("parameters")),
                    result=payload,
                    success=bool(row.get("success")),
                    semantic_success=bool(payload.get("semantic_success", row.get("success", False))),
                    semantic_score=_clamp01(payload.get("semantic_score", 1.0 if row.get("success") else 0.0)),
                    unified_failure_type=str(row.get("unified_failure_type") or payload.get("unified_failure_type") or "none"),
                    policy_violation=bool(payload.get("blocked_by_policy")) or any(x in error_text.lower() for x in ["policy", "safety block"]),
                    trust_violation="trust" in error_text.lower(),
                    anti_bot=bool(payload.get("anti_bot_detected")),
                    drift_significance=_clamp01(drift.get("significance_score", 0.0)),
                    state_effect=bool(state_diff.get("effect_occurred")),
                    state_diff_type=str(state_diff.get("diff_type") or ""),
                    domain=_domain_from_capability(str(row.get("capability") or "")),
                    ts=str(row.get("completed_at") or row.get("started_at") or "") or None,
                )
            )
        return observed

    def _append_current_execution_observation(
        self,
        observed: list[_ObservedStep],
        *,
        state: dict[str, Any],
        capability: str,
        parameters: dict[str, Any],
        execution_result_payload: dict[str, Any],
        execution_success: bool,
    ) -> list[_ObservedStep]:
        payload = _as_dict(execution_result_payload)
        drift = _as_dict(payload.get("drift_report"))
        state_diff = _as_dict(payload.get("state_diff_report"))
        return [
            *observed,
            _ObservedStep(
                idx=len(observed),
                step_id=str(((state.get("last_action") or {}).get("step_id")) or f"runtime_{len(observed)}"),
                capability=str(capability or ""),
                parameters=dict(parameters or {}),
                result=payload,
                success=bool(execution_success),
                semantic_success=bool(payload.get("semantic_success", execution_success)),
                semantic_score=_clamp01(payload.get("semantic_score", 1.0 if execution_success else 0.0)),
                unified_failure_type=str(payload.get("unified_failure_type") or "none"),
                policy_violation=bool(payload.get("blocked_by_policy")),
                trust_violation="trust" in str(payload.get("error") or "").lower(),
                anti_bot=bool(payload.get("anti_bot_detected")),
                drift_significance=_clamp01(drift.get("significance_score", 0.0)),
                state_effect=bool(state_diff.get("effect_occurred")),
                state_diff_type=str(state_diff.get("diff_type") or ""),
                domain=_domain_from_capability(capability),
                ts=str(state.get("last_update") or "") or None,
            ),
        ]

    @staticmethod
    def _pattern_windows(observed: list[_ObservedStep], max_len: int) -> list[list[_ObservedStep]]:
        out: list[list[_ObservedStep]] = []
        for start in range(len(observed)):
            for span in range(1, max_len + 1):
                end = start + span
                if end <= len(observed):
                    out.append(observed[start:end])
        return out

    @staticmethod
    def _abstract_action_pattern(window: list[_ObservedStep]) -> tuple[list[dict[str, Any]], list[str]]:
        actions: list[dict[str, Any]] = []
        caps: list[str] = []
        for step in window:
            caps.append(step.capability)
            p_schema = _schema_from_mapping(step.parameters)
            actions.append(
                {
                    "capability": step.capability,
                    "parameter_schema": p_schema,
                    "parameter_binding_keys": sorted([str(k) for k in step.parameters.keys()]),
                }
            )
        return actions, caps

    def _extract_candidate_skills(self, *, observed: list[_ObservedStep], state: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        grouped: dict[str, dict[str, Any]] = {}
        negatives: dict[str, dict[str, Any]] = {}
        for window in self._pattern_windows(observed, max_len=min(3, int(self.config.thresholds.max_composition_length))):
            if not window:
                continue
            actions, caps = self._abstract_action_pattern(window)
            domain_set = sorted({_domain_from_capability(c) for c in caps if c})
            domain = domain_set[0] if len(domain_set) == 1 else "mixed"
            input_schema = _schema_from_mapping(window[0].parameters)
            output_schema = _schema_from_mapping(window[-1].result)
            intent_signature = f"{domain}:{'->'.join(caps)}:{','.join(sorted(list((output_schema.get('properties') or {}).keys()))[:5])}"
            pattern_key_payload = {
                "domain": domain,
                "capability_sequence": caps,
                "action_pattern": actions,
                "input_schema": input_schema,
                "output_schema": output_schema,
            }
            key = _fingerprint(pattern_key_payload, size=28)
            success = all(s.success for s in window)
            blocked_or_unsafe = any(s.policy_violation or s.trust_violation or s.anti_bot for s in window)
            evidence_ref = {
                "source": "execution_history",
                "step_ids": [s.step_id for s in window],
                "indices": [s.idx for s in window],
                "window_fingerprint": _fingerprint([s.step_id for s in window], size=16),
            }
            if not success or blocked_or_unsafe:
                if not self.config.include_negative_skill_signals:
                    continue
                neg = negatives.setdefault(
                    key,
                    {
                        "signal_id": f"neg_{key[:20]}",
                        "domain": domain,
                        "intent_signature": intent_signature,
                        "capability_sequence": caps,
                        "count": 0,
                        "reason_types": [],
                        "policy_or_trust_block": False,
                        "anti_bot_detected": False,
                        "evidence_refs": [],
                    },
                )
                neg["count"] = int(neg.get("count") or 0) + 1
                neg["reason_types"] = sorted(
                    set(list(neg.get("reason_types") or []) + [s.unified_failure_type for s in window if s.unified_failure_type not in {"", "none"}])
                )
                neg["policy_or_trust_block"] = bool(neg.get("policy_or_trust_block")) or blocked_or_unsafe
                neg["anti_bot_detected"] = bool(neg.get("anti_bot_detected")) or any(s.anti_bot for s in window)
                neg["evidence_refs"] = list(neg.get("evidence_refs") or []) + [evidence_ref]
                continue

            row = grouped.setdefault(
                key,
                {
                    "pattern_key": key,
                    "skill_type": "atomic" if len(caps) == 1 else "composite",
                    "domain": domain,
                    "intent_signature": intent_signature,
                    "action_pattern": actions,
                    "capability_sequence": caps,
                    "input_schema": input_schema,
                    "output_schema": output_schema,
                    "success_count": 0,
                    "failure_count": 0,
                    "semantic_success_sum": 0.0,
                    "semantic_score_sum": 0.0,
                    "drift_scores": [],
                    "failure_types": {},
                    "policy_violation_sources": 0,
                    "trust_violation_sources": 0,
                    "anti_bot_sources": 0,
                    "evidence_refs": [],
                },
            )
            row["success_count"] = int(row["success_count"]) + 1
            row["semantic_success_sum"] = float(row["semantic_success_sum"]) + (
                sum(1.0 if s.semantic_success else 0.0 for s in window) / max(1, len(window))
            )
            row["semantic_score_sum"] = float(row["semantic_score_sum"]) + (
                sum(float(s.semantic_score) for s in window) / max(1, len(window))
            )
            row["drift_scores"] = list(row["drift_scores"]) + [sum(float(s.drift_significance) for s in window) / max(1, len(window))]
            row["evidence_refs"] = list(row["evidence_refs"]) + [evidence_ref]
        candidates = sorted(grouped.values(), key=lambda x: (str(x.get("domain")), str(x.get("intent_signature")), str(x.get("pattern_key"))))
        negatives_list = sorted(negatives.values(), key=lambda x: (str(x.get("domain")), str(x.get("intent_signature")), str(x.get("signal_id"))))
        return candidates[: int(self.config.thresholds.max_candidate_patterns)], negatives_list[: int(self.config.thresholds.max_candidate_patterns)]

    def _score_and_admit_candidates(self, *, candidates: list[dict[str, Any]], state: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        admitted: list[dict[str, Any]] = []
        decisions: list[dict[str, Any]] = []
        anchor = str(state.get("last_update") or "") or None
        for c in candidates:
            success_count = int(c.get("success_count") or 0)
            failure_count = int(c.get("failure_count") or 0)
            semantic_success_rate = _clamp01(float(c.get("semantic_success_sum") or 0.0) / max(1, success_count))
            semantic_alignment = _clamp01(float(c.get("semantic_score_sum") or 0.0) / max(1, success_count))
            repeatability = _clamp01(min(1.0, success_count / 3.0))
            failure_risk = _clamp01(failure_count / max(1, success_count + failure_count))
            drift_scores = [float(v) for v in list(c.get("drift_scores") or []) if isinstance(v, (int, float))]
            drift_sensitivity = _clamp01(sum(drift_scores) / max(1, len(drift_scores))) if drift_scores else 0.0
            policy_compatible = int(c.get("policy_violation_sources") or 0) == 0
            trust_compatible = int(c.get("trust_violation_sources") or 0) == 0
            anti_bot_seen = int(c.get("anti_bot_sources") or 0) > 0
            evidence_strength = _clamp01(min(1.0, len(list(c.get("evidence_refs") or [])) / 4.0))
            quality_score = _clamp01(
                0.24 * repeatability
                + 0.20 * semantic_success_rate
                + 0.16 * semantic_alignment
                + 0.14 * evidence_strength
                + 0.12 * (1.0 if policy_compatible else 0.0)
                + 0.07 * (1.0 if trust_compatible else 0.0)
                + 0.07 * (0.0 if anti_bot_seen else 1.0)
                - 0.18 * failure_risk
                - 0.08 * drift_sensitivity
            )
            reasons: list[str] = []
            if success_count < int(self.config.thresholds.min_active_success_count):
                reasons.append("insufficient_repeat_success")
            if not policy_compatible or not trust_compatible or anti_bot_seen:
                reasons.append("unsafe_or_blocked_source_run")

            if (
                quality_score >= float(self.config.thresholds.min_active_quality_score)
                and success_count >= int(self.config.thresholds.min_active_success_count)
                and failure_risk <= float(self.config.thresholds.max_failure_risk_for_active)
                and drift_sensitivity <= float(self.config.thresholds.max_drift_sensitivity_for_active)
                and "unsafe_or_blocked_source_run" not in reasons
            ):
                admission_decision = "accept_active"
            elif quality_score >= float(self.config.thresholds.min_shadow_quality_score):
                admission_decision = "accept_shadow"
                if not reasons:
                    reasons.append("below_active_threshold")
            else:
                admission_decision = "reject"
                if not reasons:
                    reasons.append("quality_below_shadow_threshold")

            quality_metrics = {
                "success_count": success_count,
                "failure_count": failure_count,
                "semantic_success_rate": round(semantic_success_rate, 6),
                "semantic_alignment_score": round(semantic_alignment, 6),
                "repeatability_score": round(repeatability, 6),
                "failure_risk_score": round(failure_risk, 6),
                "quality_score": round(quality_score, 6),
                "confidence": round(_clamp01((repeatability + semantic_alignment + evidence_strength) / 3.0), 6),
            }
            skill = SkillRecord(
                skill_id="",
                skill_type=("atomic" if str(c.get("skill_type") or "atomic") == "atomic" else "composite"),
                domain=str(c.get("domain") or "mixed"),
                intent_signature=str(c.get("intent_signature") or "")[:240],
                preconditions={
                    "required_domain": str(c.get("domain") or "mixed"),
                    "requires_policy_wall_allow": True,
                    "requires_trust_gate_allow": True,
                    "requires_human_approval_if_step_requires_human": True,
                },
                postconditions={
                    "expected_output_keys": sorted(list((_as_dict(c.get("output_schema")).get("required_keys") or []))),
                    "expected_effect_or_semantic_success": True,
                },
                input_schema=_as_dict(c.get("input_schema")),
                output_schema=_as_dict(c.get("output_schema")),
                action_pattern=[dict(x) for x in list(c.get("action_pattern") or []) if isinstance(x, dict)],
                capability_sequence=[str(x) for x in list(c.get("capability_sequence") or [])],
                invariants=[
                    "must_not_bypass_planner_validation",
                    "must_not_bypass_executor_validation",
                    "must_not_bypass_policy_wall",
                    "must_not_bypass_trust_gate",
                ],
                idempotency_considerations={
                    "retry_safe": all("click" not in str(cap) and "upload" not in str(cap) for cap in list(c.get("capability_sequence") or [])),
                    "requires_confirmation_passthrough": True,
                },
                policy_trust_compatibility={
                    "policy_compatible": policy_compatible,
                    "trust_compatible": trust_compatible,
                    "anti_bot_seen": anti_bot_seen,
                    "safe_for_active_reuse": admission_decision == "accept_active",
                },
                evidence_refs=[dict(x) for x in list(c.get("evidence_refs") or []) if isinstance(x, dict)],
                provenance={
                    "source_runs": [str(state.get("session_id") or "unknown")],
                    "extraction_anchor_time": anchor,
                    "extraction_method": "phase52.execution_pattern_normalization",
                    "extraction_fingerprint": _fingerprint({"pattern_key": c.get("pattern_key"), "evidence_refs": c.get("evidence_refs")}),
                },
                quality_metrics=quality_metrics,
                drift_sensitivity={"sensitivity_score": round(drift_sensitivity, 6), "freshness_score": (1.0 if anchor else 0.5)},
                deprecation_status=("blocked" if "unsafe_or_blocked_source_run" in reasons else "active"),
                deprecation_reason=("unsafe_or_blocked_source_run" if "unsafe_or_blocked_source_run" in reasons else None),
                admission_status=("active" if admission_decision == "accept_active" else "shadow"),
                admission_reason=";".join(sorted(set(reasons))) if reasons else None,
                tags=sorted(set(_tokenize(str(c.get("intent_signature") or ""))))[:16],
            ).ensure_fingerprints()
            decisions.append(
                {
                    "skill_id": skill.skill_id,
                    "admission_decision": admission_decision,
                    "quality_score": quality_score,
                    "success_count": success_count,
                    "failure_risk_score": failure_risk,
                    "drift_sensitivity_score": drift_sensitivity,
                    "reasons": sorted(set(reasons)),
                    "record_fingerprint": skill.record_fingerprint,
                }
            )
            if admission_decision in {"accept_active", "accept_shadow"}:
                admitted.append(skill.model_dump(mode="json"))
        admitted.sort(key=lambda x: (str(x.get("admission_status") or "shadow"), str(x.get("skill_id") or "")))
        decisions.sort(key=lambda x: (str(x.get("admission_decision") or ""), str(x.get("skill_id") or "")))
        return admitted, {
            "decisions": decisions,
            "totals": {
                "candidate_count": len(candidates),
                "admitted_count": len(admitted),
                "active_count": sum(1 for x in admitted if x.get("admission_status") == "active"),
                "shadow_count": sum(1 for x in admitted if x.get("admission_status") == "shadow"),
                "rejected_count": sum(1 for x in decisions if x.get("admission_decision") == "reject"),
            },
        }

    def _merge_into_registry(self, registry_store: dict[str, Any] | None, skills: list[dict[str, Any]]) -> dict[str, Any]:
        store = SkillRegistryPhase52.normalize_store(registry_store)
        for row in list(skills or []):
            if not isinstance(row, dict):
                continue
            try:
                store = SkillRegistryPhase52.upsert_skill(store, row)
            except Exception:
                continue
        all_skills = [dict(x) for x in list(store.get("skills") or []) if isinstance(x, dict)]
        all_skills.sort(
            key=lambda x: (
                0 if x.get("admission_status") == "active" else 1,
                -_safe_float(((x.get("quality_metrics") or {}).get("quality_score")), 0.0),
                str(x.get("skill_id") or ""),
            )
        )
        store["skills"] = all_skills[: int(self.config.thresholds.max_registry_items)]
        return SkillRegistryPhase52.normalize_store(store)

    def _retrieve_skills_for_planner(
        self,
        *,
        registry_store: dict[str, Any],
        goal: str,
        domain: str,
        current_step: dict[str, Any] | None,
    ) -> dict[str, Any]:
        if not self._planner_retrieval_enabled():
            return {
                "summary_schema_version": self.SUMMARY_VERSION,
                "engine_version": self.VERSION,
                "enabled": False,
                "rollout_mode": self._rollout_mode(),
                "diagnostics": {"reason": "phase52_skill_retrieval_disabled"},
                "retrieved_skills": [],
                "ranked_candidates": [],
                "decision": {"selected_skill_id": None, "selection_mode": "disabled"},
            }
        normalized = SkillRegistryPhase52.normalize_store(registry_store)
        rows = [dict(x) for x in list(normalized.get("skills") or []) if isinstance(x, dict)]
        goal_tokens = set(_tokenize(goal))
        current_step = _as_dict(current_step)
        target_cap = str(current_step.get("capability") or "")
        step_domain = _domain_from_capability(target_cap) if target_cap else "mixed"
        target_param_keys = set([str(k) for k in _as_dict(current_step.get("parameters")).keys()])
        ranked: list[dict[str, Any]] = []
        for row in rows:
            if str(row.get("deprecation_status") or "active") != "active":
                continue
            if str(row.get("admission_status") or "shadow") == "shadow" and not (
                self._rollout_mode() in {"retrieve_and_rank", "retrieve_and_compose_suggestions"} or self.config.allow_shadow_reuse_advisory
            ):
                continue
            row_domain = str(row.get("domain") or "mixed")
            # Task domain may be a business domain (e.g., "job_apply"), so allow capability-derived domain too.
            if row_domain not in {str(domain), str(step_domain), "mixed"}:
                continue
            policy_meta = _as_dict(row.get("policy_trust_compatibility"))
            if not bool(policy_meta.get("policy_compatible", True)) or not bool(policy_meta.get("trust_compatible", True)):
                continue
            row_tokens = set(_tokenize(str(row.get("intent_signature") or ""))) | set(_tokenize(" ".join([str(t) for t in list(row.get("tags") or [])])))
            intent_similarity = _jaccard(goal_tokens, row_tokens)
            cap_seq = [str(x) for x in list(row.get("capability_sequence") or [])]
            cap_compat = 1.0 if (target_cap and target_cap in cap_seq) else (0.6 if not target_cap else 0.0)
            req_keys = set([str(x) for x in list((_as_dict(row.get("input_schema")).get("required_keys") or []))])
            schema_compat = 1.0 if (not req_keys or not target_param_keys or req_keys <= target_param_keys) else 0.5
            quality = _clamp01(((row.get("quality_metrics") or {}).get("quality_score")))
            freshness = _clamp01(1.0 - _safe_float(((row.get("drift_sensitivity") or {}).get("sensitivity_score")), 0.0))
            confidence = _clamp01(((row.get("quality_metrics") or {}).get("confidence")))
            semantic_align = _clamp01(((row.get("quality_metrics") or {}).get("semantic_alignment_score")))
            retrieval_score = _clamp01(
                0.28 * quality + 0.22 * intent_similarity + 0.15 * cap_compat + 0.13 * schema_compat + 0.12 * freshness + 0.10 * confidence
            )
            ranked.append(
                {
                    "skill_id": str(row.get("skill_id") or ""),
                    "version": int(row.get("version") or 1),
                    "admission_status": str(row.get("admission_status") or "shadow"),
                    "domain": row_domain,
                    "capability_sequence": cap_seq[:6],
                    "intent_similarity": round(intent_similarity, 6),
                    "capability_compatibility": round(cap_compat, 6),
                    "schema_compatibility": round(schema_compat, 6),
                    "quality_score": round(quality, 6),
                    "freshness_score": round(freshness, 6),
                    "confidence": round(confidence, 6),
                    "semantic_alignment_score": round(semantic_align, 6),
                    "retrieval_score": round(retrieval_score, 6),
                    "preconditions_ok": True,
                }
            )
        ranked.sort(key=lambda x: (-float(x.get("retrieval_score") or 0.0), str(x.get("skill_id") or "")))
        ranked = ranked[: int(self.config.thresholds.max_retrieval_candidates)]
        return {
            "summary_schema_version": self.SUMMARY_VERSION,
            "engine_version": self.VERSION,
            "enabled": True,
            "rollout_mode": self._rollout_mode(),
            "diagnostics": {
                "registry_fingerprint": str((((normalized.get("index") or {}).get("fingerprint")) or "")),
                "goal_token_count": len(goal_tokens),
            },
            "retrieved_skills": ranked,
            "ranked_candidates": ranked,
            "decision": {
                "selected_skill_id": (ranked[0]["skill_id"] if ranked else None),
                "selection_mode": ("guarded_reuse_candidate" if self._reuse_binding_enabled() else "advisory"),
            },
        }

    def _evaluate_skill_reuse_binding(
        self,
        *,
        registry_store: dict[str, Any],
        retrieval_summary: dict[str, Any] | None,
        step_capability: str,
        step_parameters: dict[str, Any],
        execution_result_payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        normalized = SkillRegistryPhase52.normalize_store(registry_store)
        selected_id = str((_as_dict(_as_dict(retrieval_summary).get("decision")).get("selected_skill_id") or ""))
        selected = SkillRegistryPhase52.get_skill(normalized, selected_id) if selected_id else None
        summary = {
            "summary_schema_version": self.SUMMARY_VERSION,
            "engine_version": self.VERSION,
            "enabled": self._planner_retrieval_enabled(),
            "rollout_mode": self._rollout_mode(),
            "skill_selected": bool(selected),
            "selected_skill_id": (selected_id or None),
            "selected_skill_version": (int(selected.get("version") or 1) if isinstance(selected, dict) else None),
            "binding_attempted": False,
            "binding_success": False,
            "binding_failure_reason": None,
            "preconditions_verified": False,
            "postconditions_verified": False,
            "execution_mode": ("guarded_template_reuse" if self._reuse_binding_enabled() else "advisory_only"),
            "fallback_to_legacy_planning": True,
        }
        if not isinstance(selected, dict):
            summary["binding_failure_reason"] = "no_skill_selected"
            return summary
        summary["binding_attempted"] = True
        cap_seq = [str(x) for x in list(selected.get("capability_sequence") or [])]
        if str(step_capability or "") not in cap_seq:
            summary["binding_failure_reason"] = "capability_sequence_incompatible"
            return summary
        pre = _as_dict(selected.get("preconditions"))
        policy_meta = _as_dict(selected.get("policy_trust_compatibility"))
        if not bool(pre.get("requires_policy_wall_allow", True)) or not bool(pre.get("requires_trust_gate_allow", True)):
            summary["binding_failure_reason"] = "invalid_skill_preconditions"
            return summary
        if not bool(policy_meta.get("policy_compatible", True)) or not bool(policy_meta.get("trust_compatible", True)):
            summary["binding_failure_reason"] = "policy_trust_incompatible"
            return summary
        req_keys = set([str(x) for x in list((_as_dict(selected.get("input_schema")).get("required_keys") or []))])
        if req_keys and not req_keys <= set([str(k) for k in dict(step_parameters or {}).keys()]):
            summary["binding_failure_reason"] = "input_schema_mismatch"
            return summary
        summary["preconditions_verified"] = True
        summary["binding_success"] = True
        summary["fallback_to_legacy_planning"] = True  # never bypass runtime path in Phase52
        bound_actions: list[dict[str, Any]] = []
        for action in list(selected.get("action_pattern") or []):
            if not isinstance(action, dict):
                continue
            bound_actions.append(
                {
                    "capability": str(action.get("capability") or ""),
                    "parameters": {str(k): copy.deepcopy(v) for k, v in dict(step_parameters or {}).items() if str(k) in set(_as_dict(action.get("parameter_schema")).get("required_keys") or [])} or dict(step_parameters or {}),
                }
            )
        summary["bound_action_sequence"] = bound_actions[:3]
        payload = _as_dict(execution_result_payload)
        post = _as_dict(selected.get("postconditions"))
        expected_keys = set([str(x) for x in list(post.get("expected_output_keys") or [])])
        result_keys = set([str(k) for k in payload.keys()])
        post_ok = (not expected_keys) or bool(expected_keys & result_keys)
        if bool(post.get("expected_effect_or_semantic_success", False)):
            post_ok = post_ok and bool(payload.get("semantic_success", True) or _as_dict(payload.get("state_diff_report")).get("effect_occurred"))
        summary["postconditions_verified"] = bool(post_ok)
        return summary

    def _compose_skill_suggestions(
        self,
        *,
        registry_store: dict[str, Any],
        retrieval_summary: dict[str, Any] | None,
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        if self._rollout_mode() not in {"retrieve_and_compose_suggestions", "planner_assisted_skill_reuse"}:
            return (
                {
                    "summary_schema_version": self.SUMMARY_VERSION,
                    "engine_version": self.VERSION,
                    "enabled": False,
                    "rollout_mode": self._rollout_mode(),
                    "composition_attempted": False,
                    "composition_valid": False,
                    "reason": "composition_mode_disabled",
                },
                [],
            )
        ranked = [r for r in list(_as_dict(retrieval_summary).get("ranked_candidates") or []) if isinstance(r, dict)]
        normalized = SkillRegistryPhase52.normalize_store(registry_store)
        if len(ranked) < 2:
            return (
                {
                    "summary_schema_version": self.SUMMARY_VERSION,
                    "engine_version": self.VERSION,
                    "enabled": True,
                    "rollout_mode": self._rollout_mode(),
                    "composition_attempted": True,
                    "composition_valid": False,
                    "reason": "insufficient_candidates",
                },
                [],
            )
        skill_a = SkillRegistryPhase52.get_skill(normalized, str(ranked[0].get("skill_id") or ""))
        skill_b = SkillRegistryPhase52.get_skill(normalized, str(ranked[1].get("skill_id") or ""))
        if not isinstance(skill_a, dict) or not isinstance(skill_b, dict):
            return (
                {
                    "summary_schema_version": self.SUMMARY_VERSION,
                    "engine_version": self.VERSION,
                    "enabled": True,
                    "rollout_mode": self._rollout_mode(),
                    "composition_attempted": True,
                    "composition_valid": False,
                    "reason": "component_lookup_failed",
                },
                [],
            )
        reasons: list[str] = []
        comp_len = len(list(skill_a.get("capability_sequence") or [])) + len(list(skill_b.get("capability_sequence") or []))
        if comp_len > int(self.config.thresholds.max_composition_length):
            reasons.append("composition_length_cap_exceeded")
        a_out = set([str(x) for x in list((_as_dict(skill_a.get("output_schema")).get("required_keys") or []))])
        b_in = set([str(x) for x in list((_as_dict(skill_b.get("input_schema")).get("required_keys") or []))])
        if b_in and not (a_out & b_in):
            reasons.append("schema_incompatible")
        domain_a = str(skill_a.get("domain") or "mixed")
        domain_b = str(skill_b.get("domain") or "mixed")
        if len(set([d for d in [domain_a, domain_b] if d != "mixed"])) > 1:
            reasons.append("domain_transition_not_allowed")
        if not bool((_as_dict(skill_a.get("idempotency_considerations")).get("retry_safe", True))) or not bool(
            (_as_dict(skill_b.get("idempotency_considerations")).get("retry_safe", True))
        ):
            reasons.append("idempotency_risk")
        if reasons:
            return (
                {
                    "summary_schema_version": self.SUMMARY_VERSION,
                    "engine_version": self.VERSION,
                    "enabled": True,
                    "rollout_mode": self._rollout_mode(),
                    "composition_attempted": True,
                    "composition_valid": False,
                    "reason": ";".join(sorted(set(reasons))),
                    "component_skills": [skill_a.get("skill_id"), skill_b.get("skill_id")],
                },
                [],
            )
        composite = SkillRecord(
            skill_id="",
            skill_type="composite",
            domain=(domain_a if domain_a == domain_b else "mixed"),
            intent_signature=f"composed:{skill_a.get('intent_signature')}+{skill_b.get('intent_signature')}"[:240],
            preconditions={"component_skill_ids": [skill_a.get("skill_id"), skill_b.get("skill_id")], "requires_policy_wall_allow": True, "requires_trust_gate_allow": True},
            postconditions={"expected_output_keys": sorted(list((_as_dict(skill_b.get("postconditions")).get("expected_output_keys") or []))), "expected_effect_or_semantic_success": True},
            input_schema=_as_dict(skill_a.get("input_schema")),
            output_schema=_as_dict(skill_b.get("output_schema")),
            action_pattern=[*list(skill_a.get("action_pattern") or []), *list(skill_b.get("action_pattern") or [])][: int(self.config.thresholds.max_composition_length)],
            capability_sequence=[*list(skill_a.get("capability_sequence") or []), *list(skill_b.get("capability_sequence") or [])][: int(self.config.thresholds.max_composition_length)],
            invariants=["composed_v1_deterministic", "must_not_bypass_policy_wall", "must_not_bypass_trust_gate"],
            idempotency_considerations={"retry_safe": True, "composition_length": comp_len},
            policy_trust_compatibility={"policy_compatible": True, "trust_compatible": True, "safe_for_active_reuse": False},
            evidence_refs=[{"source": "phase52_composition_validator", "component_skills": [skill_a.get("skill_id"), skill_b.get("skill_id")], "compatibility_evidence": "schema+domain+caps"}],
            provenance={"source_runs": [], "extraction_method": "phase52.safe_composition_v1", "composition_rationale": "top_ranked_compatible_pair"},
            quality_metrics={"quality_score": round(_clamp01((_safe_float(((skill_a.get("quality_metrics") or {}).get("quality_score")), 0.0) + _safe_float(((skill_b.get("quality_metrics") or {}).get("quality_score")), 0.0)) / 2.0), 6)},
            drift_sensitivity={"sensitivity_score": round(_clamp01((_safe_float(((skill_a.get("drift_sensitivity") or {}).get("sensitivity_score")), 0.0) + _safe_float(((skill_b.get("drift_sensitivity") or {}).get("sensitivity_score")), 0.0)) / 2.0), 6)},
            admission_status="shadow",
            admission_reason="composite_suggestion_v1",
            tags=sorted(set([*list(skill_a.get("tags") or []), *list(skill_b.get("tags") or []), "composed"]))[:16],
        ).ensure_fingerprints()
        return (
            {
                "summary_schema_version": self.SUMMARY_VERSION,
                "engine_version": self.VERSION,
                "enabled": True,
                "rollout_mode": self._rollout_mode(),
                "composition_attempted": True,
                "composition_valid": True,
                "reason": "compatible",
                "component_skills": [skill_a.get("skill_id"), skill_b.get("skill_id")],
                "composite_skill_id": composite.skill_id,
                "composition_rationale": "top_ranked_compatible_pair",
            },
            [composite.model_dump(mode="json")],
        )

    def _synthesize_api_skill(self, *, registry_store: dict[str, Any], admitted_skills: list[dict[str, Any]]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        summary = {
            "summary_schema_version": self.SUMMARY_VERSION,
            "engine_version": self.VERSION,
            "enabled": bool(self.config.enabled and self.config.allow_api_synthesis),
            "synthesis_applied": False,
            "synthesis_block_reason": None,
            "contract_verification_status": "not_attempted",
            "candidate_skill_id": None,
        }
        if not (self.config.enabled and self.config.allow_api_synthesis):
            summary["synthesis_block_reason"] = "api_synthesis_disabled"
            summary["contract_verification_status"] = "disabled"
            return summary, []
        pool = [dict(x) for x in list(admitted_skills or []) if isinstance(x, dict)] or [dict(x) for x in list(SkillRegistryPhase52.normalize_store(registry_store).get("skills") or []) if isinstance(x, dict)]
        pool.sort(key=lambda x: (-_safe_float(((x.get("quality_metrics") or {}).get("quality_score")), 0.0), str(x.get("skill_id") or "")))
        candidate = pool[0] if pool else None
        if not isinstance(candidate, dict):
            summary["synthesis_block_reason"] = "no_candidate_skill"
            return summary, []
        summary["candidate_skill_id"] = str(candidate.get("skill_id") or "")
        caps = [str(x) for x in list(candidate.get("capability_sequence") or [])]
        unknown = [c for c in caps if c not in _known_capabilities()]
        if unknown:
            summary["synthesis_block_reason"] = "unknown_contract"
            summary["contract_verification_status"] = "unknown_contract"
            summary["unknown_capabilities"] = unknown
            return summary, []
        if int(((candidate.get("quality_metrics") or {}).get("success_count")) or 0) < int(self.config.thresholds.min_api_synthesis_evidence_count):
            summary["synthesis_block_reason"] = "insufficient_evidence"
            summary["contract_verification_status"] = "verified_contract_insufficient_evidence"
            return summary, []
        out_schema = _as_dict(candidate.get("output_schema"))
        if not str(out_schema.get("schema_fingerprint") or ""):
            summary["synthesis_block_reason"] = "unstable_or_missing_response_schema"
            summary["contract_verification_status"] = "verified_contract_unstable_schema"
            return summary, []
        synthesized = SkillRecord(
            skill_id="",
            skill_type="api_synthesized",
            domain=("api" if str(candidate.get("domain") or "") in {"api", "cli"} else str(candidate.get("domain") or "mixed")),
            intent_signature=f"api_synthesized:{candidate.get('intent_signature')}"[:240],
            preconditions={"requires_policy_wall_allow": True, "requires_trust_gate_allow": True, "contract_verification_status": "verified", "source_skill_id": str(candidate.get("skill_id") or "")},
            postconditions=_as_dict(candidate.get("postconditions")),
            input_schema=_as_dict(candidate.get("input_schema")),
            output_schema=out_schema,
            action_pattern=[dict(x) for x in list(candidate.get("action_pattern") or []) if isinstance(x, dict)],
            capability_sequence=caps,
            invariants=["api_synthesis_from_validated_contracts_only", "no_hallucinated_capabilities", "runtime_validation_required"],
            idempotency_considerations={"retry_safe": bool((_as_dict(candidate.get("idempotency_considerations")).get("retry_safe", False)))},
            policy_trust_compatibility={"policy_compatible": True, "trust_compatible": True, "safe_for_active_reuse": False},
            evidence_refs=[{"source": "phase52_api_synthesis", "source_skill_id": str(candidate.get("skill_id") or ""), "schema_fingerprint": str(out_schema.get("schema_fingerprint") or ""), "contract_verification_status": "verified"}],
            provenance={"source_runs": list((_as_dict(candidate.get("provenance")).get("source_runs") or [])), "extraction_method": "phase52.api_synthesis_from_observed_patterns", "source_skill_id": str(candidate.get("skill_id") or "")},
            quality_metrics={**_as_dict(candidate.get("quality_metrics")), "quality_score": round(_clamp01(_safe_float((candidate.get("quality_metrics") or {}).get("quality_score"), 0.0) * 0.95), 6)},
            drift_sensitivity=_as_dict(candidate.get("drift_sensitivity")),
            admission_status="shadow",
            admission_reason="api_synthesized_shadow_until_runtime_validation",
            tags=sorted(set([*list(candidate.get("tags") or []), "api_synthesized"]))[:16],
        ).ensure_fingerprints()
        summary.update(
            {
                "synthesis_applied": True,
                "synthesis_block_reason": None,
                "contract_verification_status": "verified",
                "synthesized_skill_id": synthesized.skill_id,
                "source_skill_id": str(candidate.get("skill_id") or ""),
            }
        )
        return summary, [synthesized.model_dump(mode="json")]

    def planner_phase52_context(self, *, state: dict[str, Any], plan: Any) -> dict[str, Any]:  # noqa: ANN401
        memory_context = _as_dict(state.get("memory_context"))
        registry_key = str(self.config.registry_memory_context_key)
        registry_store = SkillRegistryPhase52.normalize_store(memory_context.get(registry_key))
        step_dict: dict[str, Any] | None = None
        if hasattr(plan, "current_step") and getattr(plan, "current_step") is not None:
            step = getattr(plan, "current_step")
            step_dict = {"capability": getattr(step, "capability", None), "parameters": _as_dict(getattr(step, "parameters", None))}
        retrieval_verbose = self._retrieve_skills_for_planner(registry_store=registry_store, goal=str(state.get("goal") or ""), domain=str(state.get("domain") or "unknown"), current_step=step_dict)
        composition_verbose, composite_suggestions = self._compose_skill_suggestions(registry_store=registry_store, retrieval_summary=retrieval_verbose)
        planner_summary_verbose = {
            "summary_schema_version": self.SUMMARY_VERSION,
            "engine_version": self.VERSION,
            "enabled": bool(self._planner_retrieval_enabled()),
            "rollout_mode": self._rollout_mode(),
            "config_fingerprint": self.config.config_fingerprint(),
            "diagnostics": {"registry_key": registry_key, "registry_fingerprint": str((((registry_store.get("index") or {}).get("fingerprint")) or ""))},
            "totals": {
                "registry_active_count": int((((registry_store.get("index") or {}).get("active_count")) or 0)),
                "registry_shadow_count": int((((registry_store.get("index") or {}).get("shadow_count")) or 0)),
                "retrieval_count": len(list(_as_dict(retrieval_verbose).get("ranked_candidates") or [])),
                "composite_suggestion_count": len(composite_suggestions),
            },
            "decision": _as_dict(retrieval_verbose.get("decision")),
        }
        planner_summary_verbose["summary_fingerprint"] = _fingerprint(planner_summary_verbose)
        return {
            "registry_store": registry_store,
            "skill_retrieval_summary_verbose": retrieval_verbose,
            "skill_retrieval_summary_compact": self.compact_summary_for_payload(retrieval_verbose),
            "skill_composition_summary_verbose": composition_verbose,
            "skill_composition_summary_compact": self.compact_summary_for_payload(composition_verbose),
            "planner_phase52_summary_verbose": planner_summary_verbose,
            "planner_phase52_summary_compact": self.compact_summary_for_payload(planner_summary_verbose),
            "composite_skill_suggestions": composite_suggestions,
        }

    def process_execution_feedback(
        self,
        *,
        state: dict[str, Any],
        capability: str,
        parameters: dict[str, Any],
        execution_result_payload: dict[str, Any],
        execution_success: bool,
    ) -> dict[str, Any]:
        memory_context = _as_dict(state.get("memory_context"))
        registry_key = str(self.config.registry_memory_context_key)
        registry_store = SkillRegistryPhase52.normalize_store(memory_context.get(registry_key))
        observed = self._normalize_execution_history(state)
        observed = self._append_current_execution_observation(observed, state=state, capability=capability, parameters=parameters, execution_result_payload=execution_result_payload, execution_success=execution_success)
        candidates, negative_signals = self._extract_candidate_skills(observed=observed, state=state)
        admitted, admission_details = self._score_and_admit_candidates(candidates=candidates, state=state)
        registry_store = self._merge_into_registry(registry_store, admitted)
        retrieval_verbose = self._retrieve_skills_for_planner(registry_store=registry_store, goal=str(state.get("goal") or ""), domain=str(state.get("domain") or "unknown"), current_step={"capability": capability, "parameters": dict(parameters or {})})
        reuse_verbose = self._evaluate_skill_reuse_binding(registry_store=registry_store, retrieval_summary=retrieval_verbose, step_capability=capability, step_parameters=parameters, execution_result_payload=execution_result_payload)
        composition_verbose, composite_suggestions = self._compose_skill_suggestions(registry_store=registry_store, retrieval_summary=retrieval_verbose)
        if composite_suggestions:
            registry_store = self._merge_into_registry(registry_store, composite_suggestions)
        api_verbose, api_skills = self._synthesize_api_skill(registry_store=registry_store, admitted_skills=[*admitted, *composite_suggestions])
        if api_skills:
            registry_store = self._merge_into_registry(registry_store, api_skills)
        extraction_verbose = {
            "summary_schema_version": self.SUMMARY_VERSION,
            "engine_version": self.VERSION,
            "enabled": bool(self.config.enabled),
            "rollout_mode": self._rollout_mode(),
            "config_fingerprint": self.config.config_fingerprint(),
            "totals": {"observed_steps": len(observed), "candidate_skill_count": len(candidates), "negative_signal_count": len(negative_signals)},
            "candidates": candidates,
            "negative_skill_signals": negative_signals,
        }
        extraction_verbose["summary_fingerprint"] = _fingerprint(extraction_verbose)
        admission_verbose = {
            "summary_schema_version": self.SUMMARY_VERSION,
            "engine_version": self.VERSION,
            "enabled": bool(self.config.enabled),
            "rollout_mode": self._rollout_mode(),
            "config_fingerprint": self.config.config_fingerprint(),
            "totals": _as_dict(admission_details.get("totals")),
            "decisions": list(admission_details.get("decisions") or []),
        }
        admission_verbose["summary_fingerprint"] = _fingerprint(admission_verbose)
        api_verbose = {**_as_dict(api_verbose), "summary_schema_version": self.SUMMARY_VERSION, "engine_version": self.VERSION, "rollout_mode": self._rollout_mode(), "config_fingerprint": self.config.config_fingerprint()}
        api_verbose["summary_fingerprint"] = _fingerprint(api_verbose)
        return {
            "registry_key": registry_key,
            "registry_store": registry_store,
            "skill_extraction_summary_verbose": extraction_verbose,
            "skill_extraction_summary_compact": self.compact_summary_for_payload(extraction_verbose),
            "skill_admission_summary_verbose": admission_verbose,
            "skill_admission_summary_compact": self.compact_summary_for_payload(admission_verbose),
            "skill_retrieval_summary_verbose": retrieval_verbose,
            "skill_retrieval_summary_compact": self.compact_summary_for_payload(retrieval_verbose),
            "skill_reuse_summary_verbose": reuse_verbose,
            "skill_reuse_summary_compact": self.compact_summary_for_payload(reuse_verbose),
            "skill_composition_summary_verbose": composition_verbose,
            "skill_composition_summary_compact": self.compact_summary_for_payload(composition_verbose),
            "api_synthesis_summary_verbose": api_verbose,
            "api_synthesis_summary_compact": self.compact_summary_for_payload(api_verbose),
            "diagnostics": {
                "registry_fingerprint": str((((registry_store.get("index") or {}).get("fingerprint")) or "")),
                "composite_suggestions_count": len(composite_suggestions),
                "api_synthesized_count": len(api_skills),
            },
        }
