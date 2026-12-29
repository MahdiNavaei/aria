from __future__ import annotations

import json

import pytest

import aria.core.learning_artifacts.promotion as promotion_module
from aria.core.learning_artifacts import ArtifactType, LearningArtifactRegistry, LearningPromotionService
from aria.core.learning_artifacts.governance import GovernanceDecision


@pytest.mark.e2e
def test_phase6_1_e2e_canary_forced_rollback_contains_attribution(
    skip_if_not_e2e,  # noqa: ARG001
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    monkeypatch.setattr(
        promotion_module,
        "resolve_signing_context",
        lambda: (True, "phase6_1-e2e-key", "phase6_1-e2e-secret"),
    )
    monkeypatch.setattr(
        LearningPromotionService,
        "validate_sandbox_runtime",
        lambda self: GovernanceDecision(
            allowed=True,
            reason_code="sandbox_runtime_validated",
            message="ok",
            details={},
        ),
    )

    service = LearningPromotionService(registry=LearningArtifactRegistry(root_dir=str(tmp_path / "artifacts")))
    artifact = service.propose_artifact(
        artifact_type=ArtifactType.POLICY_PATCH,
        source_run_id="phase6_1_e2e_run",
        source_step_ids=["phase6_1_e2e_step"],
        created_by="teacher",
        payload={
            "rule_id": "phase6_1_e2e_rule",
            "expected_outcome": "unsafe_submit_blocked",
            "pass_criteria": "unsafe_submit_blocked",
        },
    )
    _ = service.attach_judge_verdict(
        artifact=artifact,
        transition_id="e2e-judge-1",
        judge_accept=True,
        judge_score=96,
        reason_codes=["approved"],
    )
    _ = service.run_shadow(artifact=artifact, transition_id="e2e-shadow-1", context={"trigger": "unsafe_submit"})
    _ = service.prepare_pr(artifact=artifact, transition_id="e2e-pr-1")
    canary = service.enter_canary(
        artifact=artifact,
        transition_id="e2e-canary-1",
        eval_cases=[
            {
                "test_id": "e2e-case-1",
                "expected_outcome": "unsafe_submit_blocked",
                "pass_criteria": "unsafe_submit_blocked",
            },
        ],
    )
    rollback = service.evaluate_and_maybe_rollback(
        artifact=artifact,
        transition_id="e2e-rollback-1",
        metrics_window={
            "error_rate": 0.32,
            "regret_rate": 0.21,
            "safety_incident_rate": 0.09,
            "latency_increase_ratio": 0.37,
            "cost_increase_ratio": 0.36,
            "eval_regression_failures": 2,
            "comparison_window": {
                "label": "canary-1h",
                "start": "2026-02-21T10:00:00Z",
                "end": "2026-02-21T11:00:00Z",
            },
            "contributing_run_ids": ["run-1", "run-2"],
            "slice": {"tool": "web", "domain": "jobs", "tenant": "tenant-a", "segment": "canary"},
        },
    )
    assert canary.ok is True
    assert rollback.ok is True
    assert rollback.state == "rolled_back"

    events_path = tmp_path / "artifacts" / "rollouts" / f"{artifact.artifact_id}_events.jsonl"
    events = [json.loads(line) for line in events_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    rolled = next(item for item in reversed(events) if item["to_state"] == "rolled_back")
    attribution = rolled["attribution"]
    assert attribution["slice"]["domain"] == "jobs"
    assert attribution["trigger_metric"] != ""
    assert attribution["comparison_window"]["label"] == "canary-1h"
    assert attribution["contributing_run_ids"] == ["run-1", "run-2"]
