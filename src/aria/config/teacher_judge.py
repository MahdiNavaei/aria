"""Teacher/Judge runtime configuration."""

from __future__ import annotations

from pydantic import BaseModel, Field


class RetryOrderedConfig(BaseModel):
    """Ordered retry barrier configuration."""

    enabled: bool = False
    marker_ttl_seconds: int = 600
    max_pending_events: int = 256


class TeacherRuntimeConfig(BaseModel):
    """Teacher runtime controls."""

    enabled: bool = True
    mode: str = "lite"  # off | lite | auto
    max_calls_per_run: int = 2
    timeout_seconds: float = 20.0
    budget_tokens_per_run: int = 6000


class JudgeRuntimeConfig(BaseModel):
    """Judge runtime controls."""

    enabled: bool = True
    mode: str = "actions_only"  # off | actions_only | learning_only | actions_and_learning
    max_calls_per_run: int = 1
    timeout_seconds: float = 20.0
    budget_tokens_per_run: int = 3000


class LearningApplyConfig(BaseModel):
    """Learning apply controls."""

    apply_mode: str = "shadow"  # off | shadow | manual_pr | auto_flagged_rollout


class TeacherJudgeConfig(BaseModel):
    """Top-level teacher/judge governance runtime configuration."""

    aria_mode: str = "safe"  # safe | normal | autonomous
    high_impact_requires_user_confirm: bool = True
    irreversible_requires_judge: bool = True
    teacher: TeacherRuntimeConfig = Field(default_factory=TeacherRuntimeConfig)
    judge: JudgeRuntimeConfig = Field(default_factory=JudgeRuntimeConfig)
    learning: LearningApplyConfig = Field(default_factory=LearningApplyConfig)
    retry: RetryOrderedConfig = Field(default_factory=RetryOrderedConfig)
