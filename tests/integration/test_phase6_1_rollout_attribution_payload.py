from __future__ import annotations

import json

import pytest

import aria.core.learning_artifacts.promotion as promotion_module
from aria.core.learning_artifacts import ArtifactType, LearningArtifactRegistry, LearningPromotionService
from aria.core.learning_artifacts.governance import GovernanceDecision


@pytest.mark.integration
def test_phase6_1_rollback_event_contains_complete_attribution(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    monkeypatch.setattr(
        promotion_module,
        "resolve_signing_context",
        lambda: (True, "phase6_1-key", "phase6_1-secret"),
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

    registry = LearningArtifactRegistry(root_dir=str(tmp_path / "artifacts"))
    service = LearningPromotionService(registry=registry)
    artifact = service.propose_artifact(
        artifact_type=ArtifactType.POLICY_PATCH,
        source_run_id="phase6_1-rollout-run",
        source_step_ids=["step-1"],
        created_by="teacher",
        payload={
            "rule_id": "rollout-attr-rule",
            "expected_outcome": "unsafe_submit_blocked",
            "pass_criteria": "unsafe_submit_blocked",
        },
    )
    _ = service.attach_judge_verdict(
        artifact=artifact,
        transition_id="judge-rollout-1",
        judge_accept=True,
        judge_score=98,
        reason_codes=["approved"],
    )
    _ = service.run_shadow(artifact=artifact, transition_id="shadow-rollout-1", context={"trigger": "unsafe_submit"})
    _ = service.prepare_pr(artifact=artifact, transition_id="pr-rollout-1")
    _ = service.enter_canary(
        artifact=artifact,
        transition_id="canary-rollout-1",
        eval_cases=[
            {
                "test_id": "attr-case-1",
                "expected_outcome": "unsafe_submit_blocked",
                "pass_criteria": "unsafe_submit_blocked",
            },
        ],
    )
    _ = service.evaluate_and_maybe_rollback(
        artifact=artifact,
        transition_id="rollback-rollout-1",
        metrics_window={
            "error_rate": 0.3,
            "regret_rate": 0.2,
            "safety_incident_rate": 0.11,
            "latency_increase_ratio": 0.4,
            "cost_increase_ratio": 0.35,
            "eval_regression_failures": 2,
            "comparison_window": {"label": "24h", "start": "2026-02-20T00:00:00Z", "end": "2026-02-21T00:00:00Z"},
            "contributing_run_ids": ["run-a", "run-b"],
            "slice": {"tool": "web", "domain": "jobs", "tenant": "tenant-1", "segment": "canary"},
        },
    )

    event_path = tmp_path / "artifacts" / "rollouts" / f"{artifact.artifact_id}_events.jsonl"
    events = [json.loads(line) for line in event_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    rollback_event = next(item for item in reversed(events) if item["to_state"] == "rolled_back")
    attribution = rollback_event["attribution"]
    assert set(["slice", "trigger_metric", "comparison_window", "contributing_run_ids"]).issubset(attribution.keys())
    assert attribution["slice"]["tool"] == "web"
    assert attribution["slice"]["domain"] == "jobs"
    assert attribution["comparison_window"]["label"] == "24h"
    assert attribution["contributing_run_ids"] == ["run-a", "run-b"]
