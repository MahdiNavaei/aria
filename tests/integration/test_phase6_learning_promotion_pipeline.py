from __future__ import annotations

import pytest

from aria.core.learning_artifacts import ArtifactType, LearningArtifactRegistry, LearningPromotionService


@pytest.mark.integration
def test_phase6_promotion_pipeline_proposed_to_pr_ready(tmp_path) -> None:
    registry = LearningArtifactRegistry(root_dir=str(tmp_path / "artifacts"))
    service = LearningPromotionService(registry=registry)
    artifact = service.propose_artifact(
        artifact_type=ArtifactType.POLICY_PATCH,
        source_run_id="run-6",
        source_step_ids=["s-1"],
        created_by="teacher",
        payload={
            "rule_id": "phase6-rule",
            "trigger": "unsafe_submit",
            "expected_outcome": "unsafe_submit_blocked",
            "pass_criteria": "unsafe_submit_blocked",
        },
        risk_level="medium",
        teacher_critique_ref="teacher_evt_1",
        judge_verdict_ref="judge_evt_1",
    )
    judged = service.attach_judge_verdict(
        artifact=artifact,
        transition_id="t-judged",
        judge_accept=True,
        judge_score=95,
        reason_codes=["approve"],
    )
    shadow = service.run_shadow(
        artifact=artifact,
        transition_id="t-shadow",
        context={"trigger": "unsafe_submit", "risk": "high"},
    )
    pr_ready = service.prepare_pr(artifact=artifact, transition_id="t-pr")

    assert judged.ok is True
    assert judged.state == "judged"
    assert shadow.ok is True
    assert shadow.state == "shadow"
    assert pr_ready.ok is True
    assert pr_ready.state == "pr_ready"

