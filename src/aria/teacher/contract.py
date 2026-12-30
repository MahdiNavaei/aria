"""Teacher Feedback Contract — structured format for Teacher LLM feedback."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class FeedbackVerdict(str, Enum):
    APPROVE = "approve"
    REJECT = "reject"
    NEEDS_REVIEW = "needs_review"


class FeedbackConfidence(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class IssueType(str, Enum):
    SAFETY = "safety"
    EFFICIENCY = "efficiency"
    CORRECTNESS = "correctness"
    POLICY = "policy"
    UX = "ux"
    ROBUSTNESS = "robustness"


class IssueSeverity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class FeedbackIssue(BaseModel):
    issue_type: IssueType
    severity: IssueSeverity
    description: str
    affected_step_id: str | None = None
    evidence: str | None = None
    potential_impact: str | None = None


class FeedbackSuggestion(BaseModel):
    action: str
    rationale: str
    priority: int = 1
    auto_applicable: bool = False


class TeacherFeedback(BaseModel):
    """Complete structured feedback from Teacher LLM."""

    feedback_id: str = Field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))

    trace_id: str
    task_description: str | None = None

    verdict: FeedbackVerdict
    confidence: FeedbackConfidence
    summary: str = ""

    issues: list[FeedbackIssue] = Field(default_factory=list)
    suggestions: list[FeedbackSuggestion] = Field(default_factory=list)
    scores: dict[str, float] = Field(default_factory=dict)

    teacher_model: str | None = None
    analysis_source: str = "legacy_unverified"
    requested_teacher_model: str | None = None
    analysis_duration_ms: int | None = None

    @property
    def has_critical_issues(self) -> bool:
        return any(i.severity == IssueSeverity.CRITICAL for i in self.issues)

    @property
    def should_learn(self) -> bool:
        return (
            self.analysis_source not in {"mock", "unavailable", "invalid_response", "external_structural"}
            and self.verdict == FeedbackVerdict.APPROVE
            and self.confidence in {FeedbackConfidence.HIGH, FeedbackConfidence.MEDIUM}
            and not self.has_critical_issues
        )

    def to_display(self) -> dict[str, Any]:
        return {
            "verdict": self.verdict.value,
            "confidence": self.confidence.value,
            "summary": self.summary,
            "issues_count": len(self.issues),
            "critical_issues": self.has_critical_issues,
            "suggestions_count": len(self.suggestions),
            "should_learn": self.should_learn,
            "scores": self.scores,
            "analysis_source": self.analysis_source,
            "teacher_model": self.teacher_model,
            "requested_teacher_model": self.requested_teacher_model,
        }
