"""Policy wall configuration models."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class PolicyWallAllowlistConfig(BaseModel):
    """Explicit allowlists for policy wall checks."""

    domains: list[str] = Field(default_factory=list)
    tools: list[str] = Field(default_factory=list)
    mcp_servers: list[str] = Field(default_factory=list)


class PolicyWallUnsafeOpsConfig(BaseModel):
    """Unsafe operation controls."""

    blocked: bool = True
    blocked_command_tokens: list[str] = Field(
        default_factory=lambda: [
            "rm -rf",
            "del /f",
            "format",
            "reg add",
            "reg delete",
            "powershell -enc",
            "curl http://127.",
            "curl http://169.254.169.254",
            "Invoke-WebRequest file://",
        ],
    )


class PolicyWallConfig(BaseModel):
    """Top-level policy wall runtime settings."""

    model_config = ConfigDict(extra="ignore")

    enabled: bool = True
    mode: str = "strict"
    allowlist: PolicyWallAllowlistConfig = Field(default_factory=PolicyWallAllowlistConfig)
    unsafe_ops: PolicyWallUnsafeOpsConfig = Field(default_factory=PolicyWallUnsafeOpsConfig)

    def is_strict(self) -> bool:
        return self.mode.strip().lower() == "strict"

