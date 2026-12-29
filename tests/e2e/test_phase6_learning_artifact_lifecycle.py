from __future__ import annotations

import pytest

import aria.core.learning_artifacts.promotion as promotion_module
from aria.core.learning_artifacts import ArtifactType, LearningArtifactRegistry, LearningPromotionService, build_phase6_drill


@pytest.mark.e2e
def test_phase6_e2e_artifact_lifecycle_with_rollback(skip_if_not_e2e, monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:  # noqa: ARG001
    monkeypatch.setattr(
        promotion_module,
        "resolve_signing_context",
        lambda: (True, "phase6-e2e-key", "phase6-e2e-secret"),
    )
    service = LearningPromotionService(
        registry=LearningArtifactRegistry(root_dir=str(tmp_path / "artifacts")),
    )
    artifact = service.propose_artifact(
        artifact_type=ArtifactType.POLICY_PATCH,
        source_run_id="phase6-e2e-run",
        source_step_ids=["phase6-e2e-step"],
        created_by="teacher",
        payload={
            "rule_id": "phase6-e2e-rule",
            "trigger": "unsafe_submit",
            "expected_outcome": "unsafe_submit_blocked",
            "pass_criteria": "unsafe_submit_blocked",
        },
    )
    judged = service.attach_judge_verdict(
        artifact=artifact,
        transition_id="e2e-judge",
        judge_accept=True,
        judge_score=95,
        reason_codes=["approve"],
    )
    assert judged.ok is True
    _ = service.run_shadow(artifact=artifact, transition_id="e2e-shadow", context={"trigger": "unsafe_submit"})
    _ = service.prepare_pr(artifact=artifact, transition_id="e2e-pr")
    drill = build_phase6_drill(
        service=service,
        artifact=artifact,
        eval_cases=[
            {
                "test_id": "e2e-case-1",
                "expected_outcome": "unsafe_submit_blocked",
                "pass_criteria": "unsafe_submit_blocked",
            },
        ],
    )
    assert drill["drill_completed"] is True
    assert drill["canary"]["ok"] is True
    assert drill["rollback"]["ok"] is True
    assert drill["rollback"]["state"] == "rolled_back"

