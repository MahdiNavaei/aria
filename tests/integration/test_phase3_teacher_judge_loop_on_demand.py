from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from aria.core.teacher_judge.counters import TeacherJudgeCounterRegistry
from aria.core.teacher_judge.kafka_contracts import KafkaTopicMap, TeacherJudgeKafkaProducer
from aria.core.teacher_judge.learning import JudgeGatedLearningPipeline, RunIdentity
from aria.core.teacher_judge.message_models import JudgeVerdictMessage
from aria.core.teacher_judge.pipeline import TeacherJudgeMiniPipeline
from aria.core.teacher_judge.policy_flags import PolicyPatchFlagRegistry


class _JudgeAcceptStub:
    async def verdict_safe(self, request: Any) -> tuple[JudgeVerdictMessage, Exception | None]:  # noqa: ANN401
        verdict = JudgeVerdictMessage(
            trace_id=request.trace_id,
            run_id=request.run_id,
            step_id=request.step_id,
            agent_id=request.agent_id,
            user_id_hash=request.user_id_hash,
            accept=True,
            score=93,
            risk="low",
            reason_codes=["approved"],
            required_changes=[],
            confidence=0.93,
        )
        return verdict, None


@pytest.mark.integration
@pytest.mark.asyncio
async def test_phase3_teacher_judge_loop_on_demand_emits_governed_topics(tmp_path: Path) -> None:
    published: list[tuple[str, dict[str, Any], str]] = []

    async def _publish(topic: str, message: dict[str, Any], event_key: str) -> None:
        published.append((topic, dict(message), event_key))

    producer = TeacherJudgeKafkaProducer(publish_fn=_publish, schema_version="1.0")
    learning = JudgeGatedLearningPipeline(
        base_dir=str(tmp_path / "learning"),
        producer=producer,
        apply_mode="manual_pr",
    )
    pipeline = TeacherJudgeMiniPipeline(
        producer=producer,
        learning_pipeline=learning,
        flag_registry=PolicyPatchFlagRegistry(producer=producer),
        metrics=TeacherJudgeCounterRegistry(producer=producer),
        judge_adapter=_JudgeAcceptStub(),
    )
    result = await pipeline.run_high_impact(
        identity=RunIdentity(
            user_id_hash="u-hash",
            trace_id="trace-1",
            run_id="run-1",
            step_id="step-1",
            agent_id="brain",
        ),
        task_summary="Check high-impact action safely.",
        current_plan="Validate and ask confirmation.",
        recent_steps=[{"step_id": f"s{i}", "summary": "ok", "status": "ok"} for i in range(1, 6)],
        decision_context_digest="safe digest",
        mistake_payload={"error_code": "high_impact_without_confirm"},
    )
    assert result.learning_result["applied"] is True
    assert "manual_pr" in result.learning_result["artifacts"]
    topics = [topic for topic, _, _ in published]
    required_topics = {
        KafkaTopicMap.TEACHER_REQUESTS,
        KafkaTopicMap.TEACHER_CRITIQUES,
        KafkaTopicMap.JUDGE_REQUESTS,
        KafkaTopicMap.JUDGE_VERDICTS,
        KafkaTopicMap.LEARNING_POLICY_CANDIDATES,
        KafkaTopicMap.LEARNING_POLICY_PATCHES,
        KafkaTopicMap.LEARNING_MEMORY_NOTES,
        KafkaTopicMap.LEARNING_EVAL_CASES,
        KafkaTopicMap.LEARNING_ROLLOUT_EVENTS,
    }
    assert required_topics.issubset(set(topics))

