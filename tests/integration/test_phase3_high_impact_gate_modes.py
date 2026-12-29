from __future__ import annotations

from aria.config.settings import get_settings
from aria.core.teacher_judge.ladder import DecisionLadder, LadderAction, LadderInput, LadderState


def _reset_settings_cache() -> None:
    get_settings.cache_clear()


def test_phase3_high_impact_gate_safe_mode_requires_user_confirm(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setenv("ARIA_MODE", "safe")
    monkeypatch.setenv("HIGH_IMPACT_REQUIRES_USER_CONFIRM", "0")
    _reset_settings_cache()
    ladder = DecisionLadder()
    decision = ladder.next_action(
        context=LadderInput(severity="HIGH", high_impact_action=True),
        state=LadderState(),
    )
    assert decision.action == LadderAction.ASK_USER
    _reset_settings_cache()


def test_phase3_high_impact_gate_autonomous_mode_can_relax_with_explicit_flags(
    monkeypatch,  # type: ignore[no-untyped-def]
) -> None:
    monkeypatch.setenv("ARIA_MODE", "autonomous")
    monkeypatch.setenv("HIGH_IMPACT_REQUIRES_USER_CONFIRM", "0")
    monkeypatch.setenv("IRREVERSIBLE_REQUIRES_JUDGE", "0")
    _reset_settings_cache()
    ladder = DecisionLadder()
    decision = ladder.next_action(
        context=LadderInput(severity="LOW", high_impact_action=True, irreversible_action=False),
        state=LadderState(),
    )
    assert decision.action != LadderAction.ASK_USER
    _reset_settings_cache()

