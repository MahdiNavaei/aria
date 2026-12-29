"""Runtime sandbox enforcement probe for learning rollout hardening."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
import os
from pathlib import Path
from typing import Any

from aria.config import get_settings
from aria.core.hand.sandbox import get_sandbox_enforcer


@dataclass(slots=True)
class SandboxProbeResult:
    """Structured probe result payload."""

    passed: bool
    reason_code: str
    details: dict[str, Any]


def _parse_bool(value: str, *, default: bool) -> bool:
    raw = str(value or "").strip()
    if not raw:
        return default
    return raw.lower() in {"1", "true", "yes", "on"}


def run_sandbox_enforcement_probe(*, environment: str | None = None) -> SandboxProbeResult:
    """Run startup/runtime checks that prove sandbox policy is enforceable."""

    settings = get_settings()
    env_name = str(environment or settings.env or "").strip().lower()
    probe_cfg = settings.learning_artifacts.sandbox_probe
    enforce_envs = {item.strip().lower() for item in probe_cfg.enforce_in_envs if str(item).strip()}
    if env_name not in enforce_envs:
        return SandboxProbeResult(
            passed=True,
            reason_code="sandbox_probe_not_required_for_env",
            details={"env": env_name, "enforce_in_envs": sorted(enforce_envs)},
        )

    sandbox_cfg = settings.tooling_execution.sandbox
    checks: dict[str, Any] = {
        "env": env_name,
        "sandbox_enabled": sandbox_cfg.enabled,
        "mode": sandbox_cfg.mode,
        "seccomp_profile": sandbox_cfg.seccomp_profile,
        "apparmor_profile": sandbox_cfg.apparmor_profile,
        "read_only_rootfs": sandbox_cfg.read_only_rootfs,
        "no_new_privileges": sandbox_cfg.no_new_privileges,
        "checked_at": datetime.now(UTC).isoformat(),
    }
    if not sandbox_cfg.enabled:
        return SandboxProbeResult(
            passed=False,
            reason_code="sandbox_probe_failed_sandbox_disabled",
            details=checks,
        )
    if probe_cfg.require_no_new_privileges and not sandbox_cfg.no_new_privileges:
        return SandboxProbeResult(
            passed=False,
            reason_code="sandbox_probe_failed_no_new_privileges",
            details=checks,
        )
    if probe_cfg.require_read_only_rootfs and not sandbox_cfg.read_only_rootfs:
        return SandboxProbeResult(
            passed=False,
            reason_code="sandbox_probe_failed_read_only_rootfs",
            details=checks,
        )

    seccomp = str(sandbox_cfg.seccomp_profile or "").strip().lower()
    if probe_cfg.require_seccomp and (not seccomp or seccomp in {"unconfined", "disabled", "none"}):
        return SandboxProbeResult(
            passed=False,
            reason_code="sandbox_probe_failed_seccomp_profile",
            details=checks,
        )
    apparmor = str(sandbox_cfg.apparmor_profile or "").strip().lower()
    if probe_cfg.require_apparmor and (not apparmor or apparmor in {"unconfined", "disabled", "none"}):
        return SandboxProbeResult(
            passed=False,
            reason_code="sandbox_probe_failed_apparmor_profile",
            details=checks,
        )

    runtime_allow_priv_escalation = _parse_bool(
        os.getenv("ARIA_RUNTIME_ALLOW_PRIVILEGE_ESCALATION", ""),
        default=False,
    )
    runtime_cap_drop_all = _parse_bool(
        os.getenv("ARIA_RUNTIME_CAP_DROP_ALL", ""),
        default=True,
    )
    checks["runtime_allow_privilege_escalation"] = runtime_allow_priv_escalation
    checks["runtime_cap_drop_all"] = runtime_cap_drop_all
    if runtime_allow_priv_escalation:
        return SandboxProbeResult(
            passed=False,
            reason_code="sandbox_probe_failed_runtime_privilege_escalation",
            details=checks,
        )
    if not runtime_cap_drop_all:
        return SandboxProbeResult(
            passed=False,
            reason_code="sandbox_probe_failed_runtime_capabilities_not_dropped",
            details=checks,
        )

    probe_parameters = {
        "url": probe_cfg.deny_probe_url,
        "runtime_url": probe_cfg.deny_probe_url,
    }
    decision = get_sandbox_enforcer().evaluate(
        capability=probe_cfg.deny_probe_capability,
        parameters=probe_parameters,
        metadata={"workspace_root": str(Path.cwd())},
    )
    checks["deny_probe_decision"] = {
        "allowed": decision.allowed,
        "reason_code": decision.reason_code,
        "details": decision.details,
    }
    if decision.allowed:
        return SandboxProbeResult(
            passed=False,
            reason_code="sandbox_probe_failed_deny_behavior_not_enforced",
            details=checks,
        )

    return SandboxProbeResult(
        passed=True,
        reason_code="sandbox_probe_passed",
        details=checks,
    )

