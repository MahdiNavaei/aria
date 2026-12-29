from __future__ import annotations

import copy

from aria.core.learning_artifacts.models import ArtifactType, LearningArtifact
from aria.core.learning_artifacts.shadow import evaluate_shadow


def test_phase6_shadow_mode_does_not_mutate_context() -> None:
    context = {"error_code": "unsafe_submit", "risk": "high", "nested": {"k": "v"}}
    baseline = copy.deepcopy(context)
    artifact = LearningArtifact(
        artifact_id="policy_patch_a1",
        artifact_type=ArtifactType.POLICY_PATCH,
        version=1,
        semver="1.0.0",
        source_run_id="run-1",
        source_step_ids=["step-1"],
        payload={"trigger": "unsafe_submit", "policy": "require_confirm"},
        digest="abcd",
    )
    result = evaluate_shadow(artifact=artifact, context=context)
    assert context == baseline
    assert isinstance(result.would_have_fired, bool)
    assert result.context_digest.startswith("sha256:")

