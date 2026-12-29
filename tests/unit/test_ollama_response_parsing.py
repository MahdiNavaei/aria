"""Unit tests for Ollama chat response parsing and normalization."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from aria.config.llm import LLMConfig
from aria.core.llm.base import Message, ModelRole
from aria.core.llm.ollama import OllamaClient, OllamaResponseError


class FakeChatResponse:
    """Fake ChatResponse-like object with .message.content (new ollama client)."""

    def __init__(self, content: str, eval_count: int = 42, done_reason: str = "stop") -> None:
        self.message = SimpleNamespace(content=content)
        self.eval_count = eval_count
        self.done_reason = done_reason


def test_ollama_chatresponse_object_parsing() -> None:
    """Fake ChatResponse with .message.content JSON string -> parsed ok."""
    json_content = '{"task_class":"windows","reason":"user requested"}'
    fake_response = FakeChatResponse(content=json_content, eval_count=10, done_reason="stop")

    normalized = OllamaClient._normalize_chat_response(fake_response)
    content, tokens_used, finish_reason = OllamaClient._parse_chat_response(normalized)

    assert content == json_content
    assert tokens_used == 10
    assert finish_reason == "stop"


def test_ollama_dict_response_parsing() -> None:
    """Existing dict format still passes."""
    response = {
        "message": {"content": "Hello, world!"},
        "eval_count": 5,
        "done_reason": "stop",
    }

    normalized = OllamaClient._normalize_chat_response(response)
    assert normalized is response

    content, tokens_used, finish_reason = OllamaClient._parse_chat_response(normalized)

    assert content == "Hello, world!"
    assert tokens_used == 5
    assert finish_reason == "stop"


def test_ollama_nonjson_content() -> None:
    """Content plain text -> handled."""
    plain_text = "This is plain text, not JSON."
    response = {
        "message": {"content": plain_text},
        "eval_count": 0,
        "done_reason": "stop",
    }

    content, tokens_used, finish_reason = OllamaClient._parse_chat_response(response)

    assert content == plain_text
    assert tokens_used == 0
    assert finish_reason == "stop"


def test_ollama_normalize_plain_string() -> None:
    """Plain string response -> normalized to dict."""
    text = "Just a string"
    normalized = OllamaClient._normalize_chat_response(text)

    assert normalized["message"]["content"] == text
    assert normalized["eval_count"] == 0
    assert normalized["done_reason"] == "stop"


def test_ollama_normalize_model_dump_pydantic_like() -> None:
    """Pydantic-like object with model_dump() -> normalized."""
    response_dict = {
        "message": {"content": "from model_dump"},
        "eval_count": 7,
        "done_reason": "stop",
    }

    class PydanticLike:
        def model_dump(self) -> dict:
            return response_dict

    normalized = OllamaClient._normalize_chat_response(PydanticLike())
    content, tokens_used, _ = OllamaClient._parse_chat_response(normalized)

    assert content == "from model_dump"
    assert tokens_used == 7


def test_ollama_normalize_missing_message_raises() -> None:
    """Object without message/content -> OllamaResponseError with type name."""
    bad_response = SimpleNamespace(foo="bar")

    with pytest.raises(OllamaResponseError, match="missing message/content.*SimpleNamespace"):
        OllamaClient._normalize_chat_response(bad_response)


class FakeAsyncClientChatResponse:
    """Async client that returns ChatResponse-like object instead of dict."""

    def __init__(self, host: str | None = None) -> None:  # noqa: ARG002
        pass

    async def chat(self, *, model, messages, options, stream=False):  # noqa: ANN001, ARG002
        return FakeChatResponse(
            content='{"task_class":"windows","reason":"test"}',
            eval_count=12,
            done_reason="stop",
        )


@pytest.mark.asyncio
async def test_generate_accepts_chatresponse_object(monkeypatch: pytest.MonkeyPatch) -> None:
    """Full generate flow works when client returns ChatResponse object (not dict)."""

    def _settings() -> SimpleNamespace:
        config = LLMConfig.model_validate(
            {
                "provider": "ollama",
                "model_name": "aria-brain",
                "ollama": {
                    "base_url": "http://localhost:11434",
                    "models": {"brain": "aria-brain"},
                },
            },
        )
        return SimpleNamespace(llm=config)

    class FakeBreaker:
        def allow_request(self) -> bool:
            return True

        def record_success(self) -> None:
            pass

        def record_failure(self) -> None:
            pass

    monkeypatch.setattr(
        "aria.core.llm.ollama.AsyncClient",
        lambda host, **kwargs: FakeAsyncClientChatResponse(host),
    )
    monkeypatch.setattr("aria.core.llm.ollama.get_settings", _settings)
    monkeypatch.setattr("aria.core.llm.ollama.get_circuit_breaker", lambda _: FakeBreaker())

    client = OllamaClient()
    response = await client.generate(
        [Message(role="user", content="test")],
        role=ModelRole.BRAIN,
        retries=0,
    )

    assert response.content == '{"task_class":"windows","reason":"test"}'
    assert response.tokens_used == 12
