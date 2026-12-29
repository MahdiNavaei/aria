"""Tests for LLM client abstraction."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from aria.core.llm.base import LLMResponse, Message, ModelRole


def test_message_creation():
    """Message should be created with role and content."""
    msg = Message(role="user", content="Hello")
    assert msg.role == "user"
    assert msg.content == "Hello"
    assert msg.images is None


def test_message_with_images():
    """Message should support image attachments."""
    msg = Message(role="user", content="Analyze", images=["base64data"])
    assert msg.images == ["base64data"]


def test_llm_response():
    """LLMResponse should hold content and metadata."""
    resp = LLMResponse(content="Hello!", model="test-model", tokens_used=10)
    assert resp.content == "Hello!"
    assert resp.model == "test-model"
    assert resp.tokens_used == 10


def test_model_role_values():
    """ModelRole enum should have all expected roles."""
    assert ModelRole.BRAIN.value == "brain"
    assert ModelRole.BRAIN_PERSIAN.value == "brain_persian"
    assert ModelRole.EYE.value == "eye"
    assert ModelRole.CODER.value == "coder"
    assert ModelRole.ML.value == "ml"
    assert ModelRole.AUDIO.value == "audio"


def test_get_llm_client_returns_singleton():
    """get_llm_client should return the same instance."""
    from aria.core.llm import get_llm_client

    # Both calls should return same type (may fail if Ollama not running,
    # but the factory should at least not crash on import)
    try:
        c1 = get_llm_client()
        c2 = get_llm_client()
        assert c1 is c2
    except (ConnectionError, RuntimeError):
        # Expected if Ollama is not running
        pass


def test_ollama_client_model_routing():
    """OllamaClient should route roles to correct models."""
    from aria.core.llm.ollama import OllamaClient

    client = OllamaClient()
    brain_model = client._get_model(ModelRole.BRAIN)
    eye_model = client._get_model(ModelRole.EYE)

    # Models should be non-empty strings
    assert isinstance(brain_model, str) and len(brain_model) > 0
    assert isinstance(eye_model, str) and len(eye_model) > 0
    # Different roles should (usually) map to different models
    # (unless config overrides)


@pytest.mark.asyncio
async def test_openai_client_generate_raises_on_empty_choices() -> None:
    """OpenAI client should not index into an empty choices list."""
    from aria.core.llm.openai import OpenAIClient

    client = OpenAIClient.__new__(OpenAIClient)
    client._settings = SimpleNamespace(roles={}, model_name="gpt-4o-mini")
    client._semaphore = asyncio.Semaphore(1)
    client._client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=AsyncMock(return_value=SimpleNamespace(choices=[], usage=None)),
            ),
        ),
    )

    with pytest.raises(ValueError, match="missing choices"):
        await client.generate([Message(role="user", content="hello")], retries=0)
