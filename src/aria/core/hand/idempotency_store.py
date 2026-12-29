"""Shared idempotency coordinator facade for Hand executor."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from aria.core.hand.idempotency import IdempotencyBackend, IdempotencyState, RedisIdempotencyBackend
from aria.core.schemas.execution import ExecutionResult
from aria.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass(slots=True, frozen=True)
class IdempotencyReservation:
    """Reservation outcome for one idempotency key."""

    status: str
    owner_token: str | None = None
    cached_result: ExecutionResult | None = None


class SharedIdempotencyStore:
    """Distributed idempotency coordinator backed by pluggable backends."""

    def __init__(
        self,
        *,
        backend: IdempotencyBackend | None = None,
        ttl_seconds: int = 3600,
        wait_timeout_ms: int = 2500,
        poll_interval_ms: int = 100,
    ) -> None:
        self._backend = backend or RedisIdempotencyBackend()
        self._ttl_seconds = max(30, int(ttl_seconds))
        self._wait_timeout_ms = max(100, int(wait_timeout_ms))
        self._poll_interval_ms = max(25, int(poll_interval_ms))

    async def reserve(self, idempotency_key: str) -> IdempotencyReservation:
        """Reserve execution ownership or return cached duplicate result."""
        existing = await self._read_result(idempotency_key)
        if existing is not None:
            return IdempotencyReservation(status="cached", cached_result=existing)

        owner = uuid4().hex
        in_progress = {
            "state": IdempotencyState.IN_PROGRESS.value,
            "owner": owner,
            "created_at": datetime.now(UTC).isoformat(),
        }
        claimed = await self._backend.set_if_absent(
            idempotency_key,
            in_progress,
            ttl_seconds=self._ttl_seconds,
        )
        if claimed:
            return IdempotencyReservation(status="proceed", owner_token=owner)

        # Another worker is processing the same idempotency key. Wait for completion
        # so duplicates can return the first completed result instead of re-executing.
        deadline = asyncio.get_running_loop().time() + (self._wait_timeout_ms / 1000.0)
        while asyncio.get_running_loop().time() < deadline:
            existing = await self._read_result(idempotency_key)
            if existing is not None:
                return IdempotencyReservation(status="cached", cached_result=existing)
            await asyncio.sleep(self._poll_interval_ms / 1000.0)

        return IdempotencyReservation(status="duplicate_in_flight")

    async def complete(
        self,
        idempotency_key: str,
        *,
        owner_token: str,
        result: ExecutionResult,
    ) -> bool:
        """Finalize idempotency record with completed execution result."""
        if not owner_token:
            return False
        state = IdempotencyState.COMPLETED if result.success else IdempotencyState.FAILED
        payload = {
            "state": state.value,
            "owner": owner_token,
            "completed_at": datetime.now(UTC).isoformat(),
            "result": result.model_dump(mode="json"),
        }
        return await self._backend.compare_and_set(
            idempotency_key,
            expected_owner=owner_token,
            expected_state=IdempotencyState.IN_PROGRESS,
            record=payload,
            ttl_seconds=self._ttl_seconds,
        )

    async def release(self, idempotency_key: str, *, owner_token: str) -> bool:
        """Release an in-progress reservation without caching a terminal result."""
        if not owner_token:
            return False
        return await self._backend.release_if_matches(
            idempotency_key,
            expected_owner=owner_token,
            expected_state=IdempotencyState.IN_PROGRESS,
        )

    async def _read_result(self, idempotency_key: str) -> ExecutionResult | None:
        record = await self._backend.get(idempotency_key)
        if not isinstance(record, dict):
            return None
        state = str(record.get("state") or "").strip().lower()
        if state not in {
            IdempotencyState.COMPLETED.value,
            IdempotencyState.FAILED.value,
        }:
            return None
        payload = record.get("result")
        if not isinstance(payload, dict):
            return None
        try:
            return ExecutionResult.model_validate(payload)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Invalid cached idempotency result payload", error=str(exc))
            return None
