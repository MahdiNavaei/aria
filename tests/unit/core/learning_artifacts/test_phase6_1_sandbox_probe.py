from __future__ import annotations

from types import SimpleNamespace

import pytest

import aria.core.learning_artifacts.sandbox_probe as sandbox_probe_module


class _FakeEnforcer:
    def __init__(self, *, allowed: bool) -> None:
        self._allowed = allowed

    def evaluate(self, capability: str, parameters: dict, metadata: dict) -> SimpleNamespace:
        _ = capability, parameters, metadata
        return SimpleNamespace(
            allowed=self._allowed,
            reason_code="deny_probe",
            details={"source": "test"},
        )


def _settings(*, env: str, apparmor: str = "runtime/default", seccomp: str = "runtime/default") -> SimpleNamespace:
    return SimpleNamespace(
        env=env,
        learning_artifacts=SimpleNamespace(
            sandbox_probe=SimpleNamespace(
                enforce_in_envs=["staging", "production"],
                require_no_new_privileges=True,
                require_read_only_rootfs=True,
                require_seccomp=True,
                require_apparmor=True,
                deny_probe_url="http://169.254.169.254/latest/meta-data",
                deny_probe_capability="web.upload",
            ),
        ),
        tooling_execution=SimpleNamespace(
            sandbox=SimpleNamespace(
                enabled=True,
                mode="container",
                seccomp_profile=seccomp,
                apparmor_profile=apparmor,
                read_only_rootfs=True,
                no_new_privileges=True,
            ),
        ),
    )


def test_phase6_1_sandbox_probe_passes_with_valid_runtime(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sandbox_probe_module, "get_settings", lambda: _settings(env="production"))
    monkeypatch.setattr(sandbox_probe_module, "get_sandbox_enforcer", lambda: _FakeEnforcer(allowed=False))
    monkeypatch.setenv("ARIA_RUNTIME_ALLOW_PRIVILEGE_ESCALATION", "0")
    monkeypatch.setenv("ARIA_RUNTIME_CAP_DROP_ALL", "1")

    result = sandbox_probe_module.run_sandbox_enforcement_probe()
    assert result.passed is True
    assert result.reason_code == "sandbox_probe_passed"


def test_phase6_1_sandbox_probe_fails_closed_on_profile_misconfiguration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        sandbox_probe_module,
        "get_settings",
        lambda: _settings(env="production", apparmor="unconfined"),
    )
    monkeypatch.setattr(sandbox_probe_module, "get_sandbox_enforcer", lambda: _FakeEnforcer(allowed=False))
    monkeypatch.setenv("ARIA_RUNTIME_ALLOW_PRIVILEGE_ESCALATION", "0")
    monkeypatch.setenv("ARIA_RUNTIME_CAP_DROP_ALL", "1")

    result = sandbox_probe_module.run_sandbox_enforcement_probe()
    assert result.passed is False
    assert result.reason_code == "sandbox_probe_failed_apparmor_profile"
