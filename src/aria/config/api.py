"""API configuration models."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CORSConfig(BaseModel):
    """CORS configuration."""

    enabled: bool = True
    origins: list[str] = Field(default_factory=list)
    origin_regex: str | None = None
    allow_credentials: bool = True
    allow_methods: list[str] = Field(default_factory=lambda: ["*"])
    allow_headers: list[str] = Field(default_factory=lambda: ["*"])
    unsafe_policy_mode: Literal[
        "prod_fail_dev_safe",
        "always_fail",
        "always_safe_fallback",
    ] = "prod_fail_dev_safe"


class HITLTimeoutWorkerConfig(BaseModel):
    """HITL timeout worker runtime wiring and leader-election settings."""

    enabled_in_api: bool = True
    dedicated_worker_enabled: bool = False
    poll_interval_seconds: int = 5
    batch_size: int = 128
    leader_lock_name: str = "hitl_timeout_leader_lock"
    leader_lock_ttl_seconds: int = 30
    leader_renew_interval_seconds: int = 10
    leader_renew_jitter_ratio: float = 0.1
    jitter_ms: int = 250


class WebSocketConfig(BaseModel):
    """WebSocket configuration."""

    ping_interval: int = 30
    max_connections: int = 100
    require_token: bool = False
    auth_token: str | None = None
    auth_header: str = "x-api-key"
    enforce_tenant_isolation: bool = False
    tenant_header: str = "x-tenant-id"


class APIAuthConfig(BaseModel):
    """Locally configured API keys and explicit administrator principals."""

    tokens: dict[str, str] = Field(default_factory=dict)
    admin_principals: list[str] = Field(default_factory=list)


class APIConfig(BaseModel):
    """Top-level API configuration."""

    model_config = ConfigDict(extra="ignore")

    host: str = "0.0.0.0"  # noqa: S104
    port: int = 8000
    reload: bool = True
    auth: APIAuthConfig = Field(default_factory=APIAuthConfig)
    cors: CORSConfig = Field(default_factory=CORSConfig)
    websocket: WebSocketConfig = Field(default_factory=WebSocketConfig)
    hitl_timeout_worker: HITLTimeoutWorkerConfig = Field(default_factory=HITLTimeoutWorkerConfig)
