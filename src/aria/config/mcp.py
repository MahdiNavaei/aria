"""MCP configuration model."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class MCPConfig(BaseModel):
    """Configuration for MCP connectivity."""

    endpoint: str = Field(default="stdio://cursor-mcp-server")
    transport: Literal["stdio", "http"] | None = None
    port: int = Field(default=8931, ge=1, le=65535)
    cmd: str | None = None
    args: list[str] = Field(default_factory=list)
    connect_timeout_seconds: float = Field(default=8.0, gt=0)
    connect_timeout_ms: int = Field(default=10000, gt=0)
    tool_timeout_ms: int = Field(default=20000, gt=0)
    nav_timeout_ms: int = Field(default=30000, gt=0)
    screenshot_timeout_ms: int = Field(default=30000, gt=0)
