"""Tooling execution and sandbox configuration models (Phase 5)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class EvidencePackConfig(BaseModel):
    """Evidence pack enforcement options."""

    required_for_external_actions: bool = True
    immutable_event_log_topic: str = "aria.execution.evidence.v1"


class SandboxConfig(BaseModel):
    """Sandbox policy for external tool execution."""

    enabled: bool = True
    mode: str = "container"
    fail_closed: bool = True
    require_for_capabilities: list[str] = Field(
        default_factory=lambda: [
            "cursor.run_command",
            "desktop.hotkey",
            "desktop.window.close",
            "desktop.window.maximize",
            "desktop.window.minimize",
            "desktop.type",
            "web.upload",
        ],
    )
    workspace_root: str = ""
    network_egress_enforced: bool = True
    network_allowlist_domains: list[str] = Field(default_factory=list)
    mcp_authorized_endpoints: list[str] = Field(default_factory=list)
    container_image: str = "python:3.11-slim"
    seccomp_profile: str = "default"
    apparmor_profile: str = "default"
    read_only_rootfs: bool = True
    no_new_privileges: bool = True

    def is_container_mode(self) -> bool:
        return self.mode.strip().lower() == "container"


class TrustScoringConfig(BaseModel):
    """Trust scoring policy for tools/MCP integrations."""

    enabled: bool = True
    registry_path: str = "outputs/security/tool_trust_registry.json"
    unknown_default_score: float = 0.25
    low_threshold: float = 0.40
    medium_threshold: float = 0.70
    history_limit: int = 50
    medium_requires_confirmation_on_high_risk: bool = True
    low_requires_judge_on_high_risk: bool = True


class RemoteRunnerConfig(BaseModel):
    """Optional remote runner delegation mode."""

    enabled: bool = False
    endpoint: str = "local://inproc"
    require_mtls: bool = True
    enforce_allowlist_in_production: bool = True
    disable_when_allowlist_missing: bool = False
    expected_runner_identity: str = "local.inproc"
    mtls_client_cert_path: str = ""
    mtls_client_key_path: str = ""
    mtls_ca_cert_path: str = ""
    allowed_runner_identities: list[str] = Field(default_factory=list)
    delegate_capabilities: list[str] = Field(
        default_factory=lambda: [
            "cursor.run_command",
            "desktop.type",
            "desktop.click",
            "web.upload",
        ],
    )


class ToolingExecutionConfig(BaseModel):
    """Top-level Phase5 tooling execution settings."""

    model_config = ConfigDict(extra="ignore")

    evidence: EvidencePackConfig = Field(default_factory=EvidencePackConfig)
    sandbox: SandboxConfig = Field(default_factory=SandboxConfig)
    trust: TrustScoringConfig = Field(default_factory=TrustScoringConfig)
    remote_runner: RemoteRunnerConfig = Field(default_factory=RemoteRunnerConfig)
