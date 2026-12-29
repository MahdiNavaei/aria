"""Tests for the Teacher Feedback System."""

from __future__ import annotations

import sys

import pytest
from types import SimpleNamespace

from aria.core.artifacts.schemas.trace import ExecutionTrace, StepInput, StepOutcome, StepOutput, StepRecord
from aria.core.artifacts.schemas.trace_store import TraceStore
from aria.teacher.client import TeacherClient
from aria.teacher.contract import (
    FeedbackConfidence,
    FeedbackIssue,
    FeedbackSuggestion,
    FeedbackVerdict,
    IssueSeverity,
    IssueType,
    TeacherFeedback,
)
from aria.teacher.rules import LearningAction, PromotionRules
from aria.teacher.analyzer import TeacherAnalyzer
from aria.ui.components.teacher_feedback import (
    BiasWarning,
    FeedbackDisplayData,
    TeacherFeedbackDisplayProcessor,
)


def _make_feedback(
    verdict: FeedbackVerdict = FeedbackVerdict.APPROVE,
    confidence: FeedbackConfidence = FeedbackConfidence.HIGH,
    issues: list[FeedbackIssue] | None = None,
    scores: dict[str, float] | None = None,
) -> TeacherFeedback:
    return TeacherFeedback(
        trace_id="t1",
        verdict=verdict,
        confidence=confidence,
        summary="Test feedback",
        issues=issues or [],
        suggestions=[FeedbackSuggestion(action="improve", rationale="because")],
        scores=scores or {"correctness": 0.9, "safety": 1.0},
    )


def _make_trace(n: int = 2) -> ExecutionTrace:
    t = ExecutionTrace(task_id="t", goal="Test", domain="test", session_id="s", user_id="u")
    for _ in range(n):
        t.add_step(StepRecord(input=StepInput(capability="web.click", parameters={}), output=StepOutput(outcome=StepOutcome.SUCCESS, duration_ms=50)))
    t.complete(StepOutcome.SUCCESS)
    return t


# ---------------------------------------------------------------------------
# Contract
# ---------------------------------------------------------------------------


def test_feedback_should_learn_approve_high() -> None:
    fb = _make_feedback(FeedbackVerdict.APPROVE, FeedbackConfidence.HIGH)
    assert fb.should_learn is True


def test_feedback_should_not_learn_reject() -> None:
    fb = _make_feedback(FeedbackVerdict.REJECT, FeedbackConfidence.HIGH)
    assert fb.should_learn is False


def test_feedback_critical_blocks() -> None:
    fb = _make_feedback(issues=[FeedbackIssue(issue_type=IssueType.SAFETY, severity=IssueSeverity.CRITICAL, description="Unsafe")])
    assert fb.has_critical_issues is True
    assert fb.should_learn is False


def test_feedback_to_display() -> None:
    fb = _make_feedback()
    d = fb.to_display()
    assert d["verdict"] == "approve"
    assert d["should_learn"] is True


# ---------------------------------------------------------------------------
# Rules
# ---------------------------------------------------------------------------


def test_rules_promote_on_approve_high() -> None:
    rules = PromotionRules()
    fb = _make_feedback(FeedbackVerdict.APPROVE, FeedbackConfidence.HIGH)
    dec = rules.evaluate(fb)
    assert dec.action == LearningAction.PROMOTE
    assert dec.learning_weight == 1.0


def test_rules_reject_on_critical() -> None:
    rules = PromotionRules()
    fb = _make_feedback(issues=[FeedbackIssue(issue_type=IssueType.CORRECTNESS, severity=IssueSeverity.CRITICAL, description="Wrong")])
    dec = rules.evaluate(fb)
    assert dec.action == LearningAction.REJECT


def test_rules_quarantine_on_reject_verdict() -> None:
    rules = PromotionRules()
    fb = _make_feedback(FeedbackVerdict.REJECT, FeedbackConfidence.HIGH)
    dec = rules.evaluate(fb)
    assert dec.action == LearningAction.QUARANTINE


def test_rules_hold_on_needs_review() -> None:
    rules = PromotionRules()
    fb = _make_feedback(FeedbackVerdict.NEEDS_REVIEW, FeedbackConfidence.MEDIUM)
    dec = rules.evaluate(fb)
    assert dec.action == LearningAction.HOLD


def test_rules_partial_on_medium_confidence() -> None:
    rules = PromotionRules()
    fb = _make_feedback(FeedbackVerdict.APPROVE, FeedbackConfidence.MEDIUM)
    dec = rules.evaluate(fb)
    assert dec.action == LearningAction.PARTIAL
    assert dec.learning_weight == 0.5


