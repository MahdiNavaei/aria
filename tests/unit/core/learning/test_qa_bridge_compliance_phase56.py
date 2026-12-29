from __future__ import annotations

from pathlib import Path

from aria.core.learning.qa_bridge_compliance import build_qa_bridge_contract_payload


def test_build_qa_bridge_contract_payload_writes_evidence_and_contract_fields(tmp_path: Path) -> None:
    payload = build_qa_bridge_contract_payload(
        base_artifact_dir=tmp_path / "evidence",
        producer_name="qa_bridge.test",
        domain="web",
        capability="web.agent",
        capture_stage="bridge_finalization",
        trace_id="trace-x",
        run_id="run-x",
        step_id="step-x",
        execution_id="exec-x",
        summary={"rows_found": 0},
        artifacts={"bridge_record.json": {"k": "v"}},
        redaction_report={"redacted": True},
        decision_context_summary={
            "decision_id": "d1",
            "decision_type": "candidate_selection",
            "selected_option": "https://example.com/p/1",
            "selection_confidence": 0.42,
            "selection_reason_codes": ["confidence_low"],
            "alternatives_count": 3,
            "fallback_used": True,
            "fallback_reason": "snapshot_rows_zero",
            "score_breakdown_ref": "selection_diagnostics.json",
        },
        root_cause_features={
            "failure_stage": "candidate_extraction",
            "failure_type": "not_ready",
            "deterministic_vs_nondeterministic": "nondeterministic",
            "readiness_state": "insufficient",
            "classification_confidence": 0.75,
        },
        contract_version="learning_plane.v1.qa_bridge.phase7",
    )

    assert isinstance(payload["evidence_bundle_ref"], dict)
    assert isinstance(payload["decision_context_summary"], dict)
    assert isinstance(payload["root_cause_features"], dict)
    assert isinstance(payload["producer_compliance_summary"], dict)
    assert isinstance(payload["qa_bridge_compliance"], dict)
    assert payload["qa_bridge_compliance"]["compliant"] is True
    bundle_id = payload["evidence_bundle_ref"]["evidence_bundle_id"]
    bundle_dir = tmp_path / "evidence" / bundle_id
    assert (bundle_dir / "manifest.json").exists()
    assert (bundle_dir / "summary.json").exists()
    assert (bundle_dir / "hashes.json").exists()
    assert (bundle_dir / "redaction_report.json").exists()
    assert (bundle_dir / "bridge_record.json").exists()


def test_build_qa_bridge_contract_payload_marks_missing_required_fields(tmp_path: Path) -> None:
    payload = build_qa_bridge_contract_payload(
        base_artifact_dir=tmp_path / "evidence",
        producer_name="qa_bridge.test.missing",
        domain="web",
        capability="web.agent",
        capture_stage="bridge_finalization",
        trace_id=None,
        run_id=None,
        step_id=None,
        summary={"rows_found": 0},
        artifacts={},
        decision_context_summary=None,
        root_cause_features=None,
    )
    qa = payload["qa_bridge_compliance"]
    assert qa["compliant"] is False
    assert "decision_context_summary" in qa["missing_required_fields"]
    assert "root_cause_features" in qa["missing_required_fields"]

