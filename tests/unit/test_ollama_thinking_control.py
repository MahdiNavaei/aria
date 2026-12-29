"""Ollama thinking control must be explicit, not leaked as sampling options."""

import json
from types import SimpleNamespace

import httpx
import pytest

from aria.config.llm import LLMConfig
from aria.core.llm.base import Message
from aria.core.llm.ollama import OllamaClient, OllamaConfigError, OllamaResponseError


class FakeSDK:
    def __init__(self):
        self.payload = None

    async def chat(self, **payload):
        self.payload = payload
        return {"message": {"content": "valid answer"}, "done_reason": "stop"}


def _settings():
    return SimpleNamespace(llm=LLMConfig.model_validate({
        "ollama": {"base_url": "http://127.0.0.1:11434", "model_options": {"brain": {"think": False}}},
    }))


@pytest.mark.parametrize("reason", ["length", "stop"])
def test_empty_final_content_is_failure(reason):
    with pytest.raises(OllamaResponseError, match="no final content"):
        OllamaClient._parse_chat_response({
            "message": {"content": "  ", "thinking": "not a final answer"}, "done_reason": reason,
        })


def test_thinking_options_keep_false_and_reject_invalid_values():
    assert OllamaClient._chat_options({"think": False, "num_predict": 20}) == ({"num_predict": 20}, {"think": False})
    assert OllamaClient._chat_options({"think": True}) == ({}, {"think": True})
    assert OllamaClient._chat_options({"think": None}) == ({}, {})
    with pytest.raises(OllamaConfigError):
        OllamaClient._chat_options({"think": "invalid"})


@pytest.mark.asyncio
async def test_sdk_and_http_forward_thinking_control(monkeypatch):
    sdk = FakeSDK()
    monkeypatch.setattr("aria.core.llm.ollama.AsyncClient", lambda **kwargs: sdk)
    monkeypatch.setattr("aria.core.llm.ollama.get_settings", _settings)
    client = OllamaClient()
    seen = []

    async def handle(request):
        seen.append(json.loads(request.content))
        return httpx.Response(200, json={"message": {"content": "answer"}, "done_reason": "stop"})

    await client._http_client.aclose()
    client._http_client = httpx.AsyncClient(base_url="http://127.0.0.1:11434", transport=httpx.MockTransport(handle))
    try:
        opts = {"think": False, "num_predict": 20}
        await client._chat_sdk(model="qwen3:4b", ollama_messages=[], options=opts)
        assert sdk.payload["think"] is False
        assert sdk.payload["options"] == {"num_predict": 20}
        await client._chat_http(model="qwen3:4b", ollama_messages=[], options=opts)
        assert seen[-1]["think"] is False
        assert seen[-1]["options"] == {"num_predict": 20}
        assert opts["think"] is False  # no caller/config mutation
    finally:
        await client.aclose()


@pytest.mark.asyncio
async def test_stream_thinking_only_is_failure_and_explicit_false_forwarded(monkeypatch):
    monkeypatch.setattr("aria.core.llm.ollama.AsyncClient", lambda **kwargs: FakeSDK())
    monkeypatch.setattr("aria.core.llm.ollama.get_settings", _settings)
    client = OllamaClient()
    seen = []

    async def handle(request):
        seen.append(json.loads(request.content))
        return httpx.Response(200, content=b'{"message":{"thinking":"fixture","content":""}}\n{"done":true,"done_reason":"length"}\n')

    await client._http_client.aclose()
    client._http_client = httpx.AsyncClient(base_url="http://127.0.0.1:11434", transport=httpx.MockTransport(handle))
    try:
        with pytest.raises(OllamaResponseError, match="no final content"):
            _ = [token async for token in client.generate_stream([Message(role="user", content="test")], think=False)]
        assert seen[-1]["think"] is False
        assert "think" not in seen[-1]["options"]
    finally:
        await client.aclose()


def test_json_grammar_is_chat_control_not_sampling_option():
    sampling, controls = OllamaClient._chat_options({"think": False, "format": "json", "num_predict": 20})
    assert sampling == {"num_predict": 20}
    assert controls == {"think": False, "format": "json"}
    with pytest.raises(OllamaConfigError):
        OllamaClient._chat_options({"format": "invalid"})


def test_scoped_cache_keys_separate_structured_and_thinking_requests():
    from aria.core.llm.base import ModelRole
    from aria.core.llm.response_cache import _cache_key
    base = {"tenant_id": "qa", "user_id": "user", "role": ModelRole.BRAIN, "messages": []}
    first = _cache_key(**base, kwargs={"format": "json", "think": False})
    second = _cache_key(**base, kwargs={"format": "json", "think": True})
    third = _cache_key(**base, kwargs={"think": False})
    assert len({first, second, third}) == 3


@pytest.mark.asyncio
@pytest.mark.parametrize("reply, reason", [("incomplete", "length"), ("not JSON", "stop"), ("[]", "stop")])
async def test_structured_invalid_response_cannot_record_success(monkeypatch, reply, reason):
    class BadSDK(FakeSDK):
        async def chat(self, **payload):
            return {"message": {"content": reply}, "done_reason": reason}

    class Breaker:
        succeeded = False
        def allow_request(self):
            return True
        def record_success(self):
            self.succeeded = True
        def record_failure(self):
            pass

    breaker = Breaker()
    monkeypatch.setattr("aria.core.llm.ollama.AsyncClient", lambda **kwargs: BadSDK())
    monkeypatch.setattr("aria.core.llm.ollama.get_settings", _settings)
    monkeypatch.setattr("aria.core.llm.ollama.get_circuit_breaker", lambda _: breaker)
    client = OllamaClient()
    try:
        with pytest.raises(OllamaResponseError):
            await client.generate([Message(role="user", content="test")], model="qa", retries=0, format="json")
        assert not breaker.succeeded
    finally:
        await client.aclose()
