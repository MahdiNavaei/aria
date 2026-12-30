from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from aria.core.learning.guardrails import (
    LearningGuardrails,
    LearningState,
)
from aria.core.trust import TrustLevel
from aria.replay.result import ReplayStatus
from aria.teacher import LearningAction


class _FakeTrustEnvelope:
    def __init__(self, level: TrustLevel) -> None:
        self.level = level


class _FakeTeacherAnalyzer:
    def __init__(
        self,
        action: LearningAction = LearningAction.PROMOTE,
        weight: float = 1.0,
    ) -> None:
        self.action = action
        self.weight = weight
        self.calls: list[str] = []

    async def analyze_trace(self, trace_id: str, task_description: str | None = None):
        _ = task_description
        self.calls.append(trace_id)
        feedback = SimpleNamespace(feedback_id=f"fb-{trace_id}")
        decision = SimpleNamespace(action=self.action, learning_weight=self.weight)
        return feedback, decision


class _FakeFailureAnalyzer:
    def __init__(self) -> None:
        self.records: list[dict[str, object]] = []

    async def record_failure(self, **kwargs):
        self.records.append(kwargs)


class _FakeReplayEngine:
    def __init__(self, status: ReplayStatus = ReplayStatus.SUCCESS) -> None:
        self.status = status
        self.calls: list[str] = []

    async def replay(self, trace_id: str):
        self.calls.append(trace_id)
        return SimpleNamespace(status=self.status)


@pytest.mark.asyncio
async def test_propose_learning_respects_low_trust_constraints() -> None:
    guardrails = LearningGuardrails(
        trust_envelope=_FakeTrustEnvelope(TrustLevel.LOW),
        teacher_analyzer=_FakeTeacherAnalyzer(),
        failure_analyzer=_FakeFailureAnalyzer(),
        replay_engine=_FakeReplayEngine(),
    )

    item = await guardrails.propose_learning(
        item_type="skill",
        name="apply_job_form",
        content={"steps": ["click", "fill", "submit"]},
        source_trace_id="trace-1",
    )

    assert item is None


@pytest.mark.asyncio
async def test_validate_learning_promotes_after_multitrace_and_teacher_approval() -> None:
    teacher = _FakeTeacherAnalyzer(action=LearningAction.PROMOTE)
    replay = _FakeReplayEngine(status=ReplayStatus.SUCCESS)
    guardrails = LearningGuardrails(
        trust_envelope=_FakeTrustEnvelope(TrustLevel.HIGH),
        teacher_analyzer=teacher,
        failure_analyzer=_FakeFailureAnalyzer(),
        replay_engine=replay,
    )

    item = await guardrails.propose_learning(
        item_type="skill",
        name="edit_resume",
        content={"flow": "open->edit->save"},
        source_trace_id="trace-promote",
        domain="cursor",
    )
    assert item is not None

    for index in range(item.required_validations):
        ok = await guardrails.validate_learning(item.item_id, f"vtrace-{index}", success=True)
        assert ok is True

    promoted = guardrails.get_item(item.item_id)
    assert promoted is not None
    assert promoted.state == LearningState.ACTIVE
    assert promoted.teacher_feedback_id == "fb-trace-promote"
    assert replay.calls == ["trace-promote"]
    assert teacher.calls == ["trace-promote"]


@pytest.mark.asyncio
async def test_validate_learning_quarantines_when_replay_fails() -> None:
    teacher = _FakeTeacherAnalyzer(action=LearningAction.PROMOTE)
    replay = _FakeReplayEngine(status=ReplayStatus.ERROR)
    guardrails = LearningGuardrails(
        trust_envelope=_FakeTrustEnvelope(TrustLevel.HIGH),
        teacher_analyzer=teacher,
        failure_analyzer=_FakeFailureAnalyzer(),
        replay_engine=replay,
    )

    item = await guardrails.propose_learning(
        item_type="skill",
        name="desktop_excel_flow",
        content={"ops": ["open", "write"]},
        source_trace_id="trace-replay-fail",
        domain="desktop",
    )
    assert item is not None

    for index in range(item.required_validations):
        await guardrails.validate_learning(item.item_id, f"trace-{index}", success=True)

    current = guardrails.get_item(item.item_id)
    assert current is not None
    assert current.state == LearningState.QUARANTINED
    assert teacher.calls == []


