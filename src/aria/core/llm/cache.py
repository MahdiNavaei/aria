"""KV-like prompt cache helpers for repeated LLM calls."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from hashlib import sha256
from typing import Any

from pydantic import BaseModel, Field


class CacheEntry(BaseModel):
    """Cached prompt prefix metadata."""

    cache_id: str
    prompt_hash: str
    prompt_prefix: str
    kv_state: Any
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    last_used: datetime = Field(default_factory=lambda: datetime.now(UTC))
    use_count: int = 0


class KVCacheManager:
    """Simple in-memory LRU cache for prompt prefix state."""

    def __init__(self, max_entries: int = 20, ttl_minutes: int = 30) -> None:
        self._caches: dict[str, CacheEntry] = {}
        self._max_entries = max(1, max_entries)
        self._ttl = timedelta(minutes=max(1, ttl_minutes))

    @staticmethod
    def _hash_prompt(prompt: str) -> str:
        return sha256(prompt.encode("utf-8")).hexdigest()[:16]

    async def get_cache(self, prompt_prefix: str) -> CacheEntry | None:
        """Return cache entry by exact prefix hash."""
        cache_id = self._hash_prompt(prompt_prefix)
        entry = self._caches.get(cache_id)
        if entry is None:
            return None

        if datetime.now(UTC) - entry.created_at > self._ttl:
            del self._caches[cache_id]
            return None

        entry.last_used = datetime.now(UTC)
        entry.use_count += 1
        return entry

    async def store_cache(self, prompt_prefix: str, kv_state: Any) -> str:
        """Store one cache entry and evict LRU if needed."""
        if len(self._caches) >= self._max_entries:
            self._evict_lru()

        cache_id = self._hash_prompt(prompt_prefix)
        self._caches[cache_id] = CacheEntry(
            cache_id=cache_id,
            prompt_hash=cache_id,
            prompt_prefix=prompt_prefix,
            kv_state=kv_state,
        )
        return cache_id

    def find_matching_prefix(self, prompt: str) -> tuple[CacheEntry | None, str]:
        """Find longest cached prefix that matches the prompt."""
        best_match: CacheEntry | None = None
        best_len = 0

        for entry in self._caches.values():
            if not prompt.startswith(entry.prompt_prefix):
                continue
            candidate_len = len(entry.prompt_prefix)
            if candidate_len > best_len:
                best_len = candidate_len
                best_match = entry

        if best_match is None:
            return None, prompt

        best_match.last_used = datetime.now(UTC)
        best_match.use_count += 1
        remaining = prompt[len(best_match.prompt_prefix) :]
        return best_match, remaining

    def _evict_lru(self) -> None:
        if not self._caches:
            return
        lru_key = min(self._caches, key=lambda key: self._caches[key].last_used)
        del self._caches[lru_key]


_cache: KVCacheManager | None = None


def get_kv_cache_manager() -> KVCacheManager:
    """Return singleton KV cache manager."""
    global _cache  # noqa: PLW0603
    if _cache is None:
        _cache = KVCacheManager()
    return _cache
