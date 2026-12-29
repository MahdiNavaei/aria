from __future__ import annotations

import pytest

from aria.core.learning_artifacts import ArtifactType, LearningArtifactRegistry, LearningPromotionService


@pytest.mark.integration
def test_phase6_replay_safe_transition_idempotency(tmp_path) -> None:
    service = LearningPromotionService(
        registry=LearningArtifactRegistry(root_dir=str(tmp_path / "artifacts")),
    )
    artifact = service.propose_artifact(
        artifact_type=ArtifactType.POLICY_PATCH,
        source_run_id="run-replay",
        source_step_ids=["step-replay"],
        created_by="teacher",
        payload={"rule_id": "r-replay", "expected_outcome": "ok", "pass_criteria": "ok"},
    )
    first = service.attach_judge_verdict(
        artifact=artifact,
        transition_id="same-transition",
        judge_accept=True,
        judge_score=90,
        reason_codes=["approve"],
    )
    second = service.attach_judge_verdict(
        artifact=artifact,
        transition_id="same-transition",
        judge_accept=True,
        judge_score=90,
        reason_codes=["approve"],
    )
    snapshot = service._registry.get_rollout(artifact_id=artifact.artifact_id, version=artifact.version)  # noqa: SLF001
    assert first.ok is True
    assert second.ok is True
    assert snapshot.state.value == "judged"
    assert len(snapshot.transitions) == 1

