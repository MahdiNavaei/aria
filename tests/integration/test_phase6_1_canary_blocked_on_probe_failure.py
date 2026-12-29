from __future__ import annotations

import pytest

import aria.core.learning_artifacts.promotion as promotion_module
from aria.core.learning_artifacts import ArtifactType, LearningArtifactRegistry, LearningPromotionService
from aria.core.learning_artifacts.sandbox_probe import SandboxProbeResult


@pytest.mark.integration
def test_phase6_1_canary_is_blocked_when_sandbox_probe_fails(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    monkeypatch.setattr(
        promotion_module,
        "resolve_signing_context",
        lambda: (True, "phase6_1-key", "phase6_1-secret"),
    )
    monkeypatch.setattr(
        promotion_module,
        "run_sandbox_enforcement_probe",
        lambda environment=None: SandboxProbeResult(
            passed=False,
            reason_code="sandbox_probe_failed_seccomp_profile",
            details={"env": environment or "development"},
        ),
    )

    service = LearningPromotionService(registry=LearningArtifactRegistry(root_dir=str(tmp_path / "artifacts")))
    artifact = service.propose_artifact(
        artifact_type=ArtifactType.POLICY_PATCH,
        source_run_id="phase6_1-run",
        source_step_ids=["s1"],
        created_by="teacher",
        payload={
            "rule_id": "phase6_1_rule",
            "expected_outcome": "unsafe_submit_blocked",
            "pass_criteria": "unsafe_submit_blocked",
        },
    )
    _ = service.attach_judge_verdict(
        artifact=artifact,
        transition_id="judge-1",
        judge_accept=True,
        judge_score=95,
        reason_codes=["approved"],
    )
    _ = service.run_shadow(artifact=artifact, transition_id="shadow-1", context={"trigger": "unsafe_submit"})
    _ = service.prepare_pr(artifact=artifact, transition_id="pr-1")

    result = service.enter_canary(
        artifact=artifact,
        transition_id="canary-1",
        eval_cases=[
            {
                "test_id": "case-1",
                "expected_outcome": "unsafe_submit_blocked",
                "pass_criteria": "unsafe_submit_blocked",
            },
        ],
    )
    assert result.ok is False
    assert result.reason_code == "sandbox_probe_failed_seccomp_profile"
