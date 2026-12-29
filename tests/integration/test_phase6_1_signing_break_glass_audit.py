from __future__ import annotations

from datetime import UTC, datetime, timedelta
import json
from types import SimpleNamespace

import pytest

import aria.core.learning_artifacts.break_glass as break_glass_module
import aria.core.learning_artifacts.promotion as promotion_module
from aria.core.learning_artifacts import ArtifactType, LearningArtifactRegistry, LearningPromotionService
from aria.core.learning_artifacts.governance import GovernanceDecision


def _make_artifact(service: LearningPromotionService):
    artifact = service.propose_artifact(
        artifact_type=ArtifactType.POLICY_PATCH,
        source_run_id="phase6_1-sign-run",
        source_step_ids=["step-sign"],
        created_by="teacher",
        payload={
            "rule_id": "phase6_1_sign_rule",
            "expected_outcome": "unsafe_submit_blocked",
            "pass_criteria": "unsafe_submit_blocked",
        },
    )
    _ = service.attach_judge_verdict(
        artifact=artifact,
        transition_id="judge-sign-1",
        judge_accept=True,
        judge_score=95,
        reason_codes=["approved"],
    )
    _ = service.run_shadow(artifact=artifact, transition_id="shadow-sign-1", context={"trigger": "unsafe_submit"})
    _ = service.prepare_pr(artifact=artifact, transition_id="pr-sign-1")
    return artifact


@pytest.mark.integration
def test_phase6_1_signing_verification_passes_with_key_ref(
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

    service = LearningPromotionService(registry=LearningArtifactRegistry(root_dir=str(tmp_path / "artifacts")))
    artifact = _make_artifact(service)
    result = service.enter_canary(
        artifact=artifact,
        transition_id="canary-sign-1",
        eval_cases=[
            {
                "test_id": "sign-case-1",
                "expected_outcome": "unsafe_submit_blocked",
                "pass_criteria": "unsafe_submit_blocked",
            },
        ],
    )
    assert result.ok is True
    sig_path = tmp_path / "artifacts" / "policy_patches" / artifact.artifact_id / f"v{artifact.version}.sig.json"
    assert sig_path.exists()
    payload = json.loads(sig_path.read_text(encoding="utf-8"))
    assert payload["key_ref"] == "phase6_1-key"


@pytest.mark.integration
def test_phase6_1_break_glass_leaves_verifiable_audit_trail(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    monkeypatch.setattr(
        promotion_module,
        "resolve_signing_context",
        lambda: (True, "", ""),
    )
    monkeypatch.setattr(
        promotion_module,
        "evaluate_break_glass",
        break_glass_module.evaluate_break_glass,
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

    cfg = SimpleNamespace(
        enabled_flag_env="ARIA_LEARNING_BREAK_GLASS",
        expires_at_env="ARIA_LEARNING_BREAK_GLASS_EXPIRES_AT",
        reason_env="ARIA_LEARNING_BREAK_GLASS_REASON",
        operator_env="ARIA_LEARNING_BREAK_GLASS_OPERATOR",
        ci_drill_flag_env="ARIA_LEARNING_BREAK_GLASS_DRILL",
        max_ttl_minutes=60,
        audit_log_path=str(tmp_path / "phase6_1_break_glass_audit.jsonl"),
        evidence_manifest_path=str(tmp_path / "phase6_1_break_glass_manifest.json"),
    )
    monkeypatch.setattr(
        break_glass_module,
        "get_settings",
        lambda: SimpleNamespace(learning_artifacts=SimpleNamespace(break_glass=cfg)),
    )
    monkeypatch.setenv("ARIA_LEARNING_BREAK_GLASS", "1")
    monkeypatch.setenv(
        "ARIA_LEARNING_BREAK_GLASS_EXPIRES_AT",
        (datetime.now(UTC) + timedelta(minutes=10)).isoformat(),
    )
    monkeypatch.setenv("ARIA_LEARNING_BREAK_GLASS_REASON", "incident-phase6.1")
    monkeypatch.setenv("ARIA_LEARNING_BREAK_GLASS_OPERATOR", "oncall")
    monkeypatch.setenv("CI", "0")

    service = LearningPromotionService(registry=LearningArtifactRegistry(root_dir=str(tmp_path / "artifacts")))
    artifact = _make_artifact(service)
    decision = service._verify_or_sign_artifact(artifact=artifact)  # noqa: SLF001
    assert decision.allowed is True
    assert decision.reason_code == "learning_signing_break_glass_active"
    assert (tmp_path / "phase6_1_break_glass_audit.jsonl").exists()
    assert (tmp_path / "phase6_1_break_glass_manifest.json").exists()
