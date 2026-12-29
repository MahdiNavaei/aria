from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from aria.core.teacher_judge.learning import JudgeGate, JudgeGatedLearningPipeline, RunIdentity


class _Producer:
    def __init__(self) -> None:
        self.events: list[tuple[str, dict[str, Any]]] = []

    async def produce(self, *, topic: str, message: dict[str, Any], error_payload: dict[str, Any]) -> bool:
        _ = error_payload
        self.events.append((topic, dict(message)))
        return True


@pytest.mark.integration
@pytest.mark.asyncio
async def test_phase3_replay_no_double_learning_apply(tmp_path: Path) -> None:
    producer = _Producer()
    pipeline = JudgeGatedLearningPipeline(
        base_dir=str(tmp_path / "learning"),
        producer=producer,
        apply_mode="auto_flagged_rollout",
    )
    identity = RunIdentity(
        user_id_hash="u-hash",
        trace_id="trace-1",
        run_id="run-1",
        step_id="step-1",
        agent_id="brain",
    )
    gate = JudgeGate(accept=True, score=90, reason_codes=["approved"])
    payload = {"error_code": "unsafe_submit", "what_happened": "submit without confirm"}

    first = await pipeline.apply(judge=gate, identity=identity, mistake_payload=payload)
    emitted_before = len(producer.events)
    second = await pipeline.apply(judge=gate, identity=identity, mistake_payload=payload)
    emitted_after = len(producer.events)

    assert first["applied"] is True
    assert second["idempotent"] is True
    assert first["artifacts"] == second["artifacts"]
    assert emitted_after == emitted_before

