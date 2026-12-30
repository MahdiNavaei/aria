"""Version-aware, scope-bound Mem0 retrieval without an unfiltered fallback."""
from __future__ import annotations

import inspect
from typing import Any


def normalize_results(payload: Any, *, user_id: str, limit: int) -> list[dict[str, Any]]:
    """Accept known result shapes and ignore malformed or foreign-owner entries."""
    if isinstance(payload, dict):
        payload = payload.get("results")
    if not isinstance(payload, list):
        return []
    results = []
    for item in payload:
        if not isinstance(item, dict):
            continue
        if "user_id" in item and item["user_id"] != user_id:
            continue
        metadata = item.get("metadata", {})
        if not isinstance(metadata, dict) or ("user_id" in metadata and metadata["user_id"] != user_id):
            continue
        results.append(item)
    return results[:limit]


def scoped_retrieval(method: Any, *args: Any, user_id: str, limit: int) -> list[dict[str, Any]]:
    """Use explicit filters for Mem0 2.x and explicit user_id for legacy versions."""
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
        raise ValueError("invalid_memory_limit")
    if not isinstance(user_id, str) or not user_id or user_id != user_id.strip():
        raise ValueError("invalid_memory_user")
    parameters = inspect.signature(method).parameters
    if "filters" in parameters and "top_k" in parameters:
        payload = method(*args, filters={"user_id": user_id}, top_k=limit)
    elif "user_id" in parameters and "limit" in parameters:
        payload = method(*args, user_id=user_id, limit=limit)
    else:
        raise TypeError("unsupported_mem0_retrieval_contract")
    return normalize_results(payload, user_id=user_id, limit=limit)
