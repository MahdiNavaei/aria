from __future__ import annotations

from aria.core.teacher_judge.modes import OperatingMode, get_mode_config


def test_safe_mode_is_strictest() -> None:
    safe = get_mode_config(OperatingMode.SAFE)
    autonomous = get_mode_config(OperatingMode.AUTONOMOUS)
    assert safe.require_confirmation_for_high_impact is True
    assert safe.low_conf_threshold > autonomous.low_conf_threshold


def test_unknown_mode_falls_back_to_normal() -> None:
    fallback = get_mode_config("not-real")
    normal = get_mode_config(OperatingMode.NORMAL)
    assert fallback == normal
