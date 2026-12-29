"""Onboarding state manager."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field

from aria.core.onboarding.steps import ONBOARDING_STEPS, OnboardingStep, get_ordered_steps, get_step
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class OnboardingState(BaseModel):
    user_id: str
    completed_steps: list[str] = Field(default_factory=list)
    skipped_steps: list[str] = Field(default_factory=list)
    current_step_id: str | None = None
    is_complete: bool = False
    started_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = None


class OnboardingManager:
    """Manage onboarding state per user."""

    def __init__(self) -> None:
        self._states: dict[str, OnboardingState] = {}

    def get_or_create(self, user_id: str) -> OnboardingState:
        if user_id not in self._states:
            steps = get_ordered_steps()
            self._states[user_id] = OnboardingState(user_id=user_id, current_step_id=steps[0].step_id if steps else None)
        return self._states[user_id]

    def get_current_step(self, user_id: str) -> OnboardingStep | None:
        state = self.get_or_create(user_id)
        if state.is_complete or not state.current_step_id:
            return None
        return get_step(state.current_step_id)

    def complete_step(self, user_id: str, step_id: str, skipped: bool = False) -> OnboardingStep | None:
        state = self.get_or_create(user_id)
        step = get_step(step_id)
        if not step:
            return None
        if not skipped and not step.skippable:
            pass  # Must complete non-skippable
        if skipped:
            state.skipped_steps.append(step_id)
        else:
            state.completed_steps.append(step_id)

        # Advance to next
        ordered = get_ordered_steps()
        done = set(state.completed_steps) | set(state.skipped_steps)
        next_step = next((s for s in ordered if s.step_id not in done), None)
        if next_step:
            state.current_step_id = next_step.step_id
        else:
            state.is_complete = True
            state.current_step_id = None
            state.completed_at = datetime.now(UTC)
            logger.info("Onboarding complete", user_id=user_id)
        return next_step

    def is_first_run(self, user_id: str) -> bool:
        state = self.get_or_create(user_id)
        return not state.is_complete and len(state.completed_steps) == 0

    def reset(self, user_id: str) -> None:
        self._states.pop(user_id, None)


_mgr: OnboardingManager | None = None


def get_onboarding_manager() -> OnboardingManager:
    global _mgr  # noqa: PLW0603
    if _mgr is None:
        _mgr = OnboardingManager()
    return _mgr
