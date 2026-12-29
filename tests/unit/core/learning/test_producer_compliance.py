from __future__ import annotations

from aria.core.learning.producer_compliance import evaluate_producer_compliance


def test_producer_compliance_scores_missing_fields_low() -> None:
    summary = evaluate_producer_compliance(producer_name="qa_bridge", payload={})
    assert summary.compliance_score < 0.2
    assert "missing_evidence_bundle_ref" in summary.notes


def test_producer_compliance_scores_present_fields_higher() -> None:
    payload = {
        "evidence_bundle_ref": {
            "evidence_bundle_id": "evb1",
            "domain": "web",
            "capability": "web.extract",
            "capture_stage": "after_extract",
            "producer": "qa_bridge",
            "artifact_paths": [],
            "artifact_hashes": {},
            "artifact_types": {},
            "redaction_status": "redacted",
            "evidence_quality_score": 0.7,
        },
        "decision_context_summary": {
            "decision_id": "d1",
            "decision_type": "candidate_selection",
        },
        "root_cause_features": {
            "failure_stage": "extract",
            "failure_type": "NO_ROWS",
            "deterministic_vs_nondeterministic": "unknown",
            "readiness_state": "unknown",
            "classification_confidence": 0.4,
        },
    }
    summary = evaluate_producer_compliance(
        producer_name="qa_bridge",
        payload=payload,
        supports_teacher_trigger_trace=True,
        supports_learning_effect_trace=False,
    )
    assert summary.compliance_score > 0.75
    assert summary.supports_root_cause_features is True

