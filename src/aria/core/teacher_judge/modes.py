"""Operating modes for teacher-judge loop behavior."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from aria.config import get_settings


class OperatingMode(StrEnum):
    """Runtime operating mode."""

    SAFE = "safe"
    NORMAL = "normal"
    AUTONOMOUS = "autonomous"


@dataclass(frozen=True, slots=True)
class OperatingModeConfig:
    """Mode-level thresholds and behavior."""

    require_confirmation_for_high_impact: bool
    irreversible_requires_judge: bool
    low_conf_threshold: float
    ocr_threshold: float
    teacher_aggressiveness: str
    allow_autonomy: bool
    teacher_mode: str
    judge_mode: str
    learning_apply_mode: str


@dataclass(frozen=True, slots=True)
class ActionPolicy:
    """Resolved runtime policy for high-impact/irreversible actions."""

    require_confirmation_for_high_impact: bool
    irreversible_requires_judge: bool
    mode: OperatingMode


_MODE_MAP = {
    OperatingMode.SAFE: OperatingModeConfig(
        require_confirmation_for_high_impact=True,
        irreversible_requires_judge=True,
        low_conf_threshold=0.60,
        ocr_threshold=0.70,
        teacher_aggressiveness="high",
        allow_autonomy=False,
        teacher_mode="auto",
        judge_mode="actions_and_learning",
        learning_apply_mode="manual_pr",
    ),
    OperatingMode.NORMAL: OperatingModeConfig(
        require_confirmation_for_high_impact=True,
        irreversible_requires_judge=True,
        low_conf_threshold=0.45,
        ocr_threshold=0.55,
        teacher_aggressiveness="balanced",
        allow_autonomy=True,
        teacher_mode="lite",
        judge_mode="actions_only",
        learning_apply_mode="shadow",
    ),
    OperatingMode.AUTONOMOUS: OperatingModeConfig(
        require_confirmation_for_high_impact=False,
        irreversible_requires_judge=False,
        low_conf_threshold=0.35,
        ocr_threshold=0.45,
        teacher_aggressiveness="low",
        allow_autonomy=True,
        teacher_mode="off",
        judge_mode="learning_only",
        learning_apply_mode="auto_flagged_rollout",
    ),
}


def get_mode_config(mode: str) -> OperatingModeConfig:
    """Return config for requested mode with normal fallback."""
    normalized = str(mode or "").strip().lower()
    if normalized in _MODE_MAP:
        return _MODE_MAP[normalized]
    return _MODE_MAP[OperatingMode.NORMAL]


def resolve_action_policy(mode: str | None = None) -> ActionPolicy:
    """Resolve mode-aware policy with config overrides."""
    settings = get_settings().teacher_judge
    resolved_mode = str(mode or settings.aria_mode or OperatingMode.NORMAL).strip().lower()
    if resolved_mode not in _MODE_MAP:
        resolved_mode = OperatingMode.NORMAL
    mode_cfg = get_mode_config(resolved_mode)
    if resolved_mode == OperatingMode.SAFE:
        return ActionPolicy(
            require_confirmation_for_high_impact=True,
            irreversible_requires_judge=True,
            mode=OperatingMode.SAFE,
        )
    if resolved_mode == OperatingMode.NORMAL:
        return ActionPolicy(
            require_confirmation_for_high_impact=bool(settings.high_impact_requires_user_confirm),
            irreversible_requires_judge=True,
            mode=OperatingMode.NORMAL,
        )
    return ActionPolicy(
        require_confirmation_for_high_impact=bool(settings.high_impact_requires_user_confirm),
        irreversible_requires_judge=bool(settings.irreversible_requires_judge),
        mode=OperatingMode.AUTONOMOUS,
    )
