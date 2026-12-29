from __future__ import annotations

from types import SimpleNamespace

import pytest

import aria.core.learning_artifacts.promotion as promotion_module
from aria.core.learning_artifacts import LearningPromotionService


@pytest.mark.integration
def test_phase6_remote_runner_unauthorized_identity_blocked(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_settings = SimpleNamespace(
        env="development",
        learning_artifacts=SimpleNamespace(
            enabled=True,
            auto_apply_in_production=False,
            default_apply_mode="manual_pr",
            judge_score_threshold=85,
            high_risk_override_requires_two_step=True,
            max_policy_patches_per_run=3,
            max_policy_patches_per_day=100,
            two_rejections_quarantine=True,
            require_eval_green_before_canary=True,
            require_canary_before_promote=True,
            require_sandbox_runtime_validation=False,
            sandbox_profiles_required=["seccomp", "apparmor"],
            artifacts_root="artifacts",
            signing=SimpleNamespace(
                enabled=False,
                required_in_production=True,
                signing_key_ref_env="ARIA_SIGNING_KEY_REF",
                signing_secret_env="ARIA_LEARNING_SIGNING_SECRET",
                algorithm="hmac-sha256",
            ),
            rollback_thresholds=SimpleNamespace(
                error_rate=0.12,
                regret_rate=0.10,
                safety_incident_rate=0.04,
                latency_increase_ratio=0.25,
                cost_increase_ratio=0.30,
                eval_regression_failures=1,
            ),
            retention=SimpleNamespace(policy_path="contracts/learning_artifacts/retention_policy.yml"),
            remote_runner_security=SimpleNamespace(
                require_mtls=True,
                require_identity_attestation=True,
                allowed_runner_identities=["runner-allowed"],
            ),
        ),
        tooling_execution=SimpleNamespace(
            sandbox=SimpleNamespace(enabled=True, seccomp_profile="default", apparmor_profile="default"),
            remote_runner=SimpleNamespace(enabled=True),
        ),
    )
    monkeypatch.setattr(promotion_module, "get_settings", lambda: fake_settings)
    monkeypatch.setenv("ARIA_REMOTE_RUNNER_CLIENT_CERT", "")
    monkeypatch.setenv("ARIA_REMOTE_RUNNER_CLIENT_KEY", "")
    monkeypatch.setenv("ARIA_REMOTE_RUNNER_CA_CERT", "")

    service = LearningPromotionService()
    mtls_fail = service.validate_remote_runner_security(
        runner_identity="runner-allowed",
        receipt_signature="signed",
    )
    assert mtls_fail.allowed is False
    assert mtls_fail.reason_code == "remote_runner_mtls_required"

    monkeypatch.setenv("ARIA_REMOTE_RUNNER_CLIENT_CERT", "cert")
    monkeypatch.setenv("ARIA_REMOTE_RUNNER_CLIENT_KEY", "key")
    monkeypatch.setenv("ARIA_REMOTE_RUNNER_CA_CERT", "ca")
    identity_fail = service.validate_remote_runner_security(
        runner_identity="runner-unknown",
        receipt_signature="signed",
    )
    assert identity_fail.allowed is False
    assert identity_fail.reason_code == "remote_runner_identity_not_allowed"

