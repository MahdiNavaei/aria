"""Deterministic in-memory idempotency backend used by tests."""

from __future__ import annotations

import asyncio
import json
import time
from typing import Any

from aria.core.hand.idempotency.store import IdempotencyBackend, IdempotencyState


def _copy(payload: dict[str, Any]) -> dict[str, Any]:
    return json.loads(json.dumps(payload, ensure_ascii=False))


class MemoryIdempotencyBackend(IdempotencyBackend):
    """Single-process backend with TTL and CAS semantics."""

    def __init__(self) -> None:
        self._records: dict[str, tuple[dict[str, Any], float]] = {}
        self._lock = asyncio.Lock()

    async def get(self, key: str) -> dict[str, Any] | None:
        now = time.monotonic()
        async with self._lock:
            item = self._records.get(key)
            if item is None:
                return None
            record, expires_at = item
            if expires_at <= now:
                self._records.pop(key, None)
                return None
            return _copy(record)

    async def set_if_absent(
        self,
        key: str,
        record: dict[str, Any],
        *,
        ttl_seconds: int,
    ) -> bool:
        now = time.monotonic()
        expires_at = now + max(1, int(ttl_seconds))
        async with self._lock:
            item = self._records.get(key)
            if item is not None:
                _existing, existing_expiry = item
                if existing_expiry > now:
                    return False
            self._records[key] = (_copy(record), expires_at)
            return True

    async def compare_and_set(
        self,
        key: str,
        *,
        expected_owner: str,
        expected_state: IdempotencyState,
        record: dict[str, Any],
        ttl_seconds: int,
    ) -> bool:
        now = time.monotonic()
        expires_at = now + max(1, int(ttl_seconds))
        async with self._lock:
            item = self._records.get(key)
            if item is None:
                return False
            existing, existing_expiry = item
            if existing_expiry <= now:
                self._records.pop(key, None)
                return False
            owner = str(existing.get("owner") or "")
            state = str(existing.get("state") or "")
            if owner != str(expected_owner) or state != expected_state.value:
                return False
            self._records[key] = (_copy(record), expires_at)
            return True

    async def release_if_matches(
        self,
        key: str,
        *,
        expected_owner: str,
        expected_state: IdempotencyState,
    ) -> bool:
        async with self._lock:
            item = self._records.get(key)
            if item is None:
                return True
            existing, _expires_at = item
            owner = str(existing.get("owner") or "")
            state = str(existing.get("state") or "")
            if owner != str(expected_owner) or state != expected_state.value:
                return False
            self._records.pop(key, None)
            return True

