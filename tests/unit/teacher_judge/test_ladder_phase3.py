from __future__ import annotations

from types import SimpleNamespace

import pytest

import aria.core.teacher_judge.ladder as ladder_module
from aria.core.teacher_judge.ladder import DecisionLadder, LadderAction, LadderInput, LadderState


def _settings(*, mode: str, high_impact_confirm: bool, irreversible_requires_judge: bool):
    return SimpleNamespace(
        teacher_judge=SimpleNamespace(
            aria_mode=mode,
            high_impact_requires_user_confirm=high_impact_confirm,
            irreversible_requires_judge=irreversible_requires_judge,
            teacher=SimpleNamespace(max_calls_per_run=3),
            judge=SimpleNamespace(max_calls_per_run=2),
        ),
    )


def test_phase3_ladder_uses_runtime_budgets(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        ladder_module,
        "get_settings",
        lambda: _settings(mode="normal", high_impact_confirm=True, irreversible_requires_judge=True),
    )
    ladder = DecisionLadder()
    state = ladder.default_state()
    assert state.teacher_call_limit == 3
    assert state.judge_call_limit == 2


def test_phase3_ladder_safe_mode_forces_human_confirmation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        ladder_module,
        "get_settings",
        lambda: _settings(mode="safe", high_impact_confirm=False, irreversible_requires_judge=False),
    )
    ladder = DecisionLadder()
    decision = ladder.next_action(
        context=LadderInput(severity="HIGH", high_impact_action=True),
        state=LadderState(),
    )
    assert decision.action == LadderAction.ASK_USER


def test_phase3_ladder_two_judge_rejects_trigger_terminal_path(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        ladder_module,
        "get_settings",
        lambda: _settings(mode="autonomous", high_impact_confirm=False, irreversible_requires_judge=False),
    )
    ladder = DecisionLadder()
    decision = ladder.next_action(
        context=LadderInput(severity="LOW"),
        state=LadderState(judge_rejections=2),
    )
    assert decision.action in {LadderAction.ASK_USER, LadderAction.SAFE_STOP}

