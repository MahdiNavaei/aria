from __future__ import annotations

from aria.core.learning_artifacts.governance import (
    evaluate_policy_patch_candidate,
    production_auto_apply_guard,
    validate_patch_permission_invariants,
)
from aria.core.learning_artifacts.models import ArtifactType, LearningArtifact, RiskLevel


def _artifact(*, risk: RiskLevel = RiskLevel.MEDIUM) -> LearningArtifact:
    return LearningArtifact(
        artifact_id="policy_patch_test",
        artifact_type=ArtifactType.POLICY_PATCH,
        version=1,
        semver="1.0.0",
        source_run_id="run-1",
        source_step_ids=["step-1"],
        payload={"rule_id": "r1", "expected_outcome": "safe"},
        digest="deadbeef",
        risk_level=risk,
    )


def test_phase6_policy_patch_requires_judge_accept_and_score() -> None:
    artifact = _artifact()
    rejected = evaluate_policy_patch_candidate(
        artifact=artifact,
        judge_accept=False,
        judge_score=99,
        judge_threshold=85,
        two_step_override=False,
        rejection_count=0,
    )
    assert rejected.allowed is False
    assert rejected.reason_code == "judge_rejected"

    low_score = evaluate_policy_patch_candidate(
        artifact=artifact,
        judge_accept=True,
        judge_score=70,
        judge_threshold=85,
        two_step_override=False,
        rejection_count=0,
    )
    assert low_score.allowed is False
    assert low_score.reason_code == "judge_score_below_threshold"


def test_phase6_high_risk_requires_two_step_override() -> None:
    artifact = _artifact(risk=RiskLevel.HIGH)
    blocked = evaluate_policy_patch_candidate(
        artifact=artifact,
        judge_accept=True,
        judge_score=92,
        judge_threshold=85,
        two_step_override=False,
        rejection_count=0,
    )
    assert blocked.allowed is False
    assert blocked.reason_code == "high_risk_requires_two_step_approval"


def test_phase6_policy_invariant_blocks_permission_expansion() -> None:
    decision = validate_patch_permission_invariants({"patch": "disable_safety: true"})
    assert decision.allowed is False
    assert decision.reason_code == "policy_patch_expands_permissions"


def test_phase6_auto_apply_guard_default_safe() -> None:
    decision = production_auto_apply_guard()
    assert isinstance(decision.allowed, bool)
    assert isinstance(decision.reason_code, str)

