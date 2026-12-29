"""Persistent Trace Storage for SkillExtractor.

Provides Redis-backed storage for trace signatures and data,
surviving process restarts. Falls back to in-memory dict if
Redis is unavailable.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from typing import Any

from aria.utils.logging import get_logger

logger = get_logger(__name__)

REDIS_PREFIX = "aria:traces:"
DEFAULT_TTL_DAYS = 30


class TraceStore:
    """Persistent trace storage with Redis backend and in-memory fallback."""

    def __init__(self, ttl_days: int = DEFAULT_TTL_DAYS) -> None:
        self._ttl_days = ttl_days
        self._memory: dict[str, list[dict[str, Any]]] = {}
        self._redis = None
        self._use_redis = False
        self._init_redis()

    def _init_redis(self) -> None:
        """Try to connect to Redis for persistent storage."""
        try:
            from aria.adapters.redis.state_store import get_state_store  # noqa: PLC0415
            _ = get_state_store

            # We'll lazily connect on first use
            self._use_redis = True
            logger.debug("Trace store: Redis backend available")
        except ImportError:
            self._use_redis = False
            logger.debug("Trace store: Using in-memory fallback")

    async def get_traces(self, signature: str) -> list[dict[str, Any]]:
        """Get all traces for a signature."""
        if self._use_redis:
            try:
                store = await self._get_redis()
                raw = await store.get(f"{REDIS_PREFIX}{signature}")
                if raw:
                    return json.loads(raw) if isinstance(raw, str) else []
            except Exception as exc:
                logger.debug("Redis trace read failed, using memory", error=str(exc))

        return [e.get("trace_data", {}) for e in self._memory.get(signature, [])]

    async def store_trace(self, signature: str, trace: dict[str, Any]) -> None:
        """Store a trace for future comparison."""
        entry = {
            "signature": signature,
            "trace_data": trace,
            "created_at": datetime.now(UTC).isoformat(),
        }

        # Always update memory
        self._memory.setdefault(signature, []).append(entry)

        # Also persist to Redis
        if self._use_redis:
            try:
                store = await self._get_redis()
                existing = await self.get_traces(signature)
                existing.append(trace)
                ttl_seconds = self._ttl_days * 86400
                await store.set(
                    f"{REDIS_PREFIX}{signature}",
                    json.dumps(existing, default=str),
                    ex=ttl_seconds,
                )
            except Exception as exc:
                logger.debug("Redis trace write failed", error=str(exc))

    async def clear_signature(self, signature: str) -> None:
        """Clear all traces for a signature (after skill extraction)."""
        self._memory.pop(signature, None)
        if self._use_redis:
            try:
                store = await self._get_redis()
                await store.delete(f"{REDIS_PREFIX}{signature}")
            except Exception as exc:  # noqa: BLE001
                logger.debug(
                    "Redis trace clear failed",
                    signature=signature,
                    error=str(exc),
                )

    async def cleanup_old(self) -> int:
        """Remove traces older than TTL. Returns count removed."""
        cutoff = datetime.now(UTC) - timedelta(days=self._ttl_days)
        removed = 0

        for sig in list(self._memory.keys()):
            filtered = []
            for entry in self._memory[sig]:
                created_str = entry.get("created_at", "")
                try:
                    created = datetime.fromisoformat(created_str)
                    if created >= cutoff:
                        filtered.append(entry)
                    else:
                        removed += 1
                except (ValueError, TypeError):
                    filtered.append(entry)

            if filtered:
                self._memory[sig] = filtered
            else:
                del self._memory[sig]

        return removed

    async def _get_redis(self):
        """Lazy Redis connection."""
        if self._redis is None:
            from aria.adapters.redis.state_store import get_state_store  # noqa: PLC0415
            self._redis = await get_state_store()
        return self._redis
