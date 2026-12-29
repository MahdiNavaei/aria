from __future__ import annotations

from datetime import UTC, datetime

from aria.core.brain.state import ExecutionRecord
from aria.core.schemas.execution import (
    DecisionContextSummary,
    EvidenceBundleRef,
    ExecutionResult,
    LearningEffectRecord,
    ProducerComplianceSummary,
    RootCauseFeatures,
    TeacherCritiqueConsumptionRecord,
)


def test_learning_plane_contract_fields_are_additive_on_execution_result() -> None:
    result = ExecutionResult(call_id="foundation-contract", success=True)
    assert result.evidence_bundle_ref is None
    assert result.decision_context_summary is None
    assert result.root_cause_features is None
    assert result.teacher_critique_consumption is None
    assert result.learning_effect_record is None
    assert result.producer_compliance_summary is None


def test_learning_plane_contract_fields_exist_on_execution_record() -> None:
    rec = ExecutionRecord(
        step_id="s-foundation",
        capability="web.wait",
        parameters={},
        started_at=datetime.now(UTC),
    )
    assert hasattr(rec, "evidence_bundle_ref")
    assert hasattr(rec, "decision_context_summary")
    assert hasattr(rec, "root_cause_features")
    assert hasattr(rec, "teacher_critique_consumption")
    assert hasattr(rec, "learning_effect_record")
    assert hasattr(rec, "producer_compliance_summary")


def test_learning_plane_contract_models_roundtrip() -> None:
    evidence = EvidenceBundleRef(
        evidence_bundle_id="evb1",
        execution_id="e1",
        step_id="s1",
        trace_id="t1",
        run_id="r1",
        domain="web",
        capability="web.extract",
        capture_stage="after_extract",
        producer="browser_adapter",
        artifact_paths=["a.json"],
        artifact_hashes={"a.json": "abc"},
        artifact_types={"a.json": "json"},
        redaction_status="redacted",
        evidence_quality_score=0.8,
    )
    decision = DecisionContextSummary(
        decision_id="d1",
        decision_type="candidate_selection",
        selected_option="candidate-1",
        selection_confidence=0.66,
        selection_reason_codes=["token_overlap"],
        alternatives_count=3,
        evidence_bundle_ref=evidence,
    )
    root = RootCauseFeatures(
        failure_stage="extract",
        failure_type="NO_ROWS",
        deterministic_vs_nondeterministic="unknown",
        readiness_state="unknown",
        effect_observed=False,
        classification_confidence=0.4,
    )
    teacher = TeacherCritiqueConsumptionRecord(
        teacher_request_id="tr1",
        teacher_critique_id="tc1",
        trigger_reason="repeated_typed_failure",
    )
    effect = LearningEffectRecord(
        learning_source="runtime_lesson",
        learning_item_id="l1",
    )
    compliance = ProducerComplianceSummary(
        producer_name="qa_bridge",
        compliance_score=0.25,
    )

    result = ExecutionResult(
        call_id="c1",
        success=False,
        evidence_bundle_ref=evidence,
        decision_context_summary=decision,
        root_cause_features=root,
        teacher_critique_consumption=teacher,
        learning_effect_record=effect,
        producer_compliance_summary=compliance,
    )
    payload = result.model_dump(mode="json")
    restored = ExecutionResult.model_validate(payload)
    assert restored.evidence_bundle_ref is not None
    assert restored.decision_context_summary is not None
    assert restored.decision_context_summary.selection_confidence == 0.66
    assert restored.root_cause_features is not None
    assert restored.root_cause_features.failure_type == "NO_ROWS"

