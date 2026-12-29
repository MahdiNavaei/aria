from __future__ import annotations

from aria.core.learning_artifacts.models import ArtifactType, PromotionState
from aria.core.learning_artifacts.registry import LearningArtifactRegistry


def test_phase6_state_machine_idempotent_transition_id(tmp_path) -> None:
    registry = LearningArtifactRegistry(root_dir=str(tmp_path / "artifacts"))
    artifact = registry.create_artifact(
        artifact_type=ArtifactType.POLICY_PATCH,
        source_run_id="run-x",
        source_step_ids=["step-x"],
        created_by="tester",
        payload={"rule_id": "r1", "expected_outcome": "safe", "pass_criteria": "safe"},
    )
    first = registry.transition(
        artifact_id=artifact.artifact_id,
        version=artifact.version,
        to_state=PromotionState.JUDGED,
        transition_id="t-1",
        actor="judge",
        reason_code="accepted",
    )
    second = registry.transition(
        artifact_id=artifact.artifact_id,
        version=artifact.version,
        to_state=PromotionState.JUDGED,
        transition_id="t-1",
        actor="judge",
        reason_code="accepted",
    )
    assert first.state == PromotionState.JUDGED
    assert second.state == PromotionState.JUDGED
    assert len(second.transitions) == 1

