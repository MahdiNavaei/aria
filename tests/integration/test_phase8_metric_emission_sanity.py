from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from aria.core.reliability.metrics import gen_ai_client_token_usage_total, teacher_judge_calls_total
from aria.core.teacher_judge.counters import TeacherJudgeCounterRegistry
from aria.core.teacher_judge.learning import JudgeGatedLearningPipeline, RunIdentity
from aria.core.teacher_judge.pipeline import TeacherJudgeMiniPipeline
from aria.core.teacher_judge.policy_flags import PolicyPatchFlagRegistry


def _counter_value(counter, **labels: str) -> float:  # noqa: ANN001
    return float(counter.labels(**labels)._value.get())  # noqa: SLF001


@pytest.mark.integration
@pytest.mark.asyncio
async def test_phase8_teacher_judge_metrics_emitted(tmp_path: Path) -> None:
    published: list[tuple[str, dict[str, Any], str]] = []

    class _Producer:
        async def produce(self, *, topic: str, message: dict[str, Any], error_payload: dict[str, Any]) -> None:
            published.append((topic, dict(message), str(error_payload)))

    learning = JudgeGatedLearningPipeline(
        base_dir=str(tmp_path / "learning"),
        producer=_Producer(),
        apply_mode="manual_pr",
    )
    producer = _Producer()
    pipeline = TeacherJudgeMiniPipeline(
        producer=producer,
        learning_pipeline=learning,
        flag_registry=PolicyPatchFlagRegistry(producer=producer),
        metrics=TeacherJudgeCounterRegistry(producer=producer),
    )

    before_calls = _counter_value(
        teacher_judge_calls_total,
        role="judge",
        outcome="rejected",
        mode="actions_only",
    )
    before_tokens = _counter_value(
        gen_ai_client_token_usage_total,
        provider="stub",
        model="StubJudgeAdapter",
        token_type="output",
        component="teacher_judge",
    )

    await pipeline.run_high_impact(
        identity=RunIdentity(
            user_id_hash="u-phase8",
            trace_id="trace-phase8",
            run_id="run-phase8",
            step_id="step-phase8",
            agent_id="brain",
        ),
        task_summary="phase8 metrics sanity",
        current_plan="validate instrumentation",
        recent_steps=[{"step_id": "s1", "summary": "ok", "status": "ok"}],
        decision_context_digest="phase8 digest",
        mistake_payload={"error_code": "high_impact_without_confirm"},
    )

    after_calls = _counter_value(
        teacher_judge_calls_total,
        role="judge",
        outcome="rejected",
        mode="actions_only",
    )
    after_tokens = _counter_value(
        gen_ai_client_token_usage_total,
        provider="stub",
        model="StubJudgeAdapter",
        token_type="output",
        component="teacher_judge",
    )

    assert after_calls >= before_calls + 1
    assert after_tokens >= before_tokens + 1
    assert published
