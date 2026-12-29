from __future__ import annotations

import pytest

from aria.core.hand.guards.desktop_guard import DesktopGuard


def test_desktop_guard_requires_scope_for_side_effect_actions() -> None:
    guard = DesktopGuard()
    decision = guard.evaluate("desktop.click", {"x": 10, "y": 10})
    assert decision.allowed is False
    assert decision.require_human is True
    assert decision.error_code == "desktop_scope_required"


@pytest.mark.parametrize(
    "keys",
    [
        ["alt", "f4"],
        ["win", "r"],
        ["ctrl", "shift", "esc"],
    ],
)
def test_desktop_guard_blocks_dangerous_hotkeys(keys: list[str]) -> None:
    guard = DesktopGuard()
    decision = guard.evaluate(
        "desktop.hotkey",
        {"keys": keys, "window_pid": 1010},
    )
    assert decision.allowed is False
    assert decision.require_human is True


def test_desktop_guard_detects_uac_prompt() -> None:
    guard = DesktopGuard()
    decision = guard.evaluate(
        "desktop.click",
        {"window_pid": 1001, "dialog_title": "UAC permission prompt"},
    )
    assert decision.allowed is False
    assert decision.require_human is True
    assert decision.error_code == "HAND_UAC_DETECTED"

