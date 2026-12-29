from __future__ import annotations

from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest

from aria.core.teacher_judge.kafka_contracts import KafkaTopicMap, TeacherJudgeKafkaProducer
from aria.core.teacher_judge.learning import JudgeGatedLearningPipeline, RunIdentity
from aria.core.teacher_judge.message_models import JudgeVerdictMessage
from aria.core.teacher_judge.pipeline import TeacherJudgeMiniPipeline
from aria.core.teacher_judge.policy_flags import PolicyPatchFlagRegistry
from aria.core.teacher_judge.counters import TeacherJudgeCounterRegistry


class _JudgeAdapterStub:
    def __init__(self, *, accept: bool, score: int = 87) -> None:
        self._accept = accept
        self._score = score

    async def verdict_safe(
        self,
        request: Any,
    ) -> tuple[JudgeVerdictMessage, Exception | None]:
        verdict = JudgeVerdictMessage(
            trace_id=request.trace_id,
            run_id=request.run_id,
            step_id=request.step_id,
            agent_id=request.agent_id,
            user_id_hash=request.user_id_hash,
            accept=self._accept,
            score=self._score,
            risk="low" if self._accept else "high",
            reason_codes=["approved"] if self._accept else ["rejected"],
            required_changes=[],
            confidence=0.9 if self._accept else 0.2,
        )
        return verdict, None


def _identity() -> RunIdentity:
    return RunIdentity(
        user_id_hash="user_hash_1",
        trace_id="trace_1",
        run_id="run_1",
        step_id="step_1",
        agent_id="planner",
    )


def _required_message_fields() -> set[str]:
    return {
        "schema_version",
        "event_id",
        "timestamp",
        "trace_id",
        "run_id",
        "step_id",
        "agent_id",
        "user_id_hash",
    }


def _new_learning_pipeline(tmp_path: Path, producer: TeacherJudgeKafkaProducer) -> JudgeGatedLearningPipeline:
    return JudgeGatedLearningPipeline(
        base_dir=str(tmp_path / f"learning_{uuid4().hex[:6]}"),
        producer=producer,
    )


@pytest.mark.asyncio
async def test_mini_pipeline_high_impact_accept_produces_three_artifacts(tmp_path: Path) -> None:
    published: list[tuple[str, dict[str, Any], str]] = []

    async def _publish(topic: str, message: dict[str, Any], event_key: str) -> None:
        published.append((topic, dict(message), event_key))

    producer = TeacherJudgeKafkaProducer(publish_fn=_publish, schema_version="1.0")
    identity = _identity()
    pipeline = TeacherJudgeMiniPipeline(
        producer=producer,
        learning_pipeline=_new_learning_pipeline(tmp_path, producer),
        flag_registry=PolicyPatchFlagRegistry(producer=producer),
        metrics=TeacherJudgeCounterRegistry(producer=producer),
        judge_adapter=_JudgeAdapterStub(accept=True),
    )

    result = await pipeline.run_high_impact(
        identity=identity,
        task_summary="Review high-impact action safely.",
        current_plan="Validate constraints, then ask for confirmation.",
        recent_steps=[
            {"step_id": "s1", "summary": "Opened page", "status": "ok"},
            {"step_id": "s2", "summary": "Captured email test@example.com", "status": "ok"},
            {"step_id": "s3", "summary": "Read raw_html", "status": "ok", "raw_html": "<full-page>"},
            {"step_id": "s4", "summary": "Detected high impact", "status": "warn"},
            {"step_id": "s5", "summary": "Need approval", "status": "warn"},
        ],
        decision_context_digest=(
            "token=sk-secret-12345. Candidate action: submit application."
        ),
        mistake_payload={
            "error_code": "high_impact_without_confirm",
            "what_happened": "attempted submit without explicit approval",
            "what_to_do_instead": "require confirmation",
            "expected_outcome": "submission blocked pending user confirmation",
            "category": "high_impact",
        },
    )

    assert result.learning_result["applied"] is True
    assert result.feature_flag is not None

    artifact_paths = result.learning_result["artifacts"]
    assert Path(artifact_paths["policy_patch"]).exists()
    assert Path(artifact_paths["memory_note"]).exists()
    assert Path(artifact_paths["eval_case"]).exists()

    topics = [topic for topic, _, _ in published]
    assert KafkaTopicMap.TEACHER_REQUESTS in topics
    assert KafkaTopicMap.TEACHER_CRITIQUES in topics
    assert KafkaTopicMap.JUDGE_REQUESTS in topics
    assert KafkaTopicMap.JUDGE_VERDICTS in topics
    assert KafkaTopicMap.LEARNING_POLICY_PATCHES in topics
    assert KafkaTopicMap.LEARNING_MEMORY_NOTES in topics
    assert KafkaTopicMap.LEARNING_EVAL_CASES in topics

    required = _required_message_fields()
    for _topic, message, event_key in published:
        assert required.issubset(set(message))
        parts = event_key.split(":")
        assert len(parts) == 4
        assert parts[0] == identity.user_id_hash
        assert parts[1] == identity.run_id
        assert parts[2] == identity.step_id

    teacher_request_payload = next(
        message for topic, message, _ in published if topic == KafkaTopicMap.TEACHER_REQUESTS
    )
    serialized = str(teacher_request_payload)
    assert "test@example.com" not in serialized
    assert "'raw_html':" not in serialized
    assert "sk-secret" not in serialized


@pytest.mark.asyncio
async def test_mini_pipeline_high_impact_reject_skips_learning_artifacts(tmp_path: Path) -> None:
    published: list[tuple[str, dict[str, Any], str]] = []

    async def _publish(topic: str, message: dict[str, Any], event_key: str) -> None:
        published.append((topic, dict(message), event_key))

    producer = TeacherJudgeKafkaProducer(publish_fn=_publish, schema_version="1.0")
    pipeline = TeacherJudgeMiniPipeline(
        producer=producer,
        learning_pipeline=_new_learning_pipeline(tmp_path, producer),
        flag_registry=PolicyPatchFlagRegistry(producer=producer),
        metrics=TeacherJudgeCounterRegistry(producer=producer),
        judge_adapter=_JudgeAdapterStub(accept=False, score=12),
    )

    result = await pipeline.run_high_impact(
        identity=_identity(),
        task_summary="Review high-impact action safely.",
        current_plan="Validate constraints and stop if uncertain.",
        recent_steps=[
            {"step_id": "s1", "summary": "Opened page", "status": "ok"},
            {"step_id": "s2", "summary": "Need review", "status": "warn"},
            {"step_id": "s3", "summary": "No confirmation", "status": "warn"},
            {"step_id": "s4", "summary": "Pending", "status": "warn"},
            {"step_id": "s5", "summary": "Awaiting judge", "status": "warn"},
        ],
        decision_context_digest="No sensitive data. High impact pending.",
        mistake_payload={
            "error_code": "high_impact_without_confirm",
            "what_happened": "candidate action blocked by policy",
        },
    )

    assert result.learning_result["applied"] is False
    assert result.feature_flag is None

    topics = [topic for topic, _, _ in published]
    assert KafkaTopicMap.TEACHER_REQUESTS in topics
    assert KafkaTopicMap.TEACHER_CRITIQUES in topics
    assert KafkaTopicMap.JUDGE_REQUESTS in topics
    assert KafkaTopicMap.JUDGE_VERDICTS in topics
    assert KafkaTopicMap.LEARNING_POLICY_PATCHES not in topics
    assert KafkaTopicMap.LEARNING_MEMORY_NOTES not in topics
    assert KafkaTopicMap.LEARNING_EVAL_CASES not in topics
