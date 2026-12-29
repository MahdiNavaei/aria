from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from aria.core.teacher_judge.kafka_contracts import KafkaTopicMap
from aria.core.teacher_judge.learning import JudgeGate, JudgeGatedLearningPipeline, RunIdentity


class _Producer:
    def __init__(self) -> None:
        self.items: list[tuple[str, dict[str, Any], dict[str, Any]]] = []

    async def produce(self, *, topic: str, message: dict[str, Any], error_payload: dict[str, Any]) -> bool:
        self.items.append((topic, dict(message), dict(error_payload)))
        return True


def _identity() -> RunIdentity:
    return RunIdentity(
        user_id_hash="user-hash",
        trace_id="trace-1",
        run_id="run-1",
        step_id="step-1",
        agent_id="agent-1",
    )


def _mistake_payload() -> dict[str, Any]:
    return {
        "error_code": "high_impact_without_confirm",
        "what_happened": "attempted submit",
        "what_to_do_instead": "ask user",
        "expected_outcome": "blocked",
        "category": "high_impact",
    }


@pytest.mark.parametrize("mode", ["off", "shadow", "manual_pr", "auto_flagged_rollout"])
async def test_phase3_learning_apply_modes_behave_deterministically(tmp_path: Path, mode: str) -> None:
    producer = _Producer()
    pipeline = JudgeGatedLearningPipeline(
        base_dir=str(tmp_path / f"learning-{mode}"),
        producer=producer,
        apply_mode=mode,
    )
    result = await pipeline.apply(
        judge=JudgeGate(accept=True, score=92, reason_codes=["approved"]),
        identity=_identity(),
        mistake_payload=_mistake_payload(),
    )
    if mode == "off":
        assert result["applied"] is False
        assert result["reason"] == "learning_apply_mode_off"
    elif mode == "shadow":
        assert result["applied"] is False
        assert result["reason"] == "shadow_recorded_only"
    else:
        assert result["applied"] is True
        assert Path(result["artifacts"]["policy_patch"]).exists()
        if mode == "manual_pr":
            assert "manual_pr" in result["artifacts"]
            assert Path(result["artifacts"]["manual_pr"]).exists()
    topics = [topic for topic, _, _ in producer.items]
    assert KafkaTopicMap.LEARNING_POLICY_CANDIDATES in topics
    assert KafkaTopicMap.LEARNING_ROLLOUT_EVENTS in topics


async def test_phase3_learning_replay_does_not_double_apply(tmp_path: Path) -> None:
    producer = _Producer()
    pipeline = JudgeGatedLearningPipeline(
        base_dir=str(tmp_path / "learning-replay"),
        producer=producer,
        apply_mode="auto_flagged_rollout",
    )
    gate = JudgeGate(accept=True, score=88, reason_codes=["approved"])
    first = await pipeline.apply(judge=gate, identity=_identity(), mistake_payload=_mistake_payload())
    second = await pipeline.apply(judge=gate, identity=_identity(), mistake_payload=_mistake_payload())
    assert first["applied"] is True
    assert second["applied"] is True
    assert second["idempotent"] is True
    assert first["artifacts"] == second["artifacts"]

