"""Speculative decoding helpers (best-effort local implementation)."""

from __future__ import annotations

from collections.abc import AsyncIterator

from pydantic import BaseModel

from aria.core.llm.base import Message, ModelRole
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class SpeculativeConfig(BaseModel):
    """Runtime configuration for speculative decoding."""

    draft_model: str = "tinyllama"
    main_model: str = "qwen3-7b"
    speculation_length: int = 4
    acceptance_threshold: float = 0.85


class SpeculativeDecoder:
    """Small wrapper that can stream main-model text in chunks.

    Notes:
    - True token-level speculative verification depends on backend logprob support.
    - This implementation keeps the interface and degrades gracefully.
    """

    def __init__(self, config: SpeculativeConfig | None = None) -> None:
        self._config = config or SpeculativeConfig()

    async def generate(
        self,
        prompt: str,
        *,
        role: ModelRole = ModelRole.BRAIN,
        max_tokens: int = 256,
    ) -> AsyncIterator[str]:
        """Yield text chunks from a single completion.

        This method keeps API compatibility with a future token-level implementation.
        """
        from aria.core.llm import get_llm_client  # noqa: PLC0415

        client = get_llm_client()
        response = await client.generate(
            [Message(role="user", content=prompt)],
            role=role,
            max_tokens=max_tokens,
        )

        text = response.content or ""
        if not text:
            return

        # Chunking improves UI responsiveness while staying backend-agnostic.
        chunk_size = max(16, min(128, self._config.speculation_length * 16))
        for start in range(0, len(text), chunk_size):
            yield text[start : start + chunk_size]


_decoder: SpeculativeDecoder | None = None


def get_speculative_decoder() -> SpeculativeDecoder:
    """Return singleton speculative decoder."""
    global _decoder  # noqa: PLW0603
    if _decoder is None:
        _decoder = SpeculativeDecoder()
    return _decoder
