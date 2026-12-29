"""Execution and learning constraints driven by trust level."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field

from aria.core.trust.envelope import TrustLevel


class ActionCategory(str, Enum):
    READ_ONLY = "read_only"
    REVERSIBLE = "reversible"
    IRREVERSIBLE = "irreversible"
    FINANCIAL = "financial"
    DESTRUCTIVE = "destructive"


class ExecutionConstraints(BaseModel):
    """Constraints checked before executing any action."""

    trust_level: TrustLevel

    allowed_categories: list[ActionCategory] = Field(default_factory=list)
    blocked_categories: list[ActionCategory] = Field(default_factory=list)
    require_human_for: list[ActionCategory] = Field(default_factory=list)
    blocked_capabilities: list[str] = Field(default_factory=list)

    max_actions_per_minute: int = 60
    max_retries_per_step: int = 3
    max_step_timeout_ms: int = 30_000
    dry_run_mode: bool = False

    def is_allowed(self, category: ActionCategory) -> bool:
        if category in self.blocked_categories:
            return False
        if self.allowed_categories and category not in self.allowed_categories:
            return False
        return True

    def should_ask_human(self, action_type: str) -> bool:
        _MAP: dict[str, ActionCategory] = {
            "web.submit": ActionCategory.IRREVERSIBLE,
            "web.click": ActionCategory.REVERSIBLE,
            "web.fill": ActionCategory.REVERSIBLE,
            "web.navigate": ActionCategory.READ_ONLY,
            "job.apply": ActionCategory.IRREVERSIBLE,
            "job.submit_form": ActionCategory.IRREVERSIBLE,
            "desktop.delete": ActionCategory.DESTRUCTIVE,
            "payment.submit": ActionCategory.FINANCIAL,
        }
        cat = _MAP.get(action_type)
        return cat is not None and cat in self.require_human_for

    def is_capability_blocked(self, capability: str) -> bool:
        return any(capability.startswith(b) or capability == b for b in self.blocked_capabilities)


class LearningConstraints(BaseModel):
    """Constraints on learning / artifact promotion."""

    trust_level: TrustLevel

    allow_skill_learning: bool = True
    allow_policy_learning: bool = True
    allow_uiref_learning: bool = True

    require_validation_for_skills: bool = False
    min_similar_traces_for_skill: int = 3

    auto_promote_after_successes: int = 5
    auto_demote_after_failures: int = 2

    min_success_rate_for_learning: float = 0.8
    max_age_days_for_learning: int = 30


# ---------------------------------------------------------------------------
# Pre-defined constraint sets
# ---------------------------------------------------------------------------

HIGH_TRUST_EXECUTION = ExecutionConstraints(
    trust_level=TrustLevel.HIGH,
    allowed_categories=[ActionCategory.READ_ONLY, ActionCategory.REVERSIBLE, ActionCategory.IRREVERSIBLE],
    blocked_categories=[ActionCategory.FINANCIAL, ActionCategory.DESTRUCTIVE],
    require_human_for=[ActionCategory.FINANCIAL, ActionCategory.DESTRUCTIVE],
    max_actions_per_minute=60,
    max_retries_per_step=3,
    max_step_timeout_ms=30_000,
)

MEDIUM_TRUST_EXECUTION = ExecutionConstraints(
    trust_level=TrustLevel.MEDIUM,
    allowed_categories=[ActionCategory.READ_ONLY, ActionCategory.REVERSIBLE],
    blocked_categories=[ActionCategory.FINANCIAL, ActionCategory.DESTRUCTIVE],
    require_human_for=[ActionCategory.IRREVERSIBLE, ActionCategory.FINANCIAL, ActionCategory.DESTRUCTIVE],
    max_actions_per_minute=30,
    max_retries_per_step=2,
    max_step_timeout_ms=20_000,
)

LOW_TRUST_EXECUTION = ExecutionConstraints(
    trust_level=TrustLevel.LOW,
    allowed_categories=[ActionCategory.READ_ONLY],
    blocked_categories=[
        ActionCategory.REVERSIBLE,
        ActionCategory.IRREVERSIBLE,
        ActionCategory.FINANCIAL,
        ActionCategory.DESTRUCTIVE,
    ],
    require_human_for=[
        ActionCategory.REVERSIBLE,
        ActionCategory.IRREVERSIBLE,
        ActionCategory.FINANCIAL,
        ActionCategory.DESTRUCTIVE,
    ],
    blocked_capabilities=["web.fill", "web.submit", "web.click", "desktop.click", "desktop.type", "job.apply"],
    max_actions_per_minute=10,
    max_retries_per_step=1,
    max_step_timeout_ms=10_000,
    dry_run_mode=True,
)

HIGH_TRUST_LEARNING = LearningConstraints(
    trust_level=TrustLevel.HIGH,
    allow_skill_learning=True,
    allow_policy_learning=True,
    allow_uiref_learning=True,
    require_validation_for_skills=False,
    min_similar_traces_for_skill=3,
    auto_promote_after_successes=5,
    auto_demote_after_failures=2,
    min_success_rate_for_learning=0.8,
)

MEDIUM_TRUST_LEARNING = LearningConstraints(
    trust_level=TrustLevel.MEDIUM,
    allow_skill_learning=True,
    allow_policy_learning=True,
    allow_uiref_learning=True,
    require_validation_for_skills=True,
    min_similar_traces_for_skill=5,
    auto_promote_after_successes=10,
    auto_demote_after_failures=1,
    min_success_rate_for_learning=0.9,
)

LOW_TRUST_LEARNING = LearningConstraints(
    trust_level=TrustLevel.LOW,
    allow_skill_learning=False,
    allow_policy_learning=False,
    allow_uiref_learning=False,
    require_validation_for_skills=True,
    min_similar_traces_for_skill=10,
)


def get_constraints_for_level(level: TrustLevel) -> ExecutionConstraints:
    return {TrustLevel.HIGH: HIGH_TRUST_EXECUTION, TrustLevel.MEDIUM: MEDIUM_TRUST_EXECUTION, TrustLevel.LOW: LOW_TRUST_EXECUTION}[level]


def get_learning_constraints_for_level(level: TrustLevel) -> LearningConstraints:
    return {TrustLevel.HIGH: HIGH_TRUST_LEARNING, TrustLevel.MEDIUM: MEDIUM_TRUST_LEARNING, TrustLevel.LOW: LOW_TRUST_LEARNING}[level]
