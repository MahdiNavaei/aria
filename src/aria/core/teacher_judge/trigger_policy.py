"""Trigger policy for teacher critique (critique-only, no tool access)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class TeacherTriggerInputs(BaseModel):
    """Inputs used to decide whether Teacher should be invoked."""

    selection_confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    decision_confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    high_risk_action: bool = False
    same_typed_failure_repeat_count: int = 0
    same_error_signature_repeat_count: int = 0
    retries_exhausted_soon: bool = False
    state_sufficiency_verdict: str | None = None
    state_sufficiency_insufficient_streak: int = 0
    effect_observed: bool | None = None
    action_expected_to_change_state: bool = False
    root_cause_classification_confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    teacher_trigger_backoff_active: bool = False
    previous_teacher_triggers_in_run: int = 0
    max_teacher_triggers_per_run: int = 3


class TeacherTriggerDecision(BaseModel):
    """Structured outcome of teacher-trigger evaluation."""

    should_trigger: bool = False
    trigger_reason_codes: list[str] = Field(default_factory=list)
    selected_trigger_reason: str | None = None
    suppressed_by_backoff: bool = False
    suppressed_by_run_limit: bool = False
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    diagnostics: dict[str, Any] = Field(default_factory=dict)


def evaluate_teacher_trigger(inputs: TeacherTriggerInputs) -> TeacherTriggerDecision:
    """Evaluate deterministic trigger conditions for critique-only teacher intervention."""
    reasons: list[str] = []

    if inputs.selection_confidence is not None and inputs.selection_confidence < 0.55:
        reasons.append("low_selection_confidence")

    if inputs.same_typed_failure_repeat_count >= 2:
        reasons.append("repeated_typed_failure")

    if inputs.same_error_signature_repeat_count >= 2:
        reasons.append("repeated_error_signature")

    if inputs.high_risk_action:
        dec_conf = inputs.decision_confidence if inputs.decision_confidence is not None else 1.0
        if dec_conf < 0.70:
            reasons.append("high_risk_low_confidence")

    if (
        str(inputs.state_sufficiency_verdict or "").upper() == "INSUFFICIENT"
        and int(inputs.state_sufficiency_insufficient_streak) >= 2
    ):
        reasons.append("state_sufficiency_insufficient_streak")

    if (
        inputs.action_expected_to_change_state
        and inputs.effect_observed is False
    ):
        reasons.append("no_observed_effect")

    if (
        inputs.root_cause_classification_confidence is not None
        and inputs.root_cause_classification_confidence < 0.50
        and inputs.retries_exhausted_soon
    ):
        reasons.append("low_root_cause_confidence_near_exhaustion")

    suppressed_backoff = bool(inputs.teacher_trigger_backoff_active)
    suppressed_run_limit = int(inputs.previous_teacher_triggers_in_run) >= int(inputs.max_teacher_triggers_per_run)

    should = bool(reasons) and not suppressed_backoff and not suppressed_run_limit
    selected = reasons[0] if should and reasons else None

    # Confidence is bounded and monotonic with evidence count.
    evidence_count = len(reasons)
    confidence = min(1.0, 0.25 + 0.15 * evidence_count) if should else (0.2 if reasons else 0.0)

    return TeacherTriggerDecision(
        should_trigger=should,
        trigger_reason_codes=reasons,
        selected_trigger_reason=selected,
        suppressed_by_backoff=suppressed_backoff,
        suppressed_by_run_limit=suppressed_run_limit,
        confidence=confidence,
        diagnostics={
            "selection_confidence": inputs.selection_confidence,
            "decision_confidence": inputs.decision_confidence,
            "same_typed_failure_repeat_count": inputs.same_typed_failure_repeat_count,
            "same_error_signature_repeat_count": inputs.same_error_signature_repeat_count,
            "state_sufficiency_verdict": inputs.state_sufficiency_verdict,
            "state_sufficiency_insufficient_streak": inputs.state_sufficiency_insufficient_streak,
            "effect_observed": inputs.effect_observed,
            "action_expected_to_change_state": inputs.action_expected_to_change_state,
            "root_cause_classification_confidence": inputs.root_cause_classification_confidence,
            "retries_exhausted_soon": inputs.retries_exhausted_soon,
        },
    )

