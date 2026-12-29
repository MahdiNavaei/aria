from __future__ import annotations

from aria.core.schemas.execution import DecisionContextSummary, EvidenceBundleRef
from aria.core.teacher_judge.runtime_linkage import (
    build_teacher_critique_consumption_record,
    build_teacher_trigger_summary,
    extract_teacher_judge_refs,
)
from aria.core.teacher_judge.trigger_policy import TeacherTriggerInputs, evaluate_teacher_trigger


def test_extract_teacher_judge_refs_reads_nested_and_normalizes_flags() -> None:
    refs = extract_teacher_judge_refs(
        {
            "teacher_judge_summary": {
                "teacher_request_ref": "t_req_1",
                "teacher_critique_ref": "t_cri_1",
                "judge_verdict_ref": "j_ver_1",
                "consumed_by_brain": "yes",
                "consumed_by_executor_policy": "0",
                "teacher_judge_required": "true",
                "teacher_applied_suggestion_ids": ["s1", " ", "s2"],
            },
            "teacher_outcome_after_apply": "improved",
        }
    )
    assert refs["teacher_request_id"] == "t_req_1"
    assert refs["teacher_critique_id"] == "t_cri_1"
    assert refs["judge_verdict_id"] == "j_ver_1"
    assert refs["consumed_by_brain"] is True
    assert refs["consumed_by_executor_policy"] is False
    assert refs["judge_required"] is True
    assert refs["outcome_after_apply"] == "improved"
    assert refs["applied_suggestion_ids"] == ["s1", "s2"]


def test_build_teacher_trigger_and_consumption_record() -> None:
    decision = evaluate_teacher_trigger(
        TeacherTriggerInputs(
            selection_confidence=0.42,
            same_typed_failure_repeat_count=2,
            previous_teacher_triggers_in_run=0,
        )
    )
    assert decision.should_trigger is True

    ev = EvidenceBundleRef(
        evidence_bundle_id="evb-phase56",
        domain="web",
        capability="web.extract",
        capture_stage="after_extract",
        producer="hand.web",
        artifact_paths=["a.json"],
        artifact_hashes={"a.json": "abc"},
        artifact_types={"a.json": "json"},
        redaction_status="redacted",
        evidence_quality_score=0.7,
    )
    dc = DecisionContextSummary(
        decision_id="dec-1",
        decision_type="candidate_selection",
        selected_option="cand-1",
        selection_confidence=0.42,
    )
    refs = {
        "teacher_request_id": "t_req_2",
        "teacher_critique_id": "t_cri_2",
        "judge_verdict_id": "j_ver_2",
        "consumed_by_brain": True,
        "consumed_by_executor_policy": False,
        "outcome_after_apply": "improved",
        "applied_suggestion_ids": ["s1"],
    }
    summary = build_teacher_trigger_summary(
        decision=decision,
        trace_id="trace-1",
        run_id="run-1",
        step_id="step-1",
        evidence_bundle_refs=[ev],
        decision_contexts=[dc],
        refs=refs,
    )
    assert summary.should_trigger is True
    assert summary.selected_trigger_reason == "low_selection_confidence"
    assert summary.teacher_request_id == "t_req_2"
    assert summary.trigger_event_id is not None
    assert summary.evidence_bundle_refs and summary.evidence_bundle_refs[0].evidence_bundle_id == "evb-phase56"

    consumption = build_teacher_critique_consumption_record(
        trigger_summary=summary,
        refs=refs,
        judge_required=True,
        decision_contexts=[dc],
    )
    assert consumption is not None
    assert consumption.teacher_request_id == "t_req_2"
    assert consumption.teacher_critique_id == "t_cri_2"
    assert consumption.judge_verdict_id == "j_ver_2"
    assert consumption.consumed_by_brain is True
    assert consumption.trigger_reason == "low_selection_confidence"
    assert consumption.affected_decision_ids == ["dec-1"]

