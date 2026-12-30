"""Learning Promotion Rules — deterministic decision from Teacher feedback."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum

from pydantic import BaseModel, Field

from aria.teacher.contract import FeedbackConfidence, FeedbackVerdict, TeacherFeedback
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class LearningAction(str, Enum):
    PROMOTE = "promote"
    QUARANTINE = "quarantine"
    REJECT = "reject"
    HOLD = "hold"
    PARTIAL = "partial"


class LearningDecision(BaseModel):
    decision_id: str = Field(default_factory=lambda: f"ld-{datetime.now(UTC).timestamp():.0f}")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    trace_id: str
    feedback_id: str
    action: LearningAction
    reason: str
    rules_applied: list[str] = Field(default_factory=list)
    learning_weight: float = 1.0
    constraints: list[str] = Field(default_factory=list)


class PromotionRules:
    """Deterministic rules mapping Teacher feedback to learning actions.

    Hierarchy:
    1. Critical issues -> REJECT
    2. REJECT verdict -> QUARANTINE
    3. NEEDS_REVIEW -> HOLD
    4. APPROVE + HIGH -> PROMOTE (or PARTIAL if low scores)
    5. APPROVE + MEDIUM -> PARTIAL
    6. APPROVE + LOW -> HOLD
    """

    def __init__(self) -> None:
        self._min_score = 0.7
        self._partial_weight = 0.5

    def evaluate(self, fb: TeacherFeedback) -> LearningDecision:
        rules: list[str] = []

        # Rule 1
        if fb.has_critical_issues:
            rules.append("R1: critical issues")
            return LearningDecision(trace_id=fb.trace_id, feedback_id=fb.feedback_id, action=LearningAction.REJECT, reason="Critical issues", rules_applied=rules, learning_weight=0.0)

        # Rule 2
        if fb.verdict == FeedbackVerdict.REJECT:
            rules.append("R2: verdict=REJECT")
            return LearningDecision(trace_id=fb.trace_id, feedback_id=fb.feedback_id, action=LearningAction.QUARANTINE, reason=f"Rejected: {fb.summary[:100]}", rules_applied=rules, learning_weight=0.0)

        # Rule 3
        if fb.verdict == FeedbackVerdict.NEEDS_REVIEW:
            rules.append("R3: verdict=NEEDS_REVIEW")
            return LearningDecision(trace_id=fb.trace_id, feedback_id=fb.feedback_id, action=LearningAction.HOLD, reason="Human review required", rules_applied=rules, learning_weight=0.0)

        # Legacy structural external analysis is not the independent
        # Judge-gated learning path. Never auto-promote a mock or partial
        # structural assessment even if it happens to say APPROVE.
        if fb.analysis_source in {"mock", "unavailable", "invalid_response", "external_structural"}:
            return LearningDecision(trace_id=fb.trace_id, feedback_id=fb.feedback_id,
                                    action=LearningAction.HOLD, reason="Independent review required",
                                    rules_applied=["R3b: advisory source"], learning_weight=0.0)

        # APPROVE path
        rules.append("R4: verdict=APPROVE")

        if fb.confidence == FeedbackConfidence.HIGH:
            rules.append("R4a: HIGH confidence")
            if fb.scores and min(fb.scores.values()) < self._min_score:
                rules.append(f"R4b: low score ({min(fb.scores.values()):.2f})")
                return LearningDecision(trace_id=fb.trace_id, feedback_id=fb.feedback_id, action=LearningAction.PARTIAL, reason="Approved but low scores", rules_applied=rules, learning_weight=self._partial_weight)
            return LearningDecision(trace_id=fb.trace_id, feedback_id=fb.feedback_id, action=LearningAction.PROMOTE, reason="Approved + high confidence", rules_applied=rules, learning_weight=1.0)

        if fb.confidence == FeedbackConfidence.MEDIUM:
            rules.append("R5: MEDIUM confidence")
            return LearningDecision(trace_id=fb.trace_id, feedback_id=fb.feedback_id, action=LearningAction.PARTIAL, reason="Approved + medium confidence", rules_applied=rules, learning_weight=self._partial_weight, constraints=["Verify results"])

        # LOW confidence
        rules.append("R6: LOW confidence")
        return LearningDecision(trace_id=fb.trace_id, feedback_id=fb.feedback_id, action=LearningAction.HOLD, reason="Low confidence", rules_applied=rules, learning_weight=0.0)

    def batch_evaluate(self, feedbacks: list[TeacherFeedback]) -> list[LearningDecision]:
        return [self.evaluate(fb) for fb in feedbacks]


_rules: PromotionRules | None = None


def get_promotion_rules() -> PromotionRules:
    global _rules  # noqa: PLW0603
    if _rules is None:
        _rules = PromotionRules()
    return _rules
