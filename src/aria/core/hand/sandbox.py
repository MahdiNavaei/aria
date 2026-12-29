"""Sandbox policy and container execution helpers for external actions."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from aria.config import get_settings
from aria.config.tooling_execution import SandboxConfig
from aria.core.policy_wall import rules as policy_rules


class SandboxViolation(RuntimeError):
    """Raised when sandbox policy is violated."""


@dataclass(slots=True)
class SandboxDecision:
    """Sandbox policy decision payload."""

    allowed: bool
    reason_code: str
    remediation_hint: str
    details: dict[str, Any]


class SandboxPolicyEnforcer:
    """Evaluate and enforce sandbox preconditions."""

    def __init__(self, config: SandboxConfig | None = None) -> None:
        self._config = config

    @property
    def config(self) -> SandboxConfig:
        if self._config is None:
            return get_settings().tooling_execution.sandbox
        return self._config

    def evaluate(
        self,
        *,
        capability: str,
        parameters: dict[str, Any],
        metadata: dict[str, Any],
    ) -> SandboxDecision:
        cfg = self.config
        cap = str(capability or "").strip().lower()
        params = dict(parameters or {})
        meta = dict(metadata or {})

        high_risk = policy_rules.is_high_impact_capability(cap)
        command = policy_rules.extract_command(params)
        sandbox_required = cap in {item.lower() for item in cfg.require_for_capabilities} or bool(command) or high_risk

        if not cfg.enabled:
            if sandbox_required and cfg.fail_closed:
                return SandboxDecision(
                    allowed=False,
                    reason_code="sandbox_disabled_fail_closed",
                    remediation_hint="Enable tooling sandbox before executing this high-risk action.",
                    details={"capability": cap},
                )
            return SandboxDecision(allowed=True, reason_code="sandbox_not_required", remediation_hint="", details={})

        unsafe_path, blocked_path = policy_rules.has_unsafe_path(
            params,
            workspace_root=self._workspace_root(meta),
        )
        if unsafe_path:
            return SandboxDecision(
                allowed=False,
                reason_code="sandbox_path_violation",
                remediation_hint="Use workspace-scoped paths only.",
                details={"blocked_path": blocked_path, "capability": cap},
            )

        if cfg.network_egress_enforced:
            bad_destination = self._find_disallowed_destination(
                params,
                cfg,
                metadata=meta,
            )
            if bad_destination is not None:
                return SandboxDecision(
                    allowed=False,
                    reason_code="sandbox_network_violation",
                    remediation_hint="Destination is خارج از allowlist شبکه. مقصد را اصلاح کنید.",
                    details={"destination": bad_destination, "capability": cap},
                )

        return SandboxDecision(
            allowed=True,
            reason_code="sandbox_allow",
            remediation_hint="",
            details={
                "sandbox_mode": cfg.mode,
                "sandbox_required": sandbox_required,
            },
        )

    def ensure_allowed(self, *, capability: str, parameters: dict[str, Any], metadata: dict[str, Any]) -> SandboxDecision:
        decision = self.evaluate(capability=capability, parameters=parameters, metadata=metadata)
        if not decision.allowed:
            raise SandboxViolation(decision.reason_code)
        return decision

    def build_container_command(
        self,
        *,
        command: str,
        workspace_root: str,
        scoped_env: dict[str, str] | None = None,
    ) -> list[str]:
        """Build deterministic docker command for containerized sandbox execution."""

        cfg = self.config
        workspace = Path(workspace_root).resolve()
        docker_cmd = [
            "docker",
            "run",
            "--rm",
            "--network",
            "none",
            "--cap-drop",
            "ALL",
            "--pids-limit",
            "128",
            "--security-opt",
            f"seccomp={cfg.seccomp_profile}",
            "--security-opt",
            f"apparmor={cfg.apparmor_profile}",
        ]
        if cfg.no_new_privileges:
            docker_cmd.extend(["--security-opt", "no-new-privileges"])
        if cfg.read_only_rootfs:
            docker_cmd.append("--read-only")
        docker_cmd.extend(["-v", f"{workspace}:/workspace:rw"])

        for key, value in sorted((scoped_env or {}).items()):
            docker_cmd.extend(["-e", f"{key}={value}"])

        docker_cmd.extend(
            [
                cfg.container_image,
                "sh",
                "-lc",
                command,
            ],
        )
        return docker_cmd

    @staticmethod
    def _workspace_root(metadata: dict[str, Any]) -> str:
        root = str(metadata.get("workspace_root") or "").strip()
        if root:
            return root
        return str(Path(__file__).resolve().parents[4])

    @staticmethod
    def _find_disallowed_destination(
        parameters: dict[str, Any],
        cfg: SandboxConfig,
        *,
        metadata: dict[str, Any] | None = None,
    ) -> str | None:
        allowlist = {
            str(item).strip().lower().replace("www.", "")
            for item in cfg.network_allowlist_domains
            if str(item).strip()
        }
        allowlist.update(
            str(item).strip().lower().replace("www.", "")
            for item in cfg.mcp_authorized_endpoints
            if str(item).strip()
        )
        meta = dict(metadata or {})
        approved_domains = meta.get("approved_domains")
        if isinstance(approved_domains, list):
            for item in approved_domains:
                raw = str(item or "").strip()
                if not raw:
                    continue
                host = urlsplit(raw if "://" in raw else f"https://{raw}").hostname or raw
                host_norm = str(host or "").strip().lower().replace("www.", "")
                if host_norm:
                    allowlist.add(host_norm)
        for key in ("url", "endpoint", "host", "runtime_url", "current_url"):
            raw = parameters.get(key)
            if not isinstance(raw, str) or not raw.strip():
                continue
            host = urlsplit(raw if "://" in raw else f"https://{raw}").hostname
            host_norm = str(host or "").strip().lower().replace("www.", "")
            if not host_norm:
                continue
            if allowlist and not any(SandboxPolicyEnforcer._host_matches_allow_rule(host_norm, item) for item in allowlist):
                return raw
        return None

    @staticmethod
    def _host_matches_allow_rule(host: str, rule: str) -> bool:
        host_norm = str(host or "").strip().lower().replace("www.", "")
        rule_norm = str(rule or "").strip().lower()
        if not host_norm or not rule_norm:
            return False
        if rule_norm.startswith("="):
            exact = rule_norm[1:].strip().replace("www.", "")
            return bool(exact) and host_norm == exact
        return host_norm == rule_norm or host_norm.endswith(f".{rule_norm}")


def get_sandbox_enforcer() -> SandboxPolicyEnforcer:
    """Return sandbox enforcer bound to runtime settings."""

    return SandboxPolicyEnforcer()
