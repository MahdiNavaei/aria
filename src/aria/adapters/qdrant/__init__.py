"""Qdrant adapter utilities.

This is intentionally lightweight: it provides a shared QdrantClient singleton for
health checks and learning verification without coupling to Mem0 internals.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

from qdrant_client import QdrantClient
from qdrant_client.http import exceptions as qdrant_exceptions

from aria.config import get_settings
from aria.utils.logging import get_logger

logger = get_logger(__name__)

_client: QdrantClient | None = None
_client_lock: asyncio.Lock | None = None


def _get_lock() -> asyncio.Lock:
    global _client_lock  # noqa: PLW0603
    if _client_lock is None:
        _client_lock = asyncio.Lock()
    return _client_lock


async def get_qdrant_client() -> QdrantClient:
    """Return a singleton Qdrant client configured from ARIA settings."""
    global _client  # noqa: PLW0603
    async with _get_lock():
        if _client is None:
            cfg = get_settings().memory.mem0.vector_store.config
            _client = QdrantClient(host=cfg.host, port=int(cfg.port))
        return _client


async def ping_qdrant() -> bool:
    """Return True if Qdrant is reachable."""
    try:
        client = await get_qdrant_client()

        def _ping() -> None:
            _ = client.get_collections()

        await asyncio.to_thread(_ping)
        return True
    except Exception as exc:  # noqa: BLE001
        logger.debug("Qdrant ping failed", error=str(exc))
        return False


async def get_vector_store() -> QdrantClient:
    """Backwards-compatible alias used by API health checks."""
    return await get_qdrant_client()


async def count_points_containing_trace_id(
    *,
    trace_id: str,
    collection_name: str | None = None,
    max_pages: int = 8,
    page_size: int = 128,
) -> int:
    """Best-effort count of points whose payload contains trace_id.

    This intentionally does not assume a specific Mem0/Qdrant payload schema.
    It scrolls a bounded number of pages and matches trace_id by JSON string search.
    """
    if not trace_id:
        return 0

    client = await get_qdrant_client()
    cfg = get_settings().memory.mem0.vector_store.config
    target_collection = collection_name or cfg.collection_name

    def _scroll() -> int:
        offset: Any = None
        seen = 0
        found = 0
        for _ in range(max(1, int(max_pages))):
            points, next_offset = client.scroll(
                collection_name=target_collection,
                limit=max(1, int(page_size)),
                offset=offset,
                with_payload=True,
                with_vectors=False,
            )
            if not points:
                break
            for point in points:
                seen += 1
                payload = getattr(point, "payload", None) or {}
                try:
                    blob = json.dumps(payload, ensure_ascii=False)
                except TypeError:
                    blob = str(payload)
                if trace_id in blob:
                    found += 1
            offset = next_offset
            if offset is None:
                break
        return found

    try:
        return int(await asyncio.to_thread(_scroll))
    except qdrant_exceptions.UnexpectedResponse as exc:
        logger.debug("Qdrant scroll failed", error=str(exc))
        return 0
    except Exception as exc:  # noqa: BLE001
        logger.debug("Qdrant count failed", error=str(exc))
        return 0


__all__ = [
    "count_points_containing_trace_id",
    "get_qdrant_client",
    "get_vector_store",
    "ping_qdrant",
]

