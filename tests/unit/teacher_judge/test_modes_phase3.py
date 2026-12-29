from __future__ import annotations

from types import SimpleNamespace

import pytest

import aria.core.teacher_judge.modes as modes_module
from aria.core.teacher_judge.modes import OperatingMode, resolve_action_policy


def _settings(mode: str, *, high_impact: bool, irreversible: bool):
    return SimpleNamespace(
        teacher_judge=SimpleNamespace(
            aria_mode=mode,
            high_impact_requires_user_confirm=high_impact,
            irreversible_requires_judge=irreversible,
        ),
    )


def test_phase3_mode_matrix_safe_is_strict(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        modes_module,
        "get_settings",
        lambda: _settings("safe", high_impact=False, irreversible=False),
    )
    policy = resolve_action_policy()
    assert policy.mode == OperatingMode.SAFE
    assert policy.require_confirmation_for_high_impact is True
    assert policy.irreversible_requires_judge is True


def test_phase3_mode_matrix_autonomous_obeys_explicit_overrides(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        modes_module,
        "get_settings",
        lambda: _settings("autonomous", high_impact=False, irreversible=False),
    )
    policy = resolve_action_policy()
    assert policy.mode == OperatingMode.AUTONOMOUS
    assert policy.require_confirmation_for_high_impact is False
    assert policy.irreversible_requires_judge is False

