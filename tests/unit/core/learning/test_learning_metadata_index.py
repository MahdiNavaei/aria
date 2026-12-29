from __future__ import annotations

from aria.core.learning.index_store import LearningMetadataIndex


def test_learning_metadata_index_upsert_and_query(tmp_path) -> None:  # noqa: ANN001
    db = tmp_path / "learning_index.db"
    idx = LearningMetadataIndex(db)
    idx.upsert_evidence_bundle(
        {
            "evidence_bundle_id": "evb1",
            "trace_id": "t1",
            "run_id": "r1",
            "step_id": "s1",
            "domain": "web",
            "capability": "web.extract",
            "capture_stage": "after_extract",
            "producer": "qa_bridge",
            "redaction_status": "redacted",
            "evidence_quality_score": 0.8,
        }
    )
    idx.upsert_decision_context(
        {
            "decision_id": "d1",
            "decision_type": "candidate_selection",
            "step_id": "s1",
            "trace_id": "t1",
            "run_id": "r1",
            "selection_confidence": 0.9,
            "selected_option": "cand-1",
        }
    )
    idx.upsert_learning_record(
        {
            "record_id": "rec1",
            "kind": "runtime_lesson",
            "source_store": "file",
            "source_ref": "data/lessons.jsonl#1",
            "trace_id": "t1",
            "run_id": "r1",
            "step_id": "s1",
            "decision_id": "d1",
            "domain": "web",
            "capability": "web.extract",
            "polarity": "failure",
            "root_cause_type": "NO_ROWS",
            "evidence_bundle_id": "evb1",
            "quality_score": 0.7,
        }
    )
    out = idx.query_learning_records(kind="runtime_lesson", domain="web", capability="web.extract")
    assert len(out) == 1
    assert out[0]["record_id"] == "rec1"
    assert out[0]["evidence_bundle_id"] == "evb1"


def test_learning_metadata_index_upsert_effect_and_teacher_consumption(tmp_path) -> None:  # noqa: ANN001
    idx = LearningMetadataIndex(tmp_path / "li.db")
    idx.upsert_teacher_critique_consumption(
        {
            "teacher_request_id": "tr1",
            "teacher_critique_id": "tc1",
            "trigger_reason": "repeated_typed_failure",
            "consumed_by_brain": True,
            "consumed_by_executor_policy": False,
            "outcome_after_apply": "inconclusive",
        }
    )
    idx.upsert_learning_effect_record(
        {
            "learning_item_id": "lesson1",
            "applied_at_decision_id": "d1",
            "retrieved_at_step_id": "s1",
            "effect_verdict": "regressed",
            "same_condition_repeat_count": 2,
            "confidence_delta": -0.1,
        }
    )
    # No direct query helpers for these tables yet; this verifies writes don't fail and db exists.
    assert (tmp_path / "li.db").exists()
