"""Typed contracts for Redis locking and transition outcomes."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class LockLeaseResult:
    """Lease acquire result for tokenized distributed locks."""

    acquired: bool
    owner_id: str
    token: str = ""
    fencing_token: int = 0
    ttl_ms: int = 0
    reason: str = ""

    def __bool__(self) -> bool:
        """Allow compatibility with boolean checks in legacy call sites."""
        return bool(self.acquired)


@dataclass(slots=True)
class TransitionOutcome:
    """Canonical transition result for CAS/fencing guarded writes."""

    applied: bool
    reason: str
    previous_state: str = ""
    new_state: str = ""
    version: int = 0
    transition_id: str = ""
    fencing_token: int = 0


@dataclass(slots=True)
class RedisKeyPolicyEntry:
    """Machine-readable Redis key taxonomy entry."""

    key_family: str
    prefix: str
    owner_subsystem: str
    ttl_required: bool
    default_ttl_seconds: int | None = None
    retention_strategy: str = "ephemeral"
    contains_pii: bool = False
    notes: str = ""
