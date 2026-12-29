from __future__ import annotations

from types import SimpleNamespace

from aria.core.hand.remote_runner import validate_remote_runner_policy


def _settings(
    *,
    env: str,
    enabled: bool,
    allowlist: list[str],
    disable_when_missing: bool = False,
) -> SimpleNamespace:
    return SimpleNamespace(
        env=env,
        tooling_execution=SimpleNamespace(
            remote_runner=SimpleNamespace(
                enabled=enabled,
                enforce_allowlist_in_production=True,
                disable_when_allowlist_missing=disable_when_missing,
                allowed_runner_identities=list(allowlist),
            ),
        ),
    )


def test_phase6_1_prod_allowlist_missing_fails_closed() -> None:
    decision = validate_remote_runner_policy(
        settings_obj=_settings(
            env="production",
            enabled=True,
            allowlist=[],
        ),
    )
    assert decision.allowed is False
    assert decision.reason_code == "remote_runner_allowlist_required_in_production"


def test_phase6_1_prod_allowlist_missing_can_disable_runner_explicitly() -> None:
    settings_obj = _settings(
        env="production",
        enabled=True,
        allowlist=[],
        disable_when_missing=True,
    )
    decision = validate_remote_runner_policy(settings_obj=settings_obj)
    assert decision.allowed is True
    assert decision.reason_code == "remote_runner_disabled_missing_allowlist"
    assert settings_obj.tooling_execution.remote_runner.enabled is False


def test_phase6_1_non_prod_does_not_require_allowlist() -> None:
    decision = validate_remote_runner_policy(
        settings_obj=_settings(
            env="development",
            enabled=True,
            allowlist=[],
        ),
    )
    assert decision.allowed is True
    assert decision.reason_code == "remote_runner_policy_valid"
