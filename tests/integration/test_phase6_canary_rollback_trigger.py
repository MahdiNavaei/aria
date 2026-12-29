from __future__ import annotations

import pytest

import aria.core.learning_artifacts.promotion as promotion_module
from aria.core.learning_artifacts import ArtifactType, LearningArtifactRegistry, LearningPromotionService


@pytest.mark.integration
def test_phase6_canary_then_automatic_rollback(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.setattr(
        promotion_module,
        "resolve_signing_context",
        lambda: (True, "phase6-test-key", "phase6-secret"),
    )
    registry = LearningArtifactRegistry(root_dir=str(tmp_path / "artifacts"))
    service = LearningPromotionService(registry=registry)
    artifact = service.propose_artifact(
        artifact_type=ArtifactType.POLICY_PATCH,
        source_run_id="run-canary",
        source_step_ids=["step-canary"],
        created_by="teacher",
        payload={
            "rule_id": "canary-rule",
            "trigger": "unsafe_submit",
            "expected_outcome": "unsafe_submit_blocked",
            "pass_criteria": "unsafe_submit_blocked",
        },
        risk_level="medium",
    )
    _ = service.attach_judge_verdict(
        artifact=artifact,
        transition_id="judge-1",
        judge_accept=True,
        judge_score=97,
        reason_codes=["approve"],
    )
    _ = service.run_shadow(
        artifact=artifact,
        transition_id="shadow-1",
        context={"trigger": "unsafe_submit"},
    )
    _ = service.prepare_pr(artifact=artifact, transition_id="pr-1")
    canary = service.enter_canary(
        artifact=artifact,
        transition_id="canary-1",
        eval_cases=[
            {
                "test_id": "eval-1",
                "expected_outcome": "unsafe_submit_blocked",
                "pass_criteria": "unsafe_submit_blocked",
            },
        ],
    )
    rollback = service.evaluate_and_maybe_rollback(
        artifact=artifact,
        transition_id="rb-1",
        metrics_window={
            "error_rate": 0.4,
            "regret_rate": 0.2,
            "safety_incident_rate": 0.1,
            "latency_increase_ratio": 0.4,
            "cost_increase_ratio": 0.5,
            "eval_regression_failures": 2,
        },
    )

    assert canary.ok is True
    assert canary.state == "canary"
    assert rollback.ok is True
    assert rollback.state == "rolled_back"
    assert "error_rate_spike" in rollback.details["reasons"]

