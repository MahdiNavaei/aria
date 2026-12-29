"""Onboarding step definitions."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class OnboardingStep(BaseModel):
    step_id: str
    title: str
    description: str
    order: int
    skippable: bool = True
    content_type: str = "info"  # info, choice, safety, setup
    content_data: dict[str, Any] = Field(default_factory=dict)
    primary_action: str = "Continue"
    secondary_action: str | None = "Skip"


ONBOARDING_STEPS: list[OnboardingStep] = [
    OnboardingStep(
        step_id="welcome", title="Welcome to ARIA", order=1, skippable=False,
        description="Introduction to ARIA",
        content_type="info",
        content_data={"headline": "Welcome to ARIA", "subheadline": "Your AI-powered job application assistant"},
        primary_action="Get Started",
        secondary_action=None,
    ),
    OnboardingStep(
        step_id="safety_intro", title="Safety First", order=2, skippable=False,
        description="How ARIA keeps you safe",
        content_type="safety",
        content_data={
            "headline": "Your Safety Matters",
            "safety_promises": [
                {"icon": "🛡️", "text": "ARIA always asks before taking irreversible actions"},
                {"icon": "👁️", "text": "You can see everything ARIA does in real-time"},
                {"icon": "⏸️", "text": "You can pause or stop ARIA at any time"},
                {"icon": "🔒", "text": "Your data stays on your machine by default"},
            ],
        },
        primary_action="I Understand",
        secondary_action=None,
    ),
    OnboardingStep(
        step_id="profile_setup", title="Profile Setup", order=3,
        description="Set up your profile",
        content_type="setup",
        content_data={"headline": "Let's set up your profile", "fields": ["name", "resume", "job_preferences"]},
        primary_action="Save & Continue",
    ),
    OnboardingStep(
        step_id="first_task", title="Your First Task", order=4,
        description="Try ARIA with a guided task",
        content_type="guided",
        content_data={"headline": "Let's try together", "subheadline": "ARIA will guide you through a simple task"},
        primary_action="Start Guided Task",
    ),
]


def get_step(step_id: str) -> OnboardingStep | None:
    return next((s for s in ONBOARDING_STEPS if s.step_id == step_id), None)


def get_ordered_steps() -> list[OnboardingStep]:
    return sorted(ONBOARDING_STEPS, key=lambda s: s.order)
