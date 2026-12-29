from __future__ import annotations

from aria.core.teacher_judge.ladder import (
    DecisionLadder,
    LadderAction,
    LadderInput,
    LadderState,
)


def test_ladder_uses_teacher_lite_for_med_severity() -> None:
    ladder = DecisionLadder()
    decision = ladder.next_action(
        context=LadderInput(severity="MED"),
        state=LadderState(),
    )
    assert decision.action == LadderAction.TEACHER_LITE


def test_ladder_calls_judge_only_when_needed() -> None:
    ladder = DecisionLadder()
    no_judge = ladder.next_action(
        context=LadderInput(severity="LOW"),
        state=LadderState(),
    )
    needs_judge = ladder.next_action(
        context=LadderInput(severity="LOW", apply_policy_patch=True),
        state=LadderState(),
    )
    assert no_judge.action != LadderAction.JUDGE
    assert needs_judge.action == LadderAction.JUDGE


def test_ladder_stops_when_teacher_budget_exhausted() -> None:
    ladder = DecisionLadder()
    state = LadderState(teacher_calls=2, teacher_call_limit=2)
    decision = ladder.next_action(
        context=LadderInput(severity="HIGH"),
        state=state,
    )
    assert decision.action == LadderAction.SAFE_STOP
    assert decision.reason == "teacher_call_budget_exhausted_high_severity"


def test_ladder_asks_user_when_judge_budget_exhausted() -> None:
    ladder = DecisionLadder()
    state = LadderState(judge_calls=1, judge_call_limit=1)
    decision = ladder.next_action(
        context=LadderInput(severity="LOW", commit_learning=True),
        state=state,
    )
    assert decision.action == LadderAction.ASK_USER
    assert decision.reason == "judge_call_budget_exhausted"


def test_ladder_escalates_after_two_judge_rejections() -> None:
    ladder = DecisionLadder()
    state = LadderState(judge_rejections=2)
    decision = ladder.next_action(
        context=LadderInput(severity="LOW"),
        state=state,
    )
    assert decision.action == LadderAction.ASK_USER
    assert decision.reason == "judge_rejected_twice"
