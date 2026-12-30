# Copyright (c) 2026 ARIA
"""Protected environment signing and state-transition regression tests."""

from __future__ import annotations

import pytest

from aria.config import ARIASettings
from aria.core.learning_artifacts import (
    ArtifactType,
    LearningArtifactRegistry,
    LearningPromotionService,
    governance,
    promotion,
    signing,
)
from aria.core.learning_artifacts.governance import GovernanceDecision


@pytest.fixture
def candidate(tmp_path, monkeypatch):
    settings = ARIASettings(env="development")
    for module in (governance, promotion, signing):
        monkeypatch.setattr(module, "get_settings", lambda: settings)
    monkeypatch.setenv("ARIA_SIGNING_KEY_REF", "fixture-reference")
    monkeypatch.setenv("ARIA_LEARNING_SIGNING_SECRET", "synthetic-fixture-only-not-production")
    monkeypatch.delenv("ARIA_LEARNING_SIGNING_KEY_URI", raising=False)
    monkeypatch.delenv("ARIA_LEARNING_BREAK_GLASS", raising=False)
    registry = LearningArtifactRegistry(root_dir=str(tmp_path / "artifacts"))
    service = LearningPromotionService(registry=registry)
    artifact = registry.create_artifact(
        artifact_type=ArtifactType.POLICY_PATCH,
        source_run_id="fixture-run",
        source_step_ids=["fixture-step"],
        created_by="fixture",
        payload={"rule_id": "safe", "expected_outcome": "safe", "pass_criteria": "safe"},
    )
    path = registry.artifact_path(
        artifact_type=artifact.artifact_type,
        artifact_id=artifact.artifact_id,
        version=artifact.version,
    )
    return settings, service, registry, artifact, path


@pytest.mark.parametrize("env", ["prod", "production", " PROD ", "staging", "unexpected", ""])
@pytest.mark.parametrize("flag", ["enabled", "required_in_production"])
def test_protected_environment_cannot_disable_signing(candidate, env, flag):
    settings, service, _, artifact, path = candidate
    settings.env = env
    setattr(settings.learning_artifacts.signing, flag, False)
    before = path.read_bytes()
    result = service._verify_or_sign_artifact(artifact=artifact)
    assert result.allowed is False
    assert result.reason_code == "learning_signing_disabled_in_production"
    assert path.read_bytes() == before
    assert not path.with_suffix(".sig.json").exists()


@pytest.mark.parametrize("missing", ["ARIA_SIGNING_KEY_REF", "ARIA_LEARNING_SIGNING_SECRET"])
def test_protected_missing_signer_never_consults_break_glass(candidate, monkeypatch, missing):
    settings, service, _, artifact, path = candidate
    settings.env = "prod"
    monkeypatch.delenv(missing)
    monkeypatch.setenv("ARIA_LEARNING_BREAK_GLASS", "1")

    def forbidden():
        msg = "protected promotion must not use break-glass authorization"
        raise AssertionError(msg)

    monkeypatch.setattr(promotion, "evaluate_break_glass", forbidden)
    result = service._verify_or_sign_artifact(artifact=artifact)
    assert not result.allowed
    assert result.reason_code in (
        "learning_signing_key_ref_missing",
        "learning_signing_secret_missing",
    )
    assert not path.with_suffix(".sig.json").exists()


@pytest.mark.parametrize(
    "uri", ["awskms://fixture/opaque", "file://fixture", "env://WRONG", "https://fixture"]
)
def test_unsupported_uri_cannot_masquerade_as_environment_signature(candidate, monkeypatch, uri):
    settings, service, _, artifact, path = candidate
    settings.learning_artifacts.signing.accepted_key_uri_prefixes = [
        "env://",
        "awskms://",
        "file://",
    ]
    monkeypatch.setenv("ARIA_LEARNING_SIGNING_KEY_URI", uri)
    result = service._verify_or_sign_artifact(artifact=artifact)
    assert not result.allowed
    assert uri not in repr(result)
    assert not path.with_suffix(".sig.json").exists()


