"""Scoped response cache for repeated LLM requests."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from aria.adapters.redis.state_store import get_state_store
from aria.core.llm.base import LLMClient, LLMResponse, Message, ModelRole
from aria.utils.logging import get_logger

logger = get_logger(__name__)


def _normalize_messages(messages: list[Message]) -> list[dict[str, Any]]:
    return [
        {
            "role": str(msg.role),
            "content": str(msg.content),
            "images": list(msg.images or []),
        }
        for msg in messages
    ]


def _cache_key(
    *,
    tenant_id: str,
    user_id: str,
    role: ModelRole,
    messages: list[Message],
    kwargs: dict[str, Any],
) -> str:
    normalized_kwargs = {
        key: kwargs[key]
        for key in sorted(kwargs.keys())
        if key in {"model", "temperature", "max_tokens", "fallback_models", "reliability_mode", "think", "format"}
    }
    payload = {
        "tenant_id": str(tenant_id or "default"),
        "user_id": str(user_id or "default"),
        "role": role.value,
        "messages": _normalize_messages(messages),
        "kwargs": normalized_kwargs,
    }
    digest = hashlib.sha256(
        json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8"),
    ).hexdigest()
    return f"llm:resp:{digest[:32]}"


async def generate_with_scoped_cache(
    *,
    client: LLMClient,
    tenant_id: str,
    user_id: str,
    messages: list[Message],
    role: ModelRole,
    ttl_seconds: int = 180,
    **kwargs: Any,  # noqa: ANN401
) -> LLMResponse:
    """Generate with short-lived scoped cache to reduce repeated latency."""
    key = _cache_key(
        tenant_id=tenant_id,
        user_id=user_id,
        role=role,
        messages=messages,
        kwargs=kwargs,
    )

    cached_payload: dict[str, Any] | None = None
    try:
        store = await get_state_store()
        raw = await store.cache_get(key)
        if (
            isinstance(raw, dict)
            and {"content", "model", "tokens_used"}.issubset(raw.keys())
            and isinstance(raw.get("content"), str)
            and raw["content"].strip()
            and not (kwargs.get("format") and raw.get("finish_reason") == "length")
        ):
            cached_payload = raw
    except Exception as exc:  # noqa: BLE001
        logger.debug("LLM response cache read skipped", error=str(exc))

    if cached_payload is not None:
        metadata = dict(cached_payload.get("metadata") or {})
        metadata["cache_hit"] = True
        return LLMResponse(
            content=str(cached_payload.get("content") or ""),
            model=str(cached_payload.get("model") or "cached"),
            tokens_used=int(cached_payload.get("tokens_used") or 0),
            finish_reason=str(cached_payload.get("finish_reason") or "stop"),
            metadata=metadata,
        )

    response = await client.generate(messages=messages, role=role, **kwargs)
    payload = {
        "content": response.content,
        "model": response.model,
        "tokens_used": int(response.tokens_used),
        "finish_reason": response.finish_reason,
        "metadata": dict(response.metadata or {}),
    }
    try:
        store = await get_state_store()
        if response.content.strip() and not (kwargs.get("format") and response.finish_reason == "length"):
            await store.cache_set(key, payload, ttl=max(30, int(ttl_seconds)))
    except Exception as exc:  # noqa: BLE001
        logger.debug("LLM response cache write skipped", error=str(exc))

    response.metadata["cache_hit"] = False
    return response
