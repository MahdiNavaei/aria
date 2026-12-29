from __future__ import annotations

from types import SimpleNamespace

import pytest

import aria.core.learning_artifacts.sandbox_probe as sandbox_probe_module


class _ProbeEnforcer:
    def __init__(self, *, allowed: bool) -> None:
        self._allowed = allowed

    def evaluate(self, capability: str, parameters: dict, metadata: dict) -> SimpleNamespace:
        _ = capability, parameters, metadata
        return SimpleNamespace(allowed=self._allowed, reason_code="probe", details={})


def _settings(*, apparmor: str = "runtime/default") -> SimpleNamespace:
    return SimpleNamespace(
        env="production",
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
                seccomp_profile="runtime/default",
                apparmor_profile=apparmor,
                read_only_rootfs=True,
                no_new_privileges=True,
            ),
        ),
    )


@pytest.mark.integration
def test_phase6_1_sandbox_probe_pass_path(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sandbox_probe_module, "get_settings", lambda: _settings())
    monkeypatch.setattr(sandbox_probe_module, "get_sandbox_enforcer", lambda: _ProbeEnforcer(allowed=False))
    monkeypatch.setenv("ARIA_RUNTIME_ALLOW_PRIVILEGE_ESCALATION", "0")
    monkeypatch.setenv("ARIA_RUNTIME_CAP_DROP_ALL", "1")

    result = sandbox_probe_module.run_sandbox_enforcement_probe()
    assert result.passed is True


@pytest.mark.integration
def test_phase6_1_sandbox_probe_fail_closed_path(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sandbox_probe_module, "get_settings", lambda: _settings(apparmor="unconfined"))
    monkeypatch.setattr(sandbox_probe_module, "get_sandbox_enforcer", lambda: _ProbeEnforcer(allowed=False))
    monkeypatch.setenv("ARIA_RUNTIME_ALLOW_PRIVILEGE_ESCALATION", "0")
    monkeypatch.setenv("ARIA_RUNTIME_CAP_DROP_ALL", "1")

    result = sandbox_probe_module.run_sandbox_enforcement_probe()
    assert result.passed is False
    assert result.reason_code == "sandbox_probe_failed_apparmor_profile"
