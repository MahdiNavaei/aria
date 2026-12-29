"""Schema definitions for golden traces."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from typing import Any, cast

import yaml
from pydantic import BaseModel, Field

SEMVER_PARTS = 3


class OutcomeType(str, Enum):
    """Supported expected-outcome categories."""

    TASK_COMPLETED = "task_completed"
    STATE_REACHED = "state_reached"
    DATA_EXTRACTED = "data_extracted"
    ACTION_PERFORMED = "action_performed"


class ExpectedOutcome(BaseModel):
    """Expected outcome for a golden trace."""

    outcome_type: OutcomeType
    description: str
    verification_key: str
    expected_value: Any
    tolerance: float = 0.0
    exact_match: bool = False
    contains: str | None = None


class TraceStep(BaseModel):
    """Single step in a golden trace."""

    step_index: int
    capability: str
    parameters: dict[str, Any]
    expected_success: bool = True
    expected_duration_ms_max: int | None = None
    verify_observation: bool = True
    observation_checks: list[dict[str, Any]] = Field(default_factory=list)


def _version_tuple(raw: str) -> tuple[int, int, int]:
    parts = raw.split(".", 2)
    normalized = []
    for part in parts:
        digits = "".join(ch for ch in part if ch.isdigit())
        normalized.append(int(digits) if digits else 0)
    while len(normalized) < SEMVER_PARTS:
        normalized.append(0)
    return cast("tuple[int, int, int]", tuple(normalized[:SEMVER_PARTS]))


class GoldenTrace(BaseModel):
    """Versioned trace used for regression testing."""

    id: str
    version: str
    min_compatible_version: str | None = None

    domain: str
    description: str
    tags: list[str] = Field(default_factory=list)

    teacher_approved: bool = False
    teacher_feedback_id: str | None = None
    approved_at: datetime | None = None
    approved_by: str | None = None

    steps: list[TraceStep]
    expected_outcomes: list[ExpectedOutcome]

    timeout_seconds: int = 300
    allow_partial_success: bool = False
    source_trace_id: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def from_yaml(cls, path: str | Path) -> GoldenTrace:
        """Load a golden trace from a YAML file."""
        source = Path(path)
        data = yaml.safe_load(source.read_text(encoding="utf-8")) or {}
        return cls.model_validate(data)

    def to_yaml(self, path: str | Path) -> None:
        """Write this golden trace as YAML."""
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = self.model_dump(mode="json")
        target.write_text(
            yaml.safe_dump(payload, allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )

    def is_compatible_with(self, version: str) -> bool:
        """Return True when trace can run for the provided application version."""
        if not self.min_compatible_version:
            return True
        return _version_tuple(version) >= _version_tuple(self.min_compatible_version)
