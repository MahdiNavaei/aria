"""Redis-backed idempotency backend."""

from __future__ import annotations

from typing import Any

from aria.adapters.redis.state_store import get_state_store
from aria.core.hand.idempotency.store import IdempotencyBackend, IdempotencyState


class RedisIdempotencyBackend(IdempotencyBackend):
    """Adapter over StateStore idempotency operations."""

    async def get(self, key: str) -> dict[str, Any] | None:
        store = await get_state_store()
        return await store.idempotency_get(key)

    async def set_if_absent(
        self,
        key: str,
        record: dict[str, Any],
        *,
        ttl_seconds: int,
    ) -> bool:
        store = await get_state_store()
        return await store.idempotency_set_if_absent(
            key,
            record,
            ttl_seconds=ttl_seconds,
        )

    async def compare_and_set(
        self,
        key: str,
        *,
        expected_owner: str,
        expected_state: IdempotencyState,
        record: dict[str, Any],
        ttl_seconds: int,
    ) -> bool:
        store = await get_state_store()
        return await store.idempotency_compare_and_set(
            key,
            expected_owner=expected_owner,
            expected_state=expected_state.value,
            record=record,
            ttl_seconds=ttl_seconds,
        )

    async def release_if_matches(
        self,
        key: str,
        *,
        expected_owner: str,
        expected_state: IdempotencyState,
    ) -> bool:
        store = await get_state_store()
        return await store.idempotency_release_if_matches(
            key,
            expected_owner=expected_owner,
            expected_state=expected_state.value,
        )

