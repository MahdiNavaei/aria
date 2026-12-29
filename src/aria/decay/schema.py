"""Knowledge Decay schema — categories, states, rules."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class KnowledgeCategory(str, Enum):
    EPISODIC_MEMORY = "episodic_memory"
    SKILL = "skill"
    POLICY_HEURISTIC = "policy_heuristic"
    UI_LOCATOR = "ui_locator"
    USER_CONTEXT = "user_context"


class KnowledgeState(str, Enum):
    ACTIVE = "active"
    DECAYING = "decaying"
    QUARANTINED = "quarantined"
    FORGOTTEN = "forgotten"
    RELEARNING = "relearning"


class DecaySignal(str, Enum):
    REPEATED_FAILURE = "repeated_failure"
    INCREASED_RETRIES = "increased_retries"
    HITL_FREQUENCY = "hitl_frequency"
    MODEL_MISMATCH = "model_mismatch"
    ENVIRONMENT_CHANGE = "environment_change"
    TIME_BASED = "time_based"
    USER_CONTRADICTION = "user_contradiction"
    INACTIVITY = "inactivity"
    POLICY_CONFLICT = "policy_conflict"


class ForgettingTrigger(str, Enum):
    CONFIDENCE_THRESHOLD = "confidence_threshold"
    QUARANTINE_DURATION = "quarantine_duration"
    MODEL_DEPRECATED = "model_deprecated"
    USER_RESET = "user_reset"
    EXPLICIT_FORGET = "explicit_forget"
    STORAGE_PRESSURE = "storage_pressure"
    PRIVACY_REQUEST = "privacy_request"
    SUPERSEDED = "superseded"
    POLICY_CONFLICT = "policy_conflict"
    RETENTION_EXPIRED = "retention_expired"
    USER_REVOKE = "user_revoke"
    ADMIN_PURGE = "admin_purge"
    STALE_THRESHOLD = "stale_threshold"


class KnowledgeUnit(BaseModel):
    knowledge_id: str
    category: KnowledgeCategory
    state: KnowledgeState = KnowledgeState.ACTIVE
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    last_validated: datetime | None = None
    last_used: datetime | None = None
    failure_count: int = 0
    success_count: int = 0
    decay_signals: list[DecaySignal] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class DecayRule(BaseModel):
    category: KnowledgeCategory
    decay_curve: str  # linear, exponential, step
    decay_rate: float
    threshold_quarantine: float
    threshold_forget: float
    signals: list[DecaySignal]


DECAY_RULES: dict[KnowledgeCategory, DecayRule] = {
    KnowledgeCategory.EPISODIC_MEMORY: DecayRule(
        category=KnowledgeCategory.EPISODIC_MEMORY, decay_curve="exponential", decay_rate=0.1,
        threshold_quarantine=0.3, threshold_forget=0.1, signals=[DecaySignal.TIME_BASED, DecaySignal.INACTIVITY],
    ),
    KnowledgeCategory.SKILL: DecayRule(
        category=KnowledgeCategory.SKILL, decay_curve="linear", decay_rate=0.15,
        threshold_quarantine=0.4, threshold_forget=0.2,
        signals=[DecaySignal.REPEATED_FAILURE, DecaySignal.INCREASED_RETRIES, DecaySignal.HITL_FREQUENCY, DecaySignal.MODEL_MISMATCH],
    ),
    KnowledgeCategory.UI_LOCATOR: DecayRule(
        category=KnowledgeCategory.UI_LOCATOR, decay_curve="step", decay_rate=0.3,
        threshold_quarantine=0.5, threshold_forget=0.3,
        signals=[DecaySignal.REPEATED_FAILURE, DecaySignal.ENVIRONMENT_CHANGE],
    ),
    KnowledgeCategory.POLICY_HEURISTIC: DecayRule(
        category=KnowledgeCategory.POLICY_HEURISTIC, decay_curve="linear", decay_rate=0.1,
        threshold_quarantine=0.4, threshold_forget=0.2,
        signals=[DecaySignal.USER_CONTRADICTION],
    ),
    KnowledgeCategory.USER_CONTEXT: DecayRule(
        category=KnowledgeCategory.USER_CONTEXT, decay_curve="exponential", decay_rate=0.05,
        threshold_quarantine=0.3, threshold_forget=0.1,
        signals=[DecaySignal.TIME_BASED, DecaySignal.USER_CONTRADICTION, DecaySignal.INACTIVITY],
    ),
}


class ForgettingPolicy(BaseModel):
    """Policy defining when and how knowledge should be forgotten.

    Based on Federated Forgetting research (2025) targeting 92%+ completeness.
    """

    category: KnowledgeCategory
    triggers: list[ForgettingTrigger]
    action: str  # "quarantine", "forget", "archive"
    reversible: bool = True
    audit_required: bool = True
    grace_period_hours: int = 24
    confirmation_required: bool = False


# Default forgetting policies per category
FORGETTING_POLICIES: dict[KnowledgeCategory, ForgettingPolicy] = {
    KnowledgeCategory.SKILL: ForgettingPolicy(
        category=KnowledgeCategory.SKILL,
        triggers=[ForgettingTrigger.CONFIDENCE_THRESHOLD, ForgettingTrigger.SUPERSEDED, ForgettingTrigger.ADMIN_PURGE],
        action="quarantine",
        reversible=True,
        audit_required=True,
    ),
    KnowledgeCategory.POLICY_HEURISTIC: ForgettingPolicy(
        category=KnowledgeCategory.POLICY_HEURISTIC,
        triggers=[ForgettingTrigger.POLICY_CONFLICT, ForgettingTrigger.ADMIN_PURGE],
        action="forget",
        reversible=False,
        audit_required=True,
    ),
    KnowledgeCategory.UI_LOCATOR: ForgettingPolicy(
        category=KnowledgeCategory.UI_LOCATOR,
        triggers=[ForgettingTrigger.CONFIDENCE_THRESHOLD, ForgettingTrigger.QUARANTINE_DURATION],
        action="forget",
        reversible=False,
        audit_required=False,
    ),
    KnowledgeCategory.EPISODIC_MEMORY: ForgettingPolicy(
        category=KnowledgeCategory.EPISODIC_MEMORY,
        triggers=[ForgettingTrigger.RETENTION_EXPIRED, ForgettingTrigger.ADMIN_PURGE],
        action="archive",
        reversible=True,
        audit_required=True,
    ),
    KnowledgeCategory.USER_CONTEXT: ForgettingPolicy(
        category=KnowledgeCategory.USER_CONTEXT,
        triggers=[ForgettingTrigger.USER_REVOKE, ForgettingTrigger.ADMIN_PURGE],
        action="forget",
        reversible=False,
        audit_required=True,
        confirmation_required=True,
    ),
}


