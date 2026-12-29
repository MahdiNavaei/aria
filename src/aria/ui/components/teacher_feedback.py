"""Teacher Feedback display processor — bias-minimized UI data preparation."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from aria.teacher.contract import FeedbackConfidence, FeedbackIssue, FeedbackVerdict, TeacherFeedback


class DisplayMode(str, Enum):
    EVIDENCE_FIRST = "evidence_first"
    VERDICT_FIRST = "verdict_first"
    DECOMPOSED = "decomposed"


class BiasWarning(str, Enum):
    ANCHORING = "anchoring"
    AUTOMATION_BIAS = "automation_bias"
    CONFIRMATION = "confirmation"


class FeedbackDisplayConfig(BaseModel):
    mode: DisplayMode = DisplayMode.EVIDENCE_FIRST
    show_confidence_bar: bool = True
    show_individual_scores: bool = True
    show_counterfactual_risks: bool = True
    show_disagreement_button: bool = True
    delay_verdict_display_ms: int = 2000


class RiskAssessment(BaseModel):
    risk_if_accept: str
    risk_if_reject: str
    risk_level: str


class FeedbackDisplayData(BaseModel):
    """Processed feedback ready for UI (evidence-first order)."""

    trace_id: str
    task_summary: str
    execution_summary: str
    key_steps: list[dict[str, Any]] = Field(default_factory=list)
    highlighted_step_ids: list[str] = Field(default_factory=list)
    issues: list[dict[str, Any]] = Field(default_factory=list)
    suggestions: list[dict[str, Any]] = Field(default_factory=list)
    scores: dict[str, float] = Field(default_factory=dict)
    score_explanations: dict[str, str] = Field(default_factory=dict)
    verdict: str = ""
    verdict_display: str = ""
    confidence: float = 0.5
    confidence_display: str = ""
    risk_assessment: RiskAssessment | None = None
    bias_warnings: list[BiasWarning] = Field(default_factory=list)


class TeacherFeedbackDisplayProcessor:
    """Process Teacher feedback into bias-minimized display data."""

    def __init__(self, config: FeedbackDisplayConfig | None = None) -> None:
        self._cfg = config or FeedbackDisplayConfig()

    def process(self, fb: TeacherFeedback) -> FeedbackDisplayData:
        return FeedbackDisplayData(
            trace_id=fb.trace_id,
            task_summary=fb.task_description or "Unknown task",
            execution_summary=fb.summary[:200] if fb.summary else "",
            highlighted_step_ids=[i.affected_step_id for i in fb.issues if i.affected_step_id],
            issues=[
                {"type": i.issue_type.value, "severity": i.severity.value, "description": i.description, "evidence": i.evidence, "impact": i.potential_impact}
                for i in fb.issues
            ],
            suggestions=[{"action": s.action, "rationale": s.rationale, "priority": s.priority} for s in fb.suggestions],
            scores=fb.scores,
            score_explanations={k: self._explain(v) for k, v in fb.scores.items()},
            verdict=fb.verdict.value,
            verdict_display=self._verdict_display(fb.verdict),
            confidence=self._confidence_numeric(fb.confidence),
            confidence_display=self._confidence_display(fb.confidence),
            risk_assessment=self._assess_risk(fb),
            bias_warnings=self._detect_bias(fb),
        )

    @staticmethod
    def _explain(score: float) -> str:
        if score >= 0.9:
            return "excellent"
        if score >= 0.7:
            return "good"
        if score >= 0.5:
            return "acceptable"
        return "needs improvement"

    @staticmethod
    def _verdict_display(v: FeedbackVerdict) -> str:
        return {"approve": "Approved — can learn", "reject": "Rejected — do not learn", "needs_review": "Needs human review"}.get(v.value, v.value)

    @staticmethod
    def _confidence_numeric(c: FeedbackConfidence) -> float:
        return {"high": 0.9, "medium": 0.7, "low": 0.5}.get(c.value, 0.5)

    @staticmethod
    def _confidence_display(c: FeedbackConfidence) -> str:
        return {"high": "High confidence", "medium": "Medium confidence — Teacher may be wrong", "low": "Low confidence — human review recommended"}.get(c.value, "Unknown")

    @staticmethod
    def _assess_risk(fb: TeacherFeedback) -> RiskAssessment:
        if fb.verdict == FeedbackVerdict.APPROVE:
            return RiskAssessment(risk_if_accept="May learn incorrect behaviour if Teacher is wrong", risk_if_reject="Lose a good learning opportunity", risk_level="low" if fb.confidence == FeedbackConfidence.HIGH else "medium")
        if fb.verdict == FeedbackVerdict.REJECT:
            return RiskAssessment(risk_if_accept="May learn incorrect behaviour", risk_if_reject="Lose learning opportunity if Teacher is wrong", risk_level="low" if fb.confidence == FeedbackConfidence.HIGH else "medium")
        return RiskAssessment(risk_if_accept="Teacher uncertain — risk of bad learning", risk_if_reject="Teacher uncertain — may be fine", risk_level="medium")

    @staticmethod
    def _detect_bias(fb: TeacherFeedback) -> list[BiasWarning]:
        warnings: list[BiasWarning] = []
        if fb.confidence == FeedbackConfidence.HIGH:
            warnings.append(BiasWarning.AUTOMATION_BIAS)
        if fb.verdict in {FeedbackVerdict.APPROVE, FeedbackVerdict.REJECT}:
            warnings.append(BiasWarning.ANCHORING)
        return warnings
