"""Teacher Analyzer — orchestrates offline analysis."""

from __future__ import annotations

import time
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field

from aria.core.artifacts.schemas.trace import ExecutionTrace
from aria.core.artifacts.schemas.trace_store import TraceStore
from aria.teacher.client import TeacherClient, get_teacher_client
from aria.teacher.contract import TeacherFeedback
from aria.teacher.rules import LearningAction, LearningDecision, PromotionRules, get_promotion_rules
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class AnalysisBatch(BaseModel):
    batch_id: str = Field(default_factory=lambda: f"batch-{datetime.now(UTC).timestamp():.0f}")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    traces_analyzed: int = 0
    feedbacks: list[TeacherFeedback] = Field(default_factory=list)
    decisions: list[LearningDecision] = Field(default_factory=list)
    promote_count: int = 0
    partial_count: int = 0
    hold_count: int = 0
    quarantine_count: int = 0
    reject_count: int = 0
    duration_ms: int = 0


class TeacherAnalyzer:
    """Orchestrate Teacher feedback collection and promotion decisions."""

    def __init__(
        self,
        trace_store: TraceStore | None = None,
        client: TeacherClient | None = None,
        rules: PromotionRules | None = None,
    ) -> None:
        self._store = trace_store or TraceStore()
        self._client = client or get_teacher_client()
        self._rules = rules or get_promotion_rules()
        self._feedbacks: dict[str, TeacherFeedback] = {}
        self._decisions: dict[str, LearningDecision] = {}

    async def analyze_trace(self, trace_id: str, task_description: str | None = None) -> tuple[TeacherFeedback, LearningDecision]:
        trace = self._store.load(trace_id)
        if not trace:
            raise ValueError(f"Trace not found: {trace_id}")
        feedback = await self._client.analyze_trace(trace, task_description)
        decision = self._rules.evaluate(feedback)
        self._feedbacks[trace_id] = feedback
        self._decisions[trace_id] = decision
        logger.info("Trace analyzed", trace_id=trace_id, verdict=feedback.verdict.value, decision=decision.action.value)
        return feedback, decision

    async def analyze_batch(self, hours: int = 24, sample_size: int = 10) -> AnalysisBatch:
        t0 = time.time()
        traces = self._store.get_recent(limit=sample_size)
        batch = AnalysisBatch(traces_analyzed=len(traces))
        for trace in traces:
            try:
                fb, dec = await self.analyze_trace(trace.trace_id)
                batch.feedbacks.append(fb)
                batch.decisions.append(dec)
                _ACTION_MAP = {LearningAction.PROMOTE: "promote_count", LearningAction.PARTIAL: "partial_count", LearningAction.HOLD: "hold_count", LearningAction.QUARANTINE: "quarantine_count", LearningAction.REJECT: "reject_count"}
                attr = _ACTION_MAP.get(dec.action)
                if attr:
                    setattr(batch, attr, getattr(batch, attr) + 1)
            except Exception as exc:  # noqa: BLE001
                logger.error("Batch item failed", trace_id=trace.trace_id, error=str(exc))
        batch.duration_ms = int((time.time() - t0) * 1000)
        return batch

    def get_feedback(self, trace_id: str) -> TeacherFeedback | None:
        return self._feedbacks.get(trace_id)

    def get_decision(self, trace_id: str) -> LearningDecision | None:
        return self._decisions.get(trace_id)

    async def get_pending_reviews(self) -> list[tuple[str, TeacherFeedback]]:
        return [(tid, fb) for tid, fb in self._feedbacks.items() if self._decisions.get(tid) and self._decisions[tid].action == LearningAction.HOLD]


_analyzer: TeacherAnalyzer | None = None


def get_teacher_analyzer() -> TeacherAnalyzer:
    global _analyzer  # noqa: PLW0603
    if _analyzer is None:
        _analyzer = TeacherAnalyzer()
    return _analyzer
