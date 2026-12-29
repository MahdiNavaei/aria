from __future__ import annotations

from aria.core.brain.nodes.executor import ExecutorNode
from aria.core.schemas.execution import (
    DecisionContextSummary,
    EvidenceBundleRef,
    ExecutionResult,
    RootCauseFeatures,
    TeacherTriggerSummary,
)


def test_executor_merge_payload_includes_learning_plane_foundation_fields() -> None:
    result = ExecutionResult(call_id="c-foundation-merge", success=False, result={"x": 1})
    result.evidence_bundle_ref = EvidenceBundleRef(
        evidence_bundle_id="evb1",
        domain="web",
        capability="web.extract",
        capture_stage="after_extract",
        producer="qa_bridge",
        artifact_paths=[],
        artifact_hashes={},
        artifact_types={},
        redaction_status="redacted",
        evidence_quality_score=0.8,
    )
    result.decision_context_summary = DecisionContextSummary(
        decision_id="d1",
        decision_type="candidate_selection",
        selected_option="cand-1",
        selection_confidence=0.9,
    )
    result.root_cause_features = RootCauseFeatures(
        failure_stage="extract",
        failure_type="NO_ROWS",
        deterministic_vs_nondeterministic="unknown",
        readiness_state="unknown",
        classification_confidence=0.3,
    )
    result.teacher_trigger_summary = TeacherTriggerSummary(
        should_trigger=True,
        selected_trigger_reason="low_selection_confidence",
        confidence=0.4,
    )

    merged = ExecutorNode._merge_semantic_fields_into_payload(payload=result.result, execution_result=result)  # noqa: SLF001
    assert isinstance(merged["evidence_bundle_ref"], dict)
    assert merged["evidence_bundle_ref"]["evidence_bundle_id"] == "evb1"
    assert merged["decision_context_summary"]["decision_type"] == "candidate_selection"
    assert merged["root_cause_features"]["failure_type"] == "NO_ROWS"
    assert merged["teacher_trigger_summary"]["should_trigger"] is True
