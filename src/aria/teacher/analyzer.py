"""Teacher Analyzer — orchestrates offline analysis."""

from __future__ import annotations

import json
import os
import time
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from aria.core.artifacts.schemas.trace import ExecutionTrace
from aria.core.artifacts.schemas.trace_store import TraceStore
from aria.core.task_scope import active_task_scope, current_task_scope
from aria.core.teacher_judge.redaction import OutboundRedactor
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
        self._runtime_scope = current_task_scope()
        self._store = trace_store or TraceStore()
        self._client = client or get_teacher_client()
        self._rules = rules or get_promotion_rules()
        self._feedbacks: dict[str, TeacherFeedback] = {}
        self._decisions: dict[str, LearningDecision] = {}

    def _scope_matches(self) -> bool:
        scope = current_task_scope()
        return scope is self._runtime_scope and (scope is None or active_task_scope(scope.session_id) is scope)

    def _owned_trace(self, trace_id: str) -> ExecutionTrace | None:
        if not self._scope_matches():
            return None
        trace = self._store.load(trace_id)
        scope = self._runtime_scope
        if trace is None or (scope is not None and (trace.user_id != scope.user_id or trace.session_id != scope.session_id)):
            return None
        return trace

    async def analyze_trace(self, trace_id: str, task_description: str | None = None) -> tuple[TeacherFeedback, LearningDecision]:
        trace = self._owned_trace(trace_id)
        if trace is None:
            raise ValueError("Trace not found")
        feedback = await self._client.analyze_trace(trace, task_description)
        if not self._scope_matches():
            raise ValueError("Trace not found")
        decision = self._rules.evaluate(feedback)
        self._feedbacks[trace_id] = feedback
        self._decisions[trace_id] = decision
        logger.info("Trace analyzed", trace_id=trace_id, verdict=feedback.verdict.value, decision=decision.action.value)
        return feedback, decision

    async def analyze_batch(self, hours: int = 24, sample_size: int = 10) -> AnalysisBatch:
        if not self._scope_matches() or self._runtime_scope is not None:
            raise ValueError("Broad analysis is unavailable in task scopes")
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

    async def analyze_selected(self, trace_ids: list[str]) -> tuple[dict[str, TeacherFeedback], dict[str, str]]:
        """Analyze only explicitly named traces, never substitute recent ones."""
        if not self._scope_matches() or not 1 <= len(trace_ids) <= 20 or len(set(trace_ids)) != len(trace_ids):
            raise ValueError("Invalid trace selection")
        results: dict[str, TeacherFeedback] = {}
        errors: dict[str, str] = {}
        for trace_id in trace_ids:
            try:
                feedback, _ = await self.analyze_trace(trace_id)
                results[trace_id] = feedback
            except Exception:  # noqa: BLE001
                errors[trace_id] = "trace_unavailable"
        return results, errors

    def get_feedback(self, trace_id: str) -> TeacherFeedback | None:
        return self._feedbacks.get(trace_id) if self._scope_matches() else None

    def get_decision(self, trace_id: str) -> LearningDecision | None:
        return self._decisions.get(trace_id) if self._scope_matches() else None

    async def get_pending_reviews(self) -> list[tuple[str, TeacherFeedback]]:
        if not self._scope_matches():
            return []
        return [(tid, fb) for tid, fb in self._feedbacks.items() if self._decisions.get(tid) and self._decisions[tid].action == LearningAction.HOLD]

    def record_human_review(self, trace_id: str, *, principal_id: str, verdict: str, notes: str) -> dict[str, Any]:
        """Administrative audit only, not a promotion or action approval."""
        if not self._scope_matches() or self._runtime_scope is not None or not principal_id:
            raise ValueError("Administrative review unavailable")
        feedback = self.get_feedback(trace_id)
        if feedback is None:
            raise ValueError("No teacher feedback for this trace")
        if verdict not in {"approve", "reject", "needs_review"} or len(notes) > 2000:
            raise ValueError("Invalid review")
        record = {"review_id": str(uuid4()), "trace_id": trace_id, "feedback_id": feedback.feedback_id,
                  "reviewer": principal_id, "human_verdict": verdict, "teacher_verdict": feedback.verdict.value,
                  "notes": OutboundRedactor().sanitize_text(notes), "created_at": datetime.now(UTC).isoformat(),
                  "status": "recorded", "promotion_applied": False}
        directory = self._store.base_path / "_teacher_reviews"
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        path = directory / f"{record['review_id']}.json"
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(record, handle, ensure_ascii=False)
                handle.flush()
                os.fsync(handle.fileno())
        except BaseException:
            path.unlink(missing_ok=True)
            raise
        return record


_analyzer: TeacherAnalyzer | None = None


def get_teacher_analyzer() -> TeacherAnalyzer:
    global _analyzer  # noqa: PLW0603
    scope = current_task_scope()
    if scope is not None:
        if active_task_scope(scope.session_id) is not scope:
            raise RuntimeError("task_runtime_scope_invalid")
        return scope.service("teacher_analyzer", TeacherAnalyzer)
    if _analyzer is None:
        _analyzer = TeacherAnalyzer()
    return _analyzer
