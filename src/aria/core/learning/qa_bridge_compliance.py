"""Helpers to make QA/custom bridges emit contract-compliant learning-plane payloads."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from aria.core.artifacts.evidence_bundle import write_evidence_bundle
from aria.core.learning.producer_compliance import evaluate_producer_compliance
from aria.core.schemas.execution import DecisionContextSummary, RootCauseFeatures


def _as_decision_context(value: DecisionContextSummary | dict[str, Any] | None) -> DecisionContextSummary | None:
    if value is None:
        return None
    if isinstance(value, DecisionContextSummary):
        return value
    if isinstance(value, dict):
        try:
            return DecisionContextSummary.model_validate(value)
        except Exception:  # noqa: BLE001
            return None
    return None


def _as_root_cause(value: RootCauseFeatures | dict[str, Any] | None) -> RootCauseFeatures | None:
    if value is None:
        return None
    if isinstance(value, RootCauseFeatures):
        return value
    if isinstance(value, dict):
        try:
            return RootCauseFeatures.model_validate(value)
        except Exception:  # noqa: BLE001
            return None
    return None


def build_qa_bridge_contract_payload(
    *,
    base_artifact_dir: str | Path,
    producer_name: str,
    domain: str,
    capability: str,
    capture_stage: str,
    trace_id: str | None,
    run_id: str | None,
    step_id: str | None,
    execution_id: str | None = None,
    redaction_status: str = "redacted",
    evidence_quality_score: float = 0.5,
    summary: dict[str, Any] | None = None,
    artifacts: dict[str, Any] | None = None,  # noqa: ANN401
    redaction_report: dict[str, Any] | None = None,
    decision_context_summary: DecisionContextSummary | dict[str, Any] | None = None,
    root_cause_features: RootCauseFeatures | dict[str, Any] | None = None,
    supports_teacher_trigger_trace: bool = False,
    supports_learning_effect_trace: bool = False,
    contract_version: str = "learning_plane.v1.qa_bridge",
) -> dict[str, Any]:
    """Build additive payload fields that make a QA/custom bridge contract-compliant."""
    decision = _as_decision_context(decision_context_summary)
    root_cause = _as_root_cause(root_cause_features)

    evidence_ref = write_evidence_bundle(
        base_dir=base_artifact_dir,
        execution_id=execution_id,
        step_id=step_id,
        trace_id=trace_id,
        run_id=run_id,
        domain=domain,
        capability=capability,
        capture_stage=capture_stage,
        producer=producer_name,
        redaction_status=redaction_status,
        evidence_quality_score=float(evidence_quality_score),
        summary=dict(summary or {}),
        redaction_report=dict(redaction_report or {}),
        artifacts=dict(artifacts or {}),
    )

    compliance_payload = {
        "evidence_bundle_ref": evidence_ref.model_dump(mode="json"),
        "decision_context_summary": decision.model_dump(mode="json") if decision is not None else None,
        "root_cause_features": root_cause.model_dump(mode="json") if root_cause is not None else None,
    }
    compliance = evaluate_producer_compliance(
        producer_name=producer_name,
        payload=compliance_payload,
        contract_version=contract_version,
        supports_teacher_trigger_trace=supports_teacher_trigger_trace,
        supports_learning_effect_trace=supports_learning_effect_trace,
    )

    required_presence = {
        "evidence_bundle_ref": True,
        "decision_context_summary": decision is not None,
        "root_cause_features": root_cause is not None,
    }
    missing_required_fields = [key for key, present in required_presence.items() if not present]
    qa_bridge_compliance = {
        "producer_name": producer_name,
        "contract_version": contract_version,
        "required_presence": required_presence,
        "missing_required_fields": missing_required_fields,
        "compliant": not missing_required_fields and compliance.compliance_score >= 0.8,
        "compliance_score": compliance.compliance_score,
        "notes": list(compliance.notes or []),
        "evidence_bundle_id": evidence_ref.evidence_bundle_id,
    }

    out: dict[str, Any] = {
        "evidence_bundle_ref": evidence_ref.model_dump(mode="json"),
        "producer_compliance_summary": compliance.model_dump(mode="json"),
        "qa_bridge_compliance": qa_bridge_compliance,
    }
    out["decision_context_summary"] = decision.model_dump(mode="json") if decision is not None else None
    out["root_cause_features"] = root_cause.model_dump(mode="json") if root_cause is not None else None
    return out

