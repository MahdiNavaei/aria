"""Learning event payloads."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class SkillCreatedPayload(BaseModel):
    """Payload for learning.skill.created events."""

    model_config = ConfigDict(extra="forbid")

    skill_id: str
    skill_ref: str
    reason: str | None = None
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)


class PolicyUpdatedPayload(BaseModel):
    """Payload for learning.policy.updated events."""

    model_config = ConfigDict(extra="forbid")

    policy_id: str
    policy_ref: str
    reason: str | None = None
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)


class LearningArtifactPayload(BaseModel):
    """Payload for learning.artifact events."""

    model_config = ConfigDict(extra="forbid")

    artifact_type: Literal["skill", "policy", "selector", "ui_ref_update"]
    artifact_id: str
    artifact_ref: str
    reason: str | None = None
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    metadata: dict[str, str] = Field(default_factory=dict)
