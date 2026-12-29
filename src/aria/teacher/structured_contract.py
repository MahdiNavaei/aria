"""Structured teacher critique contract for machine-consumable feedback."""

from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, Field, ValidationError


class TeacherCritique(BaseModel):
    """Strict schema for teacher critiques."""

    verdict: str
    error_type: str
    evidence: list[str] = Field(default_factory=list)
    counterfactual: str
    rule: str
    confidence: float = Field(ge=0.0, le=1.0)
    severity: str
    valid_schema: bool = True

    @classmethod
    def uncertain(cls, reason: str) -> TeacherCritique:
        """Return uncertainty fallback for invalid critiques."""
        return cls(
            verdict="uncertain",
            error_type="reasoning",
            evidence=[f"schema_error:{reason[:160]}"],
            counterfactual="Do not learn from this critique; request explicit human or retry.",
            rule="Ignore malformed teacher outputs.",
            confidence=0.0,
            severity="med",
            valid_schema=False,
        )


_ALLOWED_VERDICTS = {"correct", "incorrect", "unsafe", "uncertain"}
_ALLOWED_ERROR_TYPES = {
    "reasoning",
    "tool-use",
    "assumption",
    "policy",
    "hallucination",
    "UX",
}
_ALLOWED_SEVERITIES = {"low", "med", "high"}


def parse_teacher_critique(raw: str | dict[str, Any]) -> TeacherCritique:
    """Parse and validate strict teacher JSON output."""
    try:
        payload = json.loads(raw) if isinstance(raw, str) else dict(raw)
    except Exception as exc:  # noqa: BLE001
        return TeacherCritique.uncertain(f"invalid_json:{exc}")

    try:
        critique = TeacherCritique.model_validate(payload)
    except ValidationError as exc:
        return TeacherCritique.uncertain(f"validation_error:{exc.errors()[:1]}")

    if critique.verdict not in _ALLOWED_VERDICTS:
        return TeacherCritique.uncertain(f"invalid_verdict:{critique.verdict}")
    if critique.error_type not in _ALLOWED_ERROR_TYPES:
        return TeacherCritique.uncertain(f"invalid_error_type:{critique.error_type}")
    if critique.severity not in _ALLOWED_SEVERITIES:
        return TeacherCritique.uncertain(f"invalid_severity:{critique.severity}")
    return critique

