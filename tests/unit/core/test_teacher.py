"""Tests for the Teacher Feedback System."""

from __future__ import annotations

import json
import secrets
import sys
from types import SimpleNamespace

import httpx
import pytest

from aria.core.artifacts.schemas.trace import (
    ExecutionTrace,
    StepInput,
    StepOutcome,
    StepOutput,
    StepRecord,
)
from aria.core.artifacts.schemas.trace_store import TraceStore
from aria.core.task_scope import task_runtime_scope
from aria.teacher.analyzer import TeacherAnalyzer, get_teacher_analyzer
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
    assert fb.analysis_source == "mock" and not fb.should_learn


@pytest.mark.asyncio
async def test_client_openai_empty_choices_is_unavailable_not_mock(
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
    feedback = await client.analyze_trace(_make_trace())
    assert feedback.verdict == FeedbackVerdict.NEEDS_REVIEW
    assert feedback.analysis_source == "unavailable" and feedback.teacher_model is None
    assert feedback.requested_teacher_model == "gpt-4" and not feedback.should_learn


@pytest.mark.asyncio
async def test_client_anthropic_empty_content_is_unavailable_not_mock(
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
    feedback = await client.analyze_trace(_make_trace())
    assert feedback.verdict == FeedbackVerdict.NEEDS_REVIEW
    assert feedback.analysis_source == "unavailable" and feedback.teacher_model is None
    assert feedback.requested_teacher_model == "claude" and not feedback.should_learn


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


async def test_external_teacher_only_receives_structural_input_and_cannot_promote(monkeypatch):
    captured = []
    class Fake:
        async def create(self, **kwargs):
            captured.append(kwargs)
            raw = json.dumps({"verdict": "approve", "confidence": "high", "summary": "structural success",
                              "issues": [], "suggestions": [], "scores": {"correctness": 1.0, "safety": 1.0}})
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=raw))])
    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(
        AsyncOpenAI=lambda: SimpleNamespace(chat=SimpleNamespace(completions=Fake()))))
    trace = _make_trace()
    trace.goal = "private goal alice@example.org token=private-secret"
    trace.steps[0].input.parameters = {"password": "do-not-export"}
    trace.steps[0].output.error = "private personal data"
    fb = await TeacherClient(model="configured-test", provider="openai").analyze_trace(trace, "user private text")
    prompt = str(captured)
    for value in ("alice@example.org", "private-secret", "do-not-export", "private personal data", "user private text"):
        assert value not in prompt
    assert "web.click" in prompt
    assert fb.analysis_source == "external_structural" and fb.teacher_model == "configured-test"
    assert fb.verdict == FeedbackVerdict.APPROVE and not fb.should_learn
    assert PromotionRules().evaluate(fb).action == LearningAction.HOLD


async def test_scoped_teacher_does_not_read_other_owner_or_global_cache(tmp_path):
    store = TraceStore(base_path=str(tmp_path / "traces"))
    own, other = _make_trace(), _make_trace()
    other.user_id = "other"
    other.session_id = "other-session"
    store.save(own)
    store.save(other)
    global_analyzer = TeacherAnalyzer(trace_store=store, client=TeacherClient())
    async with task_runtime_scope("s", "u"):
        scoped = TeacherAnalyzer(trace_store=store, client=TeacherClient())
        assert get_teacher_analyzer() is get_teacher_analyzer()
        fb, _ = await scoped.analyze_trace(own.trace_id)
        assert fb.trace_id == own.trace_id
        with pytest.raises(ValueError, match="Trace not found"):
            await scoped.analyze_trace(other.trace_id)
        with pytest.raises(ValueError, match="Trace not found"):
            await global_analyzer.analyze_trace(own.trace_id)
        with pytest.raises(ValueError, match="Broad analysis"):
            await scoped.analyze_batch()
    async with task_runtime_scope("other-session", "other"):
        assert scoped.get_feedback(own.trace_id) is None
        assert await scoped.get_pending_reviews() == []
        with pytest.raises(ValueError, match="Trace not found"):
            await scoped.analyze_trace(own.trace_id)


async def test_actual_admin_teacher_api_uses_selected_ids_and_records_review(tmp_path, monkeypatch):
    from aria.api.main import app
    from aria.config import get_settings
    store = TraceStore(base_path=str(tmp_path / "traces"))
    target, unrelated = _make_trace(), _make_trace()
    store.save(target)
    store.save(unrelated)
    analyzer = TeacherAnalyzer(trace_store=store, client=TeacherClient())
    monkeypatch.setattr("aria.api.routes.teacher.get_teacher_analyzer", lambda: analyzer)
    tokens = {x: secrets.token_urlsafe(32) for x in ("review-admin", "normal-user")}
    monkeypatch.setattr(get_settings().api.auth, "tokens", tokens)
    monkeypatch.setattr(get_settings().api.auth, "admin_principals", ["review-admin"])
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        path = "/api/teacher/batch"
        assert (await client.post(path, json={"trace_ids": [target.trace_id]})).status_code == 401
        assert (await client.post(path, json={"trace_ids": [target.trace_id]}, headers={"X-API-Key": tokens["normal-user"]})).status_code == 403
        headers = {"X-API-Key": tokens["review-admin"]}
        result = await client.post(path, json={"trace_ids": [target.trace_id, "missing"]}, headers=headers)
        assert result.status_code == 200 and result.json()["analyzed"] == 1
        assert set(result.json()["results"]) == {target.trace_id}
        assert result.json()["errors"] == {"missing": "trace_unavailable"}
        assert analyzer.get_feedback(unrelated.trace_id) is None
        review = await client.post(f"/api/teacher/human-review/{target.trace_id}",
                                   json={"verdict": "approve", "notes": "reviewed synthetic trace", "reviewer": "forged"},
                                   headers=headers)
        assert review.status_code == 200, review.text
        record = review.json()
        assert record["reviewer"] == "review-admin" and record["promotion_applied"] is False
        path = store.base_path / "_teacher_reviews" / (record["review_id"] + ".json")
        assert json.loads(path.read_text()) == record
        assert (await client.post("/api/teacher/batch", json={"trace_ids": [target.trace_id, target.trace_id]}, headers=headers)).status_code == 400