def test_exact_environment_source_can_sign_protected(candidate, monkeypatch):
    settings, service, _, artifact, path = candidate
    settings.env = "production"
    monkeypatch.setenv("ARIA_LEARNING_SIGNING_KEY_URI", "env://ARIA_LEARNING_SIGNING_SECRET")
    assert service._verify_or_sign_artifact(artifact=artifact).allowed
    assert path.with_suffix(".sig.json").exists()
    assert service._verify_or_sign_artifact(artifact=artifact, allow_new=False).allowed


def test_explicit_local_unsigned_mode_still_available(candidate):
    settings, service, _, artifact, path = candidate
    settings.env = "local"
    settings.learning_artifacts.signing.enabled = False
    result = service._verify_or_sign_artifact(artifact=artifact)
    assert result.allowed
    assert result.reason_code == "learning_signing_disabled_non_production"
    assert not path.with_suffix(".sig.json").exists()


def enter_canary(service, artifact, monkeypatch):
    monkeypatch.setattr(
        LearningPromotionService,
        "validate_sandbox_runtime",
        lambda self: GovernanceDecision(
            allowed=True, reason_code="fixture_sandbox", message="fixture", details={}
        ),
    )
    assert service.attach_judge_verdict(
        artifact=artifact,
        transition_id="judge-1",
        judge_accept=True,
        judge_score=98,
        reason_codes=["fixture"],
    ).ok
    assert service.run_shadow(
        artifact=artifact, transition_id="shadow-1", context={"trigger": "fixture"}
    ).ok
    assert service.prepare_pr(artifact=artifact, transition_id="pr-1").ok
    assert service.enter_canary(
        artifact=artifact,
        transition_id="canary-1",
        eval_cases=[{"test_id": "fixture", "expected_outcome": "safe", "pass_criteria": "safe"}],
    ).ok


@pytest.mark.parametrize("boundary", ["staged", "final"])
@pytest.mark.parametrize("flag", ["auto_apply", "signing_required"])
def test_rechecks_protected_policy_at_later_transitions(candidate, monkeypatch, boundary, flag):
    settings, service, registry, artifact, path = candidate
    enter_canary(service, artifact, monkeypatch)
    if boundary == "final":
        assert service.promote_staged(
            artifact=artifact, transition_id="stage-1", rollout_percent=30
        ).ok
    before = path.read_bytes(), path.with_suffix(".sig.json").read_bytes()
    settings.env = "prod"
    if flag == "auto_apply":
        settings.learning_artifacts.auto_apply_in_production = True
    else:
        settings.learning_artifacts.signing.required_in_production = False
    if boundary == "staged":
        result = service.promote_staged(
            artifact=artifact, transition_id="stage-attempt", rollout_percent=30
        )
        expected = "canary"
    else:
        result = service.promote_final(artifact=artifact, transition_id="final-attempt")
        expected = "staged"
    assert not result.ok
    assert result.state == expected
    assert (
        registry.get_rollout(artifact_id=artifact.artifact_id, version=artifact.version).state.value
        == expected
    )
    assert (path.read_bytes(), path.with_suffix(".sig.json").read_bytes()) == before


def test_protected_rollback_can_retire_existing_rollout_when_signer_unavailable(
    candidate, monkeypatch
):
    settings, service, registry, artifact, _ = candidate
    enter_canary(service, artifact, monkeypatch)
    settings.env = "production"
    monkeypatch.delenv("ARIA_SIGNING_KEY_REF")
    monkeypatch.delenv("ARIA_LEARNING_SIGNING_SECRET")
    result = service.evaluate_and_maybe_rollback(
        artifact=artifact,
        transition_id="rollback-1",
        metrics_window={"error_rate": 1.0},
    )
    assert result.ok
    assert result.state == "rolled_back"
    assert (
        registry.get_rollout(
            artifact_id=artifact.artifact_id, version=artifact.version
        ).rollout_percent
        == 0
    )
