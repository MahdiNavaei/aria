"""Learning effect tracking helpers (prove whether retrieved guidance helped)."""

from __future__ import annotations

import re
from typing import Any

from aria.core.schemas.execution import EvidenceBundleRef, LearningEffectRecord


def normalize_error_signature(value: str | None) -> str | None:
    """Normalize noisy error text into a stable comparison signature."""
    if value is None:
        return None
    raw = str(value).strip().lower()
    if not raw:
        return None
    raw = raw.splitlines()[0]
    raw = re.sub(r"0x[0-9a-f]+", "0xhex", raw)
    raw = re.sub(r"\b[0-9a-f]{8,}\b", "hex", raw)
    raw = re.sub(r"\b\d+\b", "n", raw)
    raw = re.sub(r"\s+", " ", raw).strip()
    return raw[:200] or None


def infer_learning_effect_verdict(
    *,
    before_signature: str | None,
    after_signature: str | None,
    same_condition_repeat_count: int,
    applied: bool,
    outcome_success: bool | None = None,
) -> tuple[str, str]:
    """Classify learning effect using deterministic rules."""
    same_signature = bool(before_signature and after_signature and before_signature == after_signature)
    if not applied:
        return "inconclusive", "learning_not_applied"
    if outcome_success is True:
        return "improved", "failure_to_success_transition"
    if outcome_success is False:
        repeats = int(same_condition_repeat_count)
        if same_signature and repeats >= 1:
            return "regressed", "same_error_signature_repeated"
        if repeats >= 2:
            return "regressed", "repeated_failure_signature"
        if before_signature and after_signature and before_signature != after_signature:
            return "regressed", "failure_signature_changed_but_unsuccessful"
        if before_signature or after_signature:
            return "regressed", "applied_but_failed"
        return "regressed", "failure_after_apply_no_signature"
    if before_signature and after_signature and before_signature == after_signature:
        if same_condition_repeat_count > 0:
            return "regressed", "same_error_signature_repeated"
        return "inconclusive", "same_signature_no_repeat_evidence"
    if before_signature and after_signature and before_signature != after_signature:
        if outcome_success is False:
            return "inconclusive", "signature_changed_without_success_signal"
        return "improved", "error_signature_changed"
    return "inconclusive", "insufficient_effect_data"


def build_learning_effect_record(
    *,
    learning_source: str,
    learning_item_id: str,
    retrieved_at_step_id: str | None = None,
    applied_at_decision_id: str | None = None,
    error_signature_before: str | None = None,
    error_signature_after: str | None = None,
    same_condition_repeat_count: int = 0,
    outcome_success: bool | None = None,
    applied: bool = True,
    confidence_delta: float = 0.0,
    evidence_bundle_refs: list[EvidenceBundleRef] | None = None,
) -> LearningEffectRecord:
    """Create a normalized `LearningEffectRecord` with deterministic verdict classification."""
    before_norm = normalize_error_signature(error_signature_before)
    after_norm = normalize_error_signature(error_signature_after)
    verdict, verdict_reason = infer_learning_effect_verdict(
        before_signature=before_norm,
        after_signature=after_norm,
        same_condition_repeat_count=int(same_condition_repeat_count),
        applied=bool(applied),
        outcome_success=outcome_success,
    )
    return LearningEffectRecord(
        learning_source=learning_source,
        learning_item_id=learning_item_id,
        retrieved_at_step_id=retrieved_at_step_id,
        applied_at_decision_id=applied_at_decision_id,
        error_signature_before=before_norm,
        error_signature_after=after_norm,
        before_signature_available=before_norm is not None,
        after_signature_available=after_norm is not None,
        same_condition_repeat_count=int(same_condition_repeat_count),
        effect_verdict=verdict,
        effect_verdict_reason=verdict_reason,
        confidence_delta=float(confidence_delta),
        evidence_bundle_refs=list(evidence_bundle_refs or []),
    )


def learning_effect_summary(record: LearningEffectRecord | dict[str, Any] | None) -> dict[str, Any]:
    """Produce compact summary for payload/result metadata."""
    if record is None:
        return {}
    rec = record if isinstance(record, LearningEffectRecord) else LearningEffectRecord.model_validate(record)
    return {
        "learning_source": rec.learning_source,
        "learning_item_id": rec.learning_item_id,
        "effect_verdict": rec.effect_verdict,
        "effect_verdict_reason": rec.effect_verdict_reason,
        "before_signature_available": bool(rec.before_signature_available),
        "after_signature_available": bool(rec.after_signature_available),
        "same_condition_repeat_count": rec.same_condition_repeat_count,
        "confidence_delta": rec.confidence_delta,
        "has_evidence_refs": bool(rec.evidence_bundle_refs),
        "evidence_bundle_count": len(rec.evidence_bundle_refs),
    }
