"""Shared idempotency backend interfaces and primitives."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Protocol


class IdempotencyState(str, Enum):
    """Durable execution state per idempotency key."""

    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass(slots=True, frozen=True)
class IdempotencyRecord:
    """Normalized idempotency record payload."""

    state: IdempotencyState
    owner: str
    payload: dict[str, Any]


class IdempotencyBackend(Protocol):
    """Backend protocol for idempotency persistence."""

    async def get(self, key: str) -> dict[str, Any] | None:
        """Fetch one idempotency record by key."""

    async def set_if_absent(
        self,
        key: str,
        record: dict[str, Any],
        *,
        ttl_seconds: int,
    ) -> bool:
        """Store key when missing (SET NX equivalent)."""

    async def compare_and_set(
        self,
        key: str,
        *,
        expected_owner: str,
        expected_state: IdempotencyState,
        record: dict[str, Any],
        ttl_seconds: int,
    ) -> bool:
        """Atomically replace record only for matching owner/state."""

    async def release_if_matches(
        self,
        key: str,
        *,
        expected_owner: str,
        expected_state: IdempotencyState,
    ) -> bool:
        """Delete record only for matching owner/state."""