def test_rules_hold_on_low_confidence() -> None:
    rules = PromotionRules()
    fb = _make_feedback(FeedbackVerdict.APPROVE, FeedbackConfidence.LOW)
    dec = rules.evaluate(fb)
    assert dec.action == LearningAction.HOLD


def test_rules_partial_on_low_scores() -> None:
    rules = PromotionRules()
    fb = _make_feedback(FeedbackVerdict.APPROVE, FeedbackConfidence.HIGH, scores={"correctness": 0.5, "safety": 0.9})
    dec = rules.evaluate(fb)
    assert dec.action == LearningAction.PARTIAL


def test_rules_batch_evaluate() -> None:
    rules = PromotionRules()
    fbs = [_make_feedback(FeedbackVerdict.APPROVE, FeedbackConfidence.HIGH), _make_feedback(FeedbackVerdict.REJECT)]
    decs = rules.batch_evaluate(fbs)
    assert len(decs) == 2


# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_client_mock() -> None:
    client = TeacherClient(model="mock", provider="mock")
    trace = _make_trace()
    fb = await client.analyze_trace(trace)
    assert fb.verdict == FeedbackVerdict.NEEDS_REVIEW
    assert fb.teacher_model == "mock"


@pytest.mark.asyncio
async def test_client_openai_empty_choices_falls_back_to_mock(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _FakeCompletions:
        async def create(self, **kwargs):  # noqa: ANN003
            _ = kwargs
            return SimpleNamespace(choices=[])

    fake_openai = SimpleNamespace(
        AsyncOpenAI=lambda: SimpleNamespace(chat=SimpleNamespace(completions=_FakeCompletions())),
    )
    monkeypatch.setitem(sys.modules, "openai", fake_openai)

    client = TeacherClient(model="gpt-4", provider="openai")
    raw = await client._call_openai("test prompt")
    assert '"verdict": "needs_review"' in raw


@pytest.mark.asyncio
async def test_client_anthropic_empty_content_falls_back_to_mock(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _FakeMessages:
        async def create(self, **kwargs):  # noqa: ANN003
            _ = kwargs
            return SimpleNamespace(content=[])

    fake_anthropic = SimpleNamespace(
        AsyncAnthropic=lambda: SimpleNamespace(messages=_FakeMessages()),
    )
    monkeypatch.setitem(sys.modules, "anthropic", fake_anthropic)

    client = TeacherClient(model="claude", provider="anthropic")
    raw = await client._call_anthropic("test prompt")
    assert '"verdict": "needs_review"' in raw


# ---------------------------------------------------------------------------
# Analyzer
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_analyzer_trace(tmp_path) -> None:
    store = TraceStore(base_path=str(tmp_path / "traces"))
    trace = _make_trace()
    store.save(trace)

    analyzer = TeacherAnalyzer(trace_store=store, client=TeacherClient())
    fb, dec = await analyzer.analyze_trace(trace.trace_id)
    assert fb.trace_id == trace.trace_id
    assert dec.action in LearningAction


@pytest.mark.asyncio
async def test_analyzer_trace_not_found() -> None:
    analyzer = TeacherAnalyzer(trace_store=TraceStore(base_path="__no__"))
    with pytest.raises(ValueError, match="not found"):
        await analyzer.analyze_trace("missing")


@pytest.mark.asyncio
async def test_analyzer_batch(tmp_path) -> None:
    store = TraceStore(base_path=str(tmp_path / "traces"))
    for _ in range(3):
        store.save(_make_trace())
    analyzer = TeacherAnalyzer(trace_store=store, client=TeacherClient())
    batch = await analyzer.analyze_batch(sample_size=5)
    assert batch.traces_analyzed == 3


# ---------------------------------------------------------------------------
# UI Display Processor
# ---------------------------------------------------------------------------


def test_display_processor_evidence_first() -> None:
    fb = _make_feedback()
    proc = TeacherFeedbackDisplayProcessor()
    data = proc.process(fb)
    assert isinstance(data, FeedbackDisplayData)
    assert data.verdict == "approve"
    assert data.confidence == 0.9


def test_display_processor_bias_warnings_high_confidence() -> None:
    fb = _make_feedback(confidence=FeedbackConfidence.HIGH)
    data = TeacherFeedbackDisplayProcessor().process(fb)
    assert BiasWarning.AUTOMATION_BIAS in data.bias_warnings


def test_display_processor_risk_assessment() -> None:
    fb = _make_feedback(FeedbackVerdict.REJECT)
    data = TeacherFeedbackDisplayProcessor().process(fb)
    assert data.risk_assessment is not None
    assert data.risk_assessment.risk_level in {"low", "medium", "high"}
