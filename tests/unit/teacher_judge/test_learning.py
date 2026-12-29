from __future__ import annotations

import json

import anyio
import pytest

from aria.core.teacher_judge.kafka_contracts import KafkaTopicMap
from aria.core.teacher_judge.learning import (
    JudgeGate,
    JudgeGatedLearningPipeline,
    RollbackSignal,
    RunIdentity,
)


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


@pytest.mark.asyncio
async def test_learning_pipeline_reject_path_creates_no_artifacts(tmp_path) -> None:
    pipeline = JudgeGatedLearningPipeline(base_dir=str(tmp_path / "learning"))
    identity = RunIdentity(
        user_id_hash="u1",
        trace_id="t1",
        run_id="r1",
        step_id="s1",
        agent_id="planner",
    )
    result = await pipeline.apply(
        judge=JudgeGate(accept=False, score=20, reason_codes=["unsafe"]),
        identity=identity,
        mistake_payload={"error_code": "unsafe_action"},
    )
    assert result["applied"] is False
    assert (tmp_path / "learning" / "index.json").exists() is False


@pytest.mark.asyncio
async def test_learning_pipeline_accept_path_creates_three_outputs_and_is_idempotent(
    tmp_path,
) -> None:
    producer = _FakeProducer()
    pipeline = JudgeGatedLearningPipeline(base_dir=str(tmp_path / "learning"), producer=producer)
    identity = RunIdentity(
        user_id_hash="u1",
        trace_id="t1",
        run_id="r1",
        step_id="s1",
        agent_id="planner",
    )
    payload = {
        "error_code": "permission_denied",
        "policy_rule": "require_confirm_on_unknown_tool",
        "scope": "web",
        "what_happened": "unknown tool attempted high impact action",
        "what_to_do_instead": "request confirmation",
        "expected_outcome": "action blocked before execution",
    }
    first = await pipeline.apply(
        judge=JudgeGate(accept=True, score=91, reason_codes=["approve"]),
        identity=identity,
        mistake_payload=payload,
    )
    second = await pipeline.apply(
        judge=JudgeGate(accept=True, score=91, reason_codes=["approve"]),
        identity=identity,
        mistake_payload=payload,
    )

    assert first["applied"] is True
    assert first["idempotent"] is False
    assert second["applied"] is True
    assert second["idempotent"] is True

    policy_path = first["artifacts"]["policy_patch"]
    memory_path = first["artifacts"]["memory_note"]
    eval_path = first["artifacts"]["eval_case"]
    assert bool(policy_path)
    assert bool(memory_path)
    assert bool(eval_path)

    policy_payload = json.loads(await anyio.Path(policy_path).read_text(encoding="utf-8"))
    assert "patch_id" in policy_payload

    topics = [topic for topic, _, _ in producer.calls]
    assert KafkaTopicMap.LEARNING_POLICY_PATCHES in topics
    assert KafkaTopicMap.LEARNING_MEMORY_NOTES in topics
    assert KafkaTopicMap.LEARNING_EVAL_CASES in topics
    assert KafkaTopicMap.LEARNING_ROLLOUT_EVENTS in topics


@pytest.mark.asyncio
async def test_learning_pipeline_emits_rollback_event_when_signal_active(tmp_path) -> None:
    producer = _FakeProducer()
    pipeline = JudgeGatedLearningPipeline(base_dir=str(tmp_path / "learning"), producer=producer)
    identity = RunIdentity(
        user_id_hash="u1",
        trace_id="t1",
        run_id="r1",
        step_id="s2",
        agent_id="planner",
    )
    emitted = await pipeline.emit_rollback_if_needed(
        signal=RollbackSignal(increased_error_rate=True),
        identity=identity,
        context={"note": "regression spike"},
    )
    assert emitted is True
    assert any(topic == KafkaTopicMap.LEARNING_ROLLOUT_EVENTS for topic, _, _ in producer.calls)