@pytest.mark.asyncio
async def test_record_usage_failure_auto_demotes_and_records_failure() -> None:
    failures = _FakeFailureAnalyzer()
    guardrails = LearningGuardrails(
        trust_envelope=_FakeTrustEnvelope(TrustLevel.HIGH),
        teacher_analyzer=_FakeTeacherAnalyzer(action=LearningAction.PROMOTE),
        failure_analyzer=failures,
        replay_engine=_FakeReplayEngine(status=ReplayStatus.SUCCESS),
    )

    item = await guardrails.propose_learning(
        item_type="skill",
        name="job_apply_flow",
        content={"ops": ["extract", "match", "apply"]},
        source_trace_id="trace-usage",
        domain="job_apply",
    )
    assert item is not None
    for index in range(item.required_validations):
        await guardrails.validate_learning(item.item_id, f"ok-{index}", success=True)

    await guardrails.record_usage(item.item_id, success=False, trace_id="fail-1")
    await guardrails.record_usage(item.item_id, success=False, trace_id="fail-2")

    updated = guardrails.get_item(item.item_id)
    assert updated is not None
    assert updated.state == LearningState.QUARANTINED
    assert len(failures.records) >= 2


@pytest.mark.asyncio
async def test_apply_decay_retires_stale_item() -> None:
    guardrails = LearningGuardrails(
        trust_envelope=_FakeTrustEnvelope(TrustLevel.HIGH),
        teacher_analyzer=_FakeTeacherAnalyzer(),
        failure_analyzer=_FakeFailureAnalyzer(),
        replay_engine=_FakeReplayEngine(status=ReplayStatus.SUCCESS),
    )
    item = await guardrails.propose_learning(
        item_type="policy",
        name="stale_policy",
        content={"k": "v"},
        source_trace_id="trace-stale",
    )
    assert item is not None
    item.state = LearningState.ACTIVE
    item.last_used = datetime.now(UTC) - timedelta(days=90)

    await guardrails.apply_decay()

    decayed = guardrails.get_item(item.item_id)
    assert decayed is not None
    assert decayed.state == LearningState.RETIRED


@pytest.mark.asyncio
async def test_rollback_creates_negative_constraint() -> None:
    guardrails = LearningGuardrails(
        trust_envelope=_FakeTrustEnvelope(TrustLevel.HIGH),
        teacher_analyzer=_FakeTeacherAnalyzer(),
        failure_analyzer=_FakeFailureAnalyzer(),
        replay_engine=_FakeReplayEngine(status=ReplayStatus.SUCCESS),
    )
    item = await guardrails.propose_learning(
        item_type="policy",
        name="risky_behavior",
        content={"action": "submit_without_verification"},
        source_trace_id="trace-risky",
    )
    assert item is not None

    rolled_back = await guardrails.rollback_learning(item.item_id, "unsafe side-effect")
    assert rolled_back is True

    updated = guardrails.get_item(item.item_id)
    assert updated is not None
    assert updated.state == LearningState.RETIRED
    constraints = guardrails.get_constraints()
    assert len(constraints) == 1
    assert constraints[0].name.startswith("not_")


@pytest.mark.asyncio
async def test_authenticated_scope_cannot_read_or_promote_legacy_global_learning():
    from aria.core.task_scope import task_runtime_scope

    teacher = _FakeTeacherAnalyzer()
    guardrails = LearningGuardrails(
        trust_envelope=_FakeTrustEnvelope(TrustLevel.HIGH),
        teacher_analyzer=teacher,
        failure_analyzer=_FakeFailureAnalyzer(),
        replay_engine=_FakeReplayEngine(),
    )
    item = await guardrails.propose_learning(item_type="skill", name="private", content={"private": "legacy"},
                                             source_trace_id="legacy-trace")
    assert item is not None
    async with task_runtime_scope("other-session", "other-owner"):
        assert guardrails.get_item(item.item_id) is None
        assert guardrails.get_active_items() == []
        assert await guardrails.propose_learning(item_type="skill", name="new", content={}, source_trace_id="other") is None
        assert not await guardrails.validate_learning(item.item_id, "fake", success=True)
        assert not await guardrails.promote_learning(item.item_id, teacher_approved=True)
        assert not await guardrails.rollback_learning(item.item_id, "fake")
        assert teacher.calls == []
    assert guardrails.get_item(item.item_id) is item
    assert item.state != LearningState.ACTIVE and not item.validation_traces
