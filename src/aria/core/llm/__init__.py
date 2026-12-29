"""LLM client exports and factory."""

from __future__ import annotations

import inspect

from aria.config import get_settings
from aria.core.llm.base import LLMClient, LLMResponse, Message, ModelRole
from aria.core.llm.cache import KVCacheManager, get_kv_cache_manager
from aria.core.llm.ollama import OllamaClient
from aria.core.llm.router import LLMRouter, ReliabilityMode, RoutingDecision, get_llm_router
from aria.core.llm.speculative import SpeculativeDecoder, get_speculative_decoder
from aria.utils.logging import get_logger

logger = get_logger(__name__)

_llm_client: LLMClient | None = None


def get_llm_client() -> LLMClient:
    """Return a singleton LLM client based on configuration."""
    global _llm_client  # noqa: PLW0603
    if _llm_client is not None:
        return _llm_client

    settings = get_settings().llm
    if settings.provider == "ollama":
        _llm_client = OllamaClient()
    elif settings.provider == "openai":
        from aria.core.llm.openai import OpenAIClient  # noqa: PLC0415

        _llm_client = OpenAIClient()
    else:
        msg = f"Unsupported LLM provider: {settings.provider}"
        raise ValueError(msg)

    logger.info("LLM client initialized", provider=settings.provider)
    return _llm_client


async def close_llm_client() -> None:
    """Close and reset process-level LLM client singleton."""
    global _llm_client  # noqa: PLW0603
    client = _llm_client
    _llm_client = None
    if client is None:
        return

    close_method = getattr(client, "aclose", None) or getattr(client, "close", None)
    if callable(close_method):
        maybe_awaitable = close_method()
        if inspect.isawaitable(maybe_awaitable):
            await maybe_awaitable


__all__ = [
    "KVCacheManager",
    "LLMClient",
    "LLMRouter",
    "LLMResponse",
    "Message",
    "ModelRole",
    "ReliabilityMode",
    "RoutingDecision",
    "SpeculativeDecoder",
    "close_llm_client",
    "get_llm_client",
    "get_llm_router",
    "get_kv_cache_manager",
    "get_speculative_decoder",
]
