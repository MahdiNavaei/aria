"""Canonical models for Phase 6 learning artifacts lifecycle."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class ArtifactType(StrEnum):
    """Supported learning artifact types."""

    POLICY_PATCH = "policy_patch"
    MEMORY_NOTE = "memory_note"
    EVAL_CASE = "eval_case"


class RiskLevel(StrEnum):
    """Artifact risk severity."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class PromotionState(StrEnum):
    """Promotion state machine for governed rollout."""

    PROPOSED = "proposed"
    JUDGED = "judged"
    SHADOW = "shadow"
    PR_READY = "pr_ready"
    CANARY = "canary"
    STAGED = "staged"
    PROMOTED = "promoted"
    ROLLED_BACK = "rolled_back"
    RETIRED = "retired"


class ArtifactProvenance(BaseModel):
    """Build and runtime provenance details."""

    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    commit_sha: str = "unknown"
    ci_run_id: str = "local"
    environment: str = "development"
    builder_id: str = "aria.phase6.local"


class ArtifactSignature(BaseModel):
    """Signing and verification metadata."""

    algorithm: str = "hmac-sha256"
    key_ref: str = ""
    signature: str = ""
    signed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    verified: bool = False
    verification_details: dict[str, Any] = Field(default_factory=dict)


class LearningArtifact(BaseModel):
    """Versioned learning artifact record."""

    artifact_id: str
    artifact_type: ArtifactType
    version: int
    semver: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    created_by: str = "aria-system"
    source_run_id: str
    source_step_ids: list[str] = Field(default_factory=list)
    teacher_critique_ref: str | None = None
    judge_verdict_ref: str | None = None
    judge_accept: bool | None = None
    judge_score: int | None = None
    risk_level: RiskLevel = RiskLevel.MEDIUM
    scope: str = "global"
    expiry: datetime | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    digest: str
    provenance: ArtifactProvenance = Field(default_factory=ArtifactProvenance)
    signature: ArtifactSignature | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class PromotionTransition(BaseModel):
    """One state transition record."""

    transition_id: str
    from_state: PromotionState
    to_state: PromotionState
    at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    actor: str = "aria-system"
    reason_code: str = "state_transition"
    notes: str = ""
    metrics_snapshot: dict[str, Any] = Field(default_factory=dict)
    attribution: dict[str, Any] = Field(default_factory=dict)


class RolloutSnapshot(BaseModel):
    """Mutable rollout state for one artifact version."""

    artifact_id: str
    version: int
    state: PromotionState = PromotionState.PROPOSED
    transitions: list[PromotionTransition] = Field(default_factory=list)
    rollout_percent: int = 0
    segments: list[str] = Field(default_factory=list)
    rollback_reasons: list[str] = Field(default_factory=list)
    latest_eval_report: str | None = None
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ShadowEvaluationResult(BaseModel):
    """Non-invasive shadow execution outcome."""

    artifact_id: str
    version: int
    would_have_fired: bool
    false_positive_risk: float
    estimated_benefit: float
    matched_signals: list[str] = Field(default_factory=list)
    context_digest: str


class RollbackEvaluation(BaseModel):
    """Controller output for rollback decision."""

    should_rollback: bool
    reasons: list[str] = Field(default_factory=list)
    metrics: dict[str, Any] = Field(default_factory=dict)
