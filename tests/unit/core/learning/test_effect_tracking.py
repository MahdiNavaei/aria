from __future__ import annotations

from aria.core.artifacts.evidence_bundle import write_evidence_bundle
from aria.core.learning.effect_tracking import (
    build_learning_effect_record,
    learning_effect_summary,
    normalize_error_signature,
)


def test_normalize_error_signature_is_stable() -> None:
    a = normalize_error_signature("Timeout after 1234 ms on request 0xABCDEF")
    b = normalize_error_signature("timeout after 9999 ms on request 0x123456")
    assert a == b


def test_learning_effect_record_marks_improved_on_success(tmp_path) -> None:  # noqa: ANN001
    evb = write_evidence_bundle(
        base_dir=tmp_path,
        artifacts={"ctx.json": {"x": 1}},
        evidence_bundle_id="evb_effect",
    )
    rec = build_learning_effect_record(
        learning_source="teacher_feedback",
        learning_item_id="tf1",
        retrieved_at_step_id="s1",
        applied_at_decision_id="d1",
        error_signature_before="no_rows after seller extraction",
        error_signature_after="",
        same_condition_repeat_count=1,
        outcome_success=True,
        applied=True,
        confidence_delta=0.2,
        evidence_bundle_refs=[evb],
    )
    assert rec.effect_verdict == "improved"
    assert rec.effect_verdict_reason == "failure_to_success_transition"
    assert rec.before_signature_available is True
    assert rec.after_signature_available is False
    summary = learning_effect_summary(rec)
    assert summary["effect_verdict"] == "improved"
    assert summary["effect_verdict_reason"] == "failure_to_success_transition"
    assert summary["has_evidence_refs"] is True


def test_learning_effect_record_regressed_when_same_signature_repeats() -> None:
    rec = build_learning_effect_record(
        learning_source="runtime_lesson",
        learning_item_id="l1",
        error_signature_before="phase7_test_web_agent_bridge_no_rows",
        error_signature_after="phase7_test_web_agent_bridge_no_rows",
        same_condition_repeat_count=2,
        applied=True,
        outcome_success=False,
    )
    assert rec.effect_verdict == "regressed"
    assert rec.effect_verdict_reason == "same_error_signature_repeated"


def test_learning_effect_record_regressed_when_applied_but_failed_without_signatures() -> None:
    rec = build_learning_effect_record(
        learning_source="runtime_lesson",
        learning_item_id="l2",
        error_signature_before=None,
        error_signature_after=None,
        same_condition_repeat_count=0,
        applied=True,
        outcome_success=False,
    )
    assert rec.effect_verdict == "regressed"
    assert rec.effect_verdict_reason == "failure_after_apply_no_signature"


def test_learning_effect_record_regressed_when_failure_signature_changes_but_still_fails() -> None:
    rec = build_learning_effect_record(
        learning_source="runtime_lesson",
        learning_item_id="l3",
        error_signature_before="could not find seller area",
        error_signature_after="captcha block observed",
        same_condition_repeat_count=0,
        applied=True,
        outcome_success=False,
    )
    assert rec.effect_verdict == "regressed"
    assert rec.effect_verdict_reason == "failure_signature_changed_but_unsuccessful"
