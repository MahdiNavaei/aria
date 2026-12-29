from __future__ import annotations

from pathlib import Path

import pytest

from aria.core.teacher_judge.adapters import StubJudgeAdapter, TogetherJudgeAdapter
from aria.core.teacher_judge.counters import TeacherJudgeCounterRegistry
from aria.core.teacher_judge.kafka_contracts import TeacherJudgeKafkaProducer
from aria.core.teacher_judge.learning import JudgeGatedLearningPipeline
from aria.core.teacher_judge.pipeline import TeacherJudgeMiniPipeline
from aria.core.teacher_judge.policy_flags import PolicyPatchFlagRegistry


def _pipeline(tmp_path: Path) -> TeacherJudgeMiniPipeline:
    producer = TeacherJudgeKafkaProducer()
    learning = JudgeGatedLearningPipeline(base_dir=str(tmp_path / "learning"), producer=producer)
    return TeacherJudgeMiniPipeline(
        producer=producer,
        learning_pipeline=learning,
        flag_registry=PolicyPatchFlagRegistry(producer=producer),
        metrics=TeacherJudgeCounterRegistry(producer=producer),
    )


@pytest.mark.e2e
def test_phase3_teacher_judge_stub_default(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("ARIA_TJ_REAL_CONNECTOR", raising=False)
    pipeline = _pipeline(tmp_path)
    assert isinstance(pipeline._judge_adapter, StubJudgeAdapter)  # noqa: SLF001


@pytest.mark.e2e
def test_phase3_teacher_judge_real_connector_optin(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("ARIA_TJ_REAL_CONNECTOR", "1")
    pipeline = _pipeline(tmp_path)
    assert isinstance(pipeline._judge_adapter, TogetherJudgeAdapter)  # noqa: SLF001

