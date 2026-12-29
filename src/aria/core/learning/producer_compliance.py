"""Producer telemetry compliance scoring for cause-rich learning contracts."""

from __future__ import annotations

from typing import Any

from aria.core.schemas.execution import (
    DecisionContextSummary,
    EvidenceBundleRef,
    ProducerComplianceSummary,
    RootCauseFeatures,
)


def _has_structured_value(value: Any, model_cls: type) -> bool:  # noqa: ANN401
    if value is None:
        return False
    if isinstance(value, model_cls):
        return True
    if isinstance(value, dict):
        try:
            model_cls.model_validate(value)
        except Exception:  # noqa: BLE001
            return False
        return True
    return False


def evaluate_producer_compliance(
    *,
    producer_name: str,
    payload: dict[str, Any] | None = None,
    contract_version: str = "learning_plane.v1",
    supports_teacher_trigger_trace: bool = False,
    supports_learning_effect_trace: bool = False,
) -> ProducerComplianceSummary:
    """Evaluate producer compliance based on presence/shape of core fields."""
    p = dict(payload or {})
    supports_evidence = _has_structured_value(p.get("evidence_bundle_ref"), EvidenceBundleRef)
    supports_decision = _has_structured_value(p.get("decision_context_summary"), DecisionContextSummary)
    supports_root_cause = _has_structured_value(p.get("root_cause_features"), RootCauseFeatures)

    score = (
        0.35 * float(supports_evidence)
        + 0.25 * float(supports_decision)
        + 0.25 * float(supports_root_cause)
        + 0.075 * float(bool(supports_teacher_trigger_trace))
        + 0.075 * float(bool(supports_learning_effect_trace))
    )
    score = round(min(1.0, max(0.0, score)), 4)

    notes: list[str] = []
    if not supports_evidence:
        notes.append("missing_evidence_bundle_ref")
    if not supports_decision:
        notes.append("missing_decision_context_summary")
    if not supports_root_cause:
        notes.append("missing_root_cause_features")
    if not supports_teacher_trigger_trace:
        notes.append("teacher_trigger_trace_not_supported")
    if not supports_learning_effect_trace:
        notes.append("learning_effect_trace_not_supported")

    return ProducerComplianceSummary(
        producer_name=producer_name,
        contract_version=contract_version,
        supports_evidence_bundle_ref=supports_evidence,
        supports_decision_context_summary=supports_decision,
        supports_root_cause_features=supports_root_cause,
        supports_teacher_trigger_trace=bool(supports_teacher_trigger_trace),
        supports_learning_effect_trace=bool(supports_learning_effect_trace),
        compliance_score=score,
        notes=notes,
    )

