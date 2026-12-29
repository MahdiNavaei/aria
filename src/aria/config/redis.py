"""Redis configuration models."""

from __future__ import annotations

from pydantic import BaseModel, Field


class RedisConfig(BaseModel):
    """Redis configuration for state and cache."""

    host: str = "localhost"
    port: int = 6379
    db: int = 0
    password: str | None = None
    hitl_pending_legacy_fallback: bool = False
    retry_max_attempts: int = 3
    retry_base_delay_seconds: float = 0.2
    retry_max_delay_seconds: float = 1.0
    retry_jitter_ratio: float = 0.1
    lock_retry_max_attempts: int = 1
    lock_retry_base_delay_seconds: float = 0.05
    lock_retry_max_delay_seconds: float = 0.1
    lock_retry_jitter_ratio: float = 0.0
    lock_acquire_max_attempts: int = 3
    lock_acquire_min_backoff_ms: int = 20
    lock_acquire_max_backoff_ms: int = 200
    lock_acquire_jitter_ratio: float = 0.2
    recovery_sweep_limit: int = 200
    ttl_defaults: dict[str, int] = Field(
        default_factory=lambda: {
            "session_state": 86400,
            "working_memory": 14400,
            "cache": 3600,
            "llm_cache": 900,
            "idempotency": 3600,
            "lock_lease_ms": 30000,
        },
    )
    key_prefixes: dict[str, str] = Field(
        default_factory=lambda: {
            "session": "session",
            "memory": "memory",
            "cache": "cache",
            "flag": "flag",
            "hitl": "aria:hitl",
            "idempotency": "idempotency",
            "lock": "aria:lock",
            "fence": "aria:fence",
        },
    )
