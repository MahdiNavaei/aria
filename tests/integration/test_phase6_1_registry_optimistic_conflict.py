from __future__ import annotations

import pytest

from aria.core.learning_artifacts import ArtifactType
from aria.core.learning_artifacts.backend import build_registry_backend
from aria.core.learning_artifacts.models import PromotionState
from aria.core.learning_artifacts.registry import OptimisticTransitionConflict


@pytest.mark.integration
def test_phase6_1_registry_optimistic_conflict_is_handled_deterministically(tmp_path) -> None:
    backend = build_registry_backend(mode="memory_optimistic", root_dir=str(tmp_path / "artifacts"))
    artifact = backend.create_artifact(
        artifact_type=ArtifactType.POLICY_PATCH,
        source_run_id="phase6_1-registry-run",
        source_step_ids=["s1"],
        created_by="teacher",
        payload={
            "rule_id": "registry-optimistic",
            "expected_outcome": "unsafe_submit_blocked",
            "pass_criteria": "unsafe_submit_blocked",
        },
    )
    _ = backend.transition(
        artifact_id=artifact.artifact_id,
        version=artifact.version,
        to_state=PromotionState.JUDGED,
        transition_id="reg-1",
        actor="judge",
        reason_code="judge_accepted",
        expected_sequence=0,
    )
    with pytest.raises(OptimisticTransitionConflict):
        _ = backend.transition(
            artifact_id=artifact.artifact_id,
            version=artifact.version,
            to_state=PromotionState.SHADOW,
            transition_id="reg-2",
            actor="learning-shadow",
            reason_code="shadow_evaluation_completed",
            expected_sequence=0,
        )
