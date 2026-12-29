"""Skill-model compatibility matrix for safe model upgrades."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum

from pydantic import BaseModel, Field


class CompatibilityStatus(str, Enum):
    """Compatibility status between one skill and one model."""

    UNVERIFIED = "unverified"
    VERIFIED = "verified"
    DEGRADED = "degraded"
    INCOMPATIBLE = "incompatible"


class SkillCompatibilityRecord(BaseModel):
    """Verification record for one skill/model pair."""

    skill_id: str
    model_fingerprint: str
    status: CompatibilityStatus = CompatibilityStatus.UNVERIFIED
    verified_at: datetime | None = None
    baseline_success_rate: float | None = None
    current_success_rate: float | None = None
    performance_delta: float | None = None
    traces: list[str] = Field(default_factory=list)


class SkillModelCompatibilityMatrix:
    """In-memory compatibility matrix."""

    def __init__(self) -> None:
        self._skills: set[str] = set()
        self._models: set[str] = set()
        self._matrix: dict[tuple[str, str], SkillCompatibilityRecord] = {}

    def register_skill(self, skill_id: str) -> None:
        """Register skill id."""
        self._skills.add(skill_id)

    def register_model(self, model_fingerprint: str) -> None:
        """Register model fingerprint."""
        self._models.add(model_fingerprint)

    def verify(
        self,
        skill_id: str,
        model_fingerprint: str,
        *,
        success_rate: float,
        traces: list[str] | None = None,
        baseline_success_rate: float | None = None,
    ) -> CompatibilityStatus:
        """Update compatibility status from validation success rate."""
        self.register_skill(skill_id)
        self.register_model(model_fingerprint)

        if success_rate >= 0.95:
            status = CompatibilityStatus.VERIFIED
        elif success_rate >= 0.70:
            status = CompatibilityStatus.DEGRADED
        else:
            status = CompatibilityStatus.INCOMPATIBLE

        delta = None
        if baseline_success_rate is not None:
            delta = success_rate - baseline_success_rate

        record = SkillCompatibilityRecord(
            skill_id=skill_id,
            model_fingerprint=model_fingerprint,
            status=status,
            verified_at=datetime.now(UTC),
            baseline_success_rate=baseline_success_rate,
            current_success_rate=success_rate,
            performance_delta=delta,
            traces=traces or [],
        )
        self._matrix[(skill_id, model_fingerprint)] = record
        return status

    def get_status(self, skill_id: str, model_fingerprint: str) -> CompatibilityStatus:
        """Get compatibility status for pair."""
        record = self._matrix.get((skill_id, model_fingerprint))
        if record is None:
            return CompatibilityStatus.UNVERIFIED
        return record.status

    def get_record(
        self,
        skill_id: str,
        model_fingerprint: str,
    ) -> SkillCompatibilityRecord | None:
        """Get full record for pair."""
        record = self._matrix.get((skill_id, model_fingerprint))
        return record.model_copy(deep=True) if record else None

    def unverified_skills(self, model_fingerprint: str) -> list[str]:
        """List skills that have no verification with model."""
        return [
            skill_id
            for skill_id in sorted(self._skills)
            if self.get_status(skill_id, model_fingerprint) == CompatibilityStatus.UNVERIFIED
        ]

    def incompatible_skills(self, model_fingerprint: str) -> list[str]:
        """List skills marked incompatible for model."""
        return [
            skill_id
            for skill_id in sorted(self._skills)
            if self.get_status(skill_id, model_fingerprint) == CompatibilityStatus.INCOMPATIBLE
        ]


_matrix: SkillModelCompatibilityMatrix | None = None


def get_compatibility_matrix() -> SkillModelCompatibilityMatrix:
    """Return singleton compatibility matrix."""
    global _matrix  # noqa: PLW0603
    if _matrix is None:
        _matrix = SkillModelCompatibilityMatrix()
    return _matrix
