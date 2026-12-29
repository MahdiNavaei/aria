from __future__ import annotations

from aria.core.teacher_judge.trigger_policy import (
    TeacherTriggerInputs,
    evaluate_teacher_trigger,
)


def test_teacher_trigger_fires_on_repeated_failure_and_low_confidence() -> None:
    decision = evaluate_teacher_trigger(
        TeacherTriggerInputs(
            selection_confidence=0.3,
            same_typed_failure_repeat_count=2,
            previous_teacher_triggers_in_run=0,
        )
    )
    assert decision.should_trigger is True
    assert "low_selection_confidence" in decision.trigger_reason_codes
    assert "repeated_typed_failure" in decision.trigger_reason_codes
    assert decision.selected_trigger_reason == "low_selection_confidence"


def test_teacher_trigger_suppressed_by_backoff_and_run_limit() -> None:
    decision = evaluate_teacher_trigger(
        TeacherTriggerInputs(
            same_error_signature_repeat_count=3,
            teacher_trigger_backoff_active=True,
            previous_teacher_triggers_in_run=3,
            max_teacher_triggers_per_run=3,
        )
    )
    assert decision.should_trigger is False
    assert decision.suppressed_by_backoff is True
    assert decision.suppressed_by_run_limit is True
    assert "repeated_error_signature" in decision.trigger_reason_codes

