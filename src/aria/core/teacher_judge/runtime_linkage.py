"""Runtime teacher/judge trigger summaries and linkage helpers (Phase D)."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from aria.core.schemas.execution import (
    DecisionContextSummary,
    EvidenceBundleRef,
    TeacherCritiqueConsumptionRecord,
    TeacherTriggerSummary,
)
from aria.core.teacher_judge.trigger_policy import TeacherTriggerDecision


def _stable_short_hash(payload: Any) -> str:  # noqa: ANN401
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _coerce_str(value: Any) -> str | None:  # noqa: ANN401
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _coerce_bool(value: Any) -> bool | None:  # noqa: ANN401
    if isinstance(value, bool):
        return value
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return bool(value)
    text = str(value).strip().lower()
    if text in {"true", "1", "yes", "y"}:
        return True
    if text in {"false", "0", "no", "n"}:
        return False
    return None


def extract_teacher_judge_refs(payload: dict[str, Any] | None) -> dict[str, Any]:
    """Extract teacher/judge linkage IDs and usage flags from runtime payload."""
    p = dict(payload or {})
    nested_candidates: list[dict[str, Any]] = []
    for key in ("teacher_judge", "teacher_judge_summary", "teacher_feedback", "learning", "metadata"):
        item = p.get(key)
        if isinstance(item, dict):
            nested_candidates.append(item)

    def _lookup(*keys: str) -> str | None:
        for key in keys:
            value = _coerce_str(p.get(key))
            if value:
                return value
            for nested in nested_candidates:
                value = _coerce_str(nested.get(key))
                if value:
                    return value
        return None

    def _lookup_bool(*keys: str) -> bool | None:
        for key in keys:
            value = _coerce_bool(p.get(key))
            if value is not None:
                return value
            for nested in nested_candidates:
                value = _coerce_bool(nested.get(key))
                if value is not None:
                    return value
        return None

    applied_suggestion_ids_raw = p.get("teacher_applied_suggestion_ids")
    if not isinstance(applied_suggestion_ids_raw, list):
        for nested in nested_candidates:
            if isinstance(nested.get("teacher_applied_suggestion_ids"), list):
                applied_suggestion_ids_raw = nested.get("teacher_applied_suggestion_ids")
                break
    applied_suggestion_ids = [str(x).strip() for x in (applied_suggestion_ids_raw or []) if str(x).strip()]

    return {
        "teacher_request_id": _lookup("teacher_request_id", "teacher_request_ref"),
        "teacher_critique_id": _lookup("teacher_critique_id", "teacher_critique_ref"),
        "judge_verdict_id": _lookup("judge_verdict_id", "judge_verdict_ref"),
        "consumed_by_brain": _lookup_bool("teacher_consumed_by_brain", "consumed_by_brain"),
        "consumed_by_executor_policy": _lookup_bool("teacher_consumed_by_executor_policy", "consumed_by_executor_policy"),
        "judge_required": _lookup_bool("teacher_judge_required", "judge_required"),
        "outcome_after_apply": _lookup(
            "teacher_outcome_after_apply",
            "teacher_apply_outcome",
            "outcome_after_apply",
        ),
        "applied_suggestion_ids": applied_suggestion_ids,
    }


def build_teacher_trigger_summary(
    *,
    decision: TeacherTriggerDecision,
    trace_id: str,
    run_id: str,
    step_id: str,
    evidence_bundle_refs: list[EvidenceBundleRef] | None = None,
    decision_contexts: list[DecisionContextSummary] | None = None,
    refs: dict[str, Any] | None = None,
) -> TeacherTriggerSummary:
    """Build a typed summary of teacher-trigger evaluation with linkage refs (if available)."""
    ref_payload = dict(refs or {})
    decision_ids = [d.decision_id for d in (decision_contexts or []) if isinstance(d, DecisionContextSummary) and d.decision_id]
    bundle_ids = [r.evidence_bundle_id for r in (evidence_bundle_refs or []) if isinstance(r, EvidenceBundleRef)]
    trigger_seed = {
        "trace_id": trace_id,
        "run_id": run_id,
        "step_id": step_id,
        "selected_reason": decision.selected_trigger_reason,
        "reason_codes": list(decision.trigger_reason_codes or []),
        "bundle_ids": bundle_ids,
        "decision_ids": decision_ids,
    }
    return TeacherTriggerSummary(
        should_trigger=bool(decision.should_trigger),
        trigger_reason_codes=list(decision.trigger_reason_codes or []),
        selected_trigger_reason=decision.selected_trigger_reason,
        suppressed_by_backoff=bool(decision.suppressed_by_backoff),
        suppressed_by_run_limit=bool(decision.suppressed_by_run_limit),
        confidence=float(decision.confidence),
        diagnostics=dict(decision.diagnostics or {}),
        trigger_event_id=f"ttrg_{_stable_short_hash(trigger_seed)}",
        evidence_bundle_refs=list(evidence_bundle_refs or []),
        decision_ids=decision_ids,
        teacher_request_id=_coerce_str(ref_payload.get("teacher_request_id")),
        teacher_critique_id=_coerce_str(ref_payload.get("teacher_critique_id")),
        judge_verdict_id=_coerce_str(ref_payload.get("judge_verdict_id")),
    )


def build_teacher_critique_consumption_record(
    *,
    trigger_summary: TeacherTriggerSummary,
    refs: dict[str, Any],
    judge_required: bool,
    decision_contexts: list[DecisionContextSummary] | None = None,
) -> TeacherCritiqueConsumptionRecord | None:
    """Build linkage record when teacher/judge IDs are available in runtime payload."""
    teacher_request_id = _coerce_str(refs.get("teacher_request_id")) or trigger_summary.teacher_request_id
    teacher_critique_id = _coerce_str(refs.get("teacher_critique_id")) or trigger_summary.teacher_critique_id
    if not teacher_request_id or not teacher_critique_id:
        return None
    decision_ids = [d.decision_id for d in (decision_contexts or []) if isinstance(d, DecisionContextSummary) and d.decision_id]
    consumed_by_brain = bool(refs.get("consumed_by_brain")) if refs.get("consumed_by_brain") is not None else False
    consumed_by_executor = (
        bool(refs.get("consumed_by_executor_policy")) if refs.get("consumed_by_executor_policy") is not None else False
    )
    outcome_after_apply = _coerce_str(refs.get("outcome_after_apply")) or "inconclusive"
    applied_suggestion_ids = [str(x).strip() for x in (refs.get("applied_suggestion_ids") or []) if str(x).strip()]
    return TeacherCritiqueConsumptionRecord(
        teacher_request_id=teacher_request_id,
        teacher_critique_id=teacher_critique_id,
        trigger_reason=trigger_summary.selected_trigger_reason or "runtime_teacher_trigger",
        evidence_bundle_refs_shown_to_teacher=list(trigger_summary.evidence_bundle_refs),
        consumed_by_brain=consumed_by_brain,
        consumed_by_executor_policy=consumed_by_executor,
        affected_decision_ids=decision_ids,
        applied_suggestion_ids=applied_suggestion_ids,
        outcome_after_apply=outcome_after_apply,
        judge_verdict_id=_coerce_str(refs.get("judge_verdict_id")) or trigger_summary.judge_verdict_id,
        judge_required=bool(judge_required),
    )

