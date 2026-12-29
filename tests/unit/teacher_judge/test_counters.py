from __future__ import annotations

import pytest

from aria.core.teacher_judge.counters import TeacherJudgeCounterRegistry
from aria.core.teacher_judge.kafka_contracts import KafkaTopicMap
from aria.core.teacher_judge.learning import RunIdentity


class _FakeProducer:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, object], dict[str, object]]] = []

    async def produce(
        self,
        *,
        topic: str,
        message: dict[str, object],
        error_payload: dict[str, object],
    ) -> bool:
        self.calls.append((topic, message, error_payload))
        return True


def _identity(*, run_id: str = "r1", step_id: str = "s1") -> RunIdentity:
    return RunIdentity(
        user_id_hash="u_hash",
        trace_id="trace_1",
        run_id=run_id,
        step_id=step_id,
        agent_id="planner",
    )


@pytest.mark.asyncio
async def test_counters_are_idempotent_per_event_key() -> None:
    producer = _FakeProducer()
    counters = TeacherJudgeCounterRegistry(producer=producer)
    identity = _identity(step_id="s1")

    first = await counters.record_teacher_call(
        identity=identity,
        trigger_name="HIGH_IMPACT",
        tokens=100,
    )
    second = await counters.record_teacher_call(
        identity=identity,
        trigger_name="HIGH_IMPACT",
        tokens=100,
    )

    snapshot = counters.snapshot(identity.run_id)
    assert first is True
    assert second is False
    assert snapshot.teacher_calls_per_run == 1
    assert len(producer.calls) == 1
    assert producer.calls[0][0] == KafkaTopicMap.RUNS_EVENTS


@pytest.mark.asyncio
async def test_counters_compute_accept_rate_and_trends() -> None:
    producer = _FakeProducer()
    counters = TeacherJudgeCounterRegistry(producer=producer, eval_trend_window=3)
    run_id = "r2"

    await counters.record_judge_call(
        identity=_identity(run_id=run_id, step_id="s1"),
        accept=True,
        tokens=80,
    )
    await counters.record_judge_call(
        identity=_identity(run_id=run_id, step_id="s2"),
        accept=False,
        tokens=120,
    )
    await counters.record_rollback(
        identity=_identity(run_id=run_id, step_id="s3"),
        reason="error_rate_spike",
    )
    await counters.record_eval_result(
        identity=_identity(run_id=run_id, step_id="s4"),
        passed=True,
        eval_case_id="e1",
    )
    await counters.record_eval_result(
        identity=_identity(run_id=run_id, step_id="s5"),
        passed=False,
        eval_case_id="e2",
    )
    await counters.record_eval_result(
        identity=_identity(run_id=run_id, step_id="s6"),
        passed=True,
        eval_case_id="e3",
    )

    snapshot = counters.snapshot(run_id)
    assert snapshot.judge_calls_per_run == 2
    assert snapshot.judge_accept_rate == 0.5
    assert snapshot.rollback_count == 1
    assert snapshot.average_tokens_per_trigger == 100.0
    assert snapshot.eval_pass_rate_trend == (2 / 3)
