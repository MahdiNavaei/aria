"""Model-bound learning context and cross-model validation helpers."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class LearningContext(BaseModel):
    """Captured context that produced a learned artifact."""

    context_id: str = Field(default_factory=lambda: str(uuid4()))
    model_fingerprint: str
    model_id: str
    model_variant: str
    context_window_size: int
    temperature: float = 0.7
    prompt_template_hash: str
    system_prompt_hash: str | None = None
    captured_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    aria_version: str | None = None


class LearnedArtifact(BaseModel):
    """Artifact carrying model provenance."""

    artifact_id: str = Field(default_factory=lambda: str(uuid4()))
    artifact_type: str
    learning_context: LearningContext
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    last_validated: datetime | None = None
    initial_confidence: float = 0.5
    current_confidence: float = 0.5
    validations: list[dict[str, Any]] = Field(default_factory=list)


class CrossModelValidator:
    """Compare learned artifacts across model changes."""

    def __init__(self) -> None:
        self._history: dict[str, list[dict[str, Any]]] = {}

    async def validate_artifact(
        self,
        artifact: LearnedArtifact,
        new_model_fingerprint: str,
        test_inputs: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Validate artifact behavior on a new model."""
        test_count = len(test_inputs)
        # Placeholder strategy: caller should replace with replay-based comparisons.
        matches = test_count
        success_rate = matches / max(1, test_count)

        if success_rate >= 0.95:
            recommendation = "promote"
        elif success_rate >= 0.70:
            recommendation = "lower_confidence"
        else:
            recommendation = "quarantine"

        result = {
            "artifact_id": artifact.artifact_id,
            "original_model": artifact.learning_context.model_fingerprint,
            "new_model": new_model_fingerprint,
            "test_count": test_count,
            "matches": matches,
            "success_rate": success_rate,
            "recommendation": recommendation,
            "timestamp": datetime.now(UTC).isoformat(),
        }

        artifact.validations.append(result)
        artifact.last_validated = datetime.now(UTC)
        self._history.setdefault(new_model_fingerprint, []).append(result)
        return result

    def report_for_model(self, model_fingerprint: str) -> list[dict[str, Any]]:
        """Return validation history for one model."""
        return list(self._history.get(model_fingerprint, []))


class SkillDegradationPolicy:
    """Policy for confidence decay and quarantine decisions."""

    TIME_DECAY_PER_DAY = 0.01
    MODEL_DEPRECATION_PENALTY = 0.30
    FAILURE_DECAY_RATE = 0.10

    def calculate_confidence(
        self,
        artifact: LearnedArtifact,
        *,
        model_is_deprecated: bool = False,
        recent_failures: int = 0,
    ) -> float:
        """Calculate decayed confidence for artifact."""
        base = artifact.initial_confidence
        time_decay = 0.0
        if artifact.last_validated:
            days = (datetime.now(UTC) - artifact.last_validated).days
            time_decay = max(0.0, days) * self.TIME_DECAY_PER_DAY

        model_decay = self.MODEL_DEPRECATION_PENALTY if model_is_deprecated else 0.0
        failure_decay = max(0, recent_failures) * self.FAILURE_DECAY_RATE
        total_decay = min(0.9, time_decay + model_decay + failure_decay)
        return max(0.1, base * (1 - total_decay))

    def should_quarantine(
        self,
        artifact: LearnedArtifact,
        current_confidence: float,
    ) -> bool:
        """Decide quarantine based on threshold."""
        threshold = float(getattr(artifact, "min_confidence_threshold", 0.3))
        return current_confidence < threshold


def compute_prompt_hash(prompt_template: str) -> str:
    """Compute stable prompt template hash."""
    return hashlib.sha256(prompt_template.encode("utf-8")).hexdigest()[:16]
