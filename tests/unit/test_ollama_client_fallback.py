from __future__ import annotations

import asyncio
from types import SimpleNamespace

import httpx
import pytest

from aria.config.llm import LLMConfig
from aria.core.llm.base import Message, ModelRole
from aria.core.llm.ollama import OllamaClient, OllamaConfigError, OllamaTransientError


class FakeBreaker:
    def allow_request(self) -> bool:
        return True

    def record_success(self) -> None:
        return None

    def record_failure(self) -> None:
        return None


class FakeAsyncClient:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    async def chat(self, *, model, messages, options, stream=False):  # noqa: ANN001
        self.calls.append(
            {
                "model": model,
                "messages": messages,
                "options": options,
                "stream": stream,
            },
        )
        if model == "aria-eye":
            msg = "primary eye model failed"
            raise RuntimeError(msg)
        return {
            "message": {"content": "ok"},
            "eval_count": 4,
            "done_reason": "stop",
        }


class _AlwaysFailAsyncClient:
    async def chat(self, *, model, messages, options, stream=False):  # noqa: ANN001, ARG002
        _ = (model, messages, options, stream)
        msg = "failed to connect to ollama"
        raise RuntimeError(msg)


class _HangingAsyncClient:
    def __init__(self) -> None:
        self.calls = 0

    async def chat(self, *, model, messages, options, stream=False):  # noqa: ANN001, ARG002
        _ = (model, messages, options, stream)
        self.calls += 1
        await asyncio.sleep(3600)
        return {"message": {"content": "late"}}


def _settings_for_tests() -> SimpleNamespace:
    config = LLMConfig.model_validate(
        {
            "provider": "ollama",
            "model_name": "aria-brain",
            "ollama": {
                "base_url": "http://localhost:11434",
                "models": {
                    "brain": "aria-brain",
                    "coder": "aria-coder",
                    "eye": "aria-eye",
                },
                "options": {
                    "temperature": 0.4,
                    "num_predict": 1000,
                    "top_p": 0.9,
                    "top_k": 40,
                },
                "model_options": {
                    "eye": {
                        "temperature": 0.05,
                        "num_predict": 800,
                        "num_ctx": 4096,
                        "top_k": 30,
                    },
                },
                "fallbacks": {
                    "eye": ["qwen2.5vl:3b"],
                },
            },
        },
    )
    return SimpleNamespace(llm=config)


@pytest.mark.asyncio
async def test_generate_uses_role_fallback_on_primary_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_client = FakeAsyncClient()

    monkeypatch.setattr("aria.core.llm.ollama.AsyncClient", lambda host, **kwargs: fake_client)
    monkeypatch.setattr("aria.core.llm.ollama.get_settings", _settings_for_tests)
    monkeypatch.setattr("aria.core.llm.ollama.get_circuit_breaker", lambda _: FakeBreaker())

    client = OllamaClient()
    response = await client.generate(
        [Message(role="user", content="test")],
        role=ModelRole.EYE,
        retries=0,
    )

    assert response.model == "qwen2.5vl:3b"
    assert response.metadata["fallback_used"] is True
    assert response.metadata["fallback_from"] == "aria-eye"
    assert fake_client.calls[0]["model"] == "aria-eye"
    assert fake_client.calls[1]["model"] == "qwen2.5vl:3b"


@pytest.mark.asyncio
async def test_generate_applies_extended_model_options(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_client = FakeAsyncClient()

    monkeypatch.setattr("aria.core.llm.ollama.AsyncClient", lambda host, **kwargs: fake_client)
    monkeypatch.setattr("aria.core.llm.ollama.get_settings", _settings_for_tests)
    monkeypatch.setattr("aria.core.llm.ollama.get_circuit_breaker", lambda _: FakeBreaker())

    client = OllamaClient()
    await client.generate(
        [Message(role="user", content="test")],
        role=ModelRole.EYE,
        retries=0,
    )

    options = fake_client.calls[0]["options"]
    assert options["num_ctx"] == 4096
    assert options["top_k"] == 30
    # Per-role override should be applied.
    assert options["temperature"] == 0.05
    assert options["num_predict"] == 800


def test_init_rejects_http_scheme_on_https_port(monkeypatch: pytest.MonkeyPatch) -> None:
    def _bad_settings() -> SimpleNamespace:
        config = LLMConfig.model_validate(
            {
                "provider": "ollama",
                "model_name": "aria-brain",
                "ollama": {
                    "base_url": "http://localhost:443",
                    "models": {"brain": "aria-brain"},
                },
            },
        )
        return SimpleNamespace(llm=config)

    monkeypatch.setattr("aria.core.llm.ollama.get_settings", _bad_settings)

    with pytest.raises(OllamaConfigError, match="HTTP scheme with HTTPS port"):
        OllamaClient()


@pytest.mark.asyncio
async def test_generate_retries_on_empty_http_body_then_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {"http": 0}

    async def _noop_sleep(_seconds: float) -> None:
        return None

    async def _empty_body(*_args, **_kwargs):  # noqa: ANN002, ANN003
        calls["http"] += 1
        raise OllamaTransientError("Ollama chat returned empty body")

    monkeypatch.setattr("aria.core.llm.ollama.AsyncClient", lambda host, **kwargs: _AlwaysFailAsyncClient())  # noqa: ARG005
    monkeypatch.setattr("aria.core.llm.ollama.get_settings", _settings_for_tests)
    monkeypatch.setattr("aria.core.llm.ollama.get_circuit_breaker", lambda _: FakeBreaker())
    monkeypatch.setattr("aria.core.llm.ollama.asyncio.sleep", _noop_sleep)

    client = OllamaClient()
    monkeypatch.setattr(client, "_chat_http", _empty_body)

    with pytest.raises(OllamaTransientError, match="empty body"):
        await client.generate(
            [Message(role="user", content="test")],
            role=ModelRole.BRAIN,
            retries=8,
        )
    assert calls["http"] == 3


@pytest.mark.asyncio
async def test_generate_retries_on_503_then_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {"http": 0}

    async def _noop_sleep(_seconds: float) -> None:
        return None

    async def _service_unavailable(*_args, **_kwargs):  # noqa: ANN002, ANN003
        calls["http"] += 1
        raise OllamaTransientError("Ollama chat HTTP 503")

    monkeypatch.setattr("aria.core.llm.ollama.AsyncClient", lambda host, **kwargs: _AlwaysFailAsyncClient())  # noqa: ARG005
    monkeypatch.setattr("aria.core.llm.ollama.get_settings", _settings_for_tests)
    monkeypatch.setattr("aria.core.llm.ollama.get_circuit_breaker", lambda _: FakeBreaker())
    monkeypatch.setattr("aria.core.llm.ollama.asyncio.sleep", _noop_sleep)

    client = OllamaClient()
    monkeypatch.setattr(client, "_chat_http", _service_unavailable)

    with pytest.raises(OllamaTransientError, match="503"):
        await client.generate(
            [Message(role="user", content="test")],
            role=ModelRole.BRAIN,
            retries=4,
        )
    assert calls["http"] == 3


@pytest.mark.asyncio
async def test_generate_uses_endpoint_scoped_breaker(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_client = FakeAsyncClient()
    captured_names: list[str] = []

    def _capture_breaker(name: str) -> FakeBreaker:
        captured_names.append(name)
        return FakeBreaker()

    monkeypatch.setattr("aria.core.llm.ollama.AsyncClient", lambda host, **kwargs: fake_client)  # noqa: ARG005
    monkeypatch.setattr("aria.core.llm.ollama.get_settings", _settings_for_tests)
    monkeypatch.setattr("aria.core.llm.ollama.get_circuit_breaker", _capture_breaker)

    client = OllamaClient()
    await client.generate([Message(role="user", content="test")], role=ModelRole.BRAIN)
    assert captured_names
    assert captured_names[0].startswith("ollama:http://localhost:11434")


@pytest.mark.asyncio
async def test_generate_times_out_and_raises_transient(monkeypatch: pytest.MonkeyPatch) -> None:
    hanging_client = _HangingAsyncClient()

    async def _timeout_http(*_args, **_kwargs):  # noqa: ANN002, ANN003
        raise OllamaTransientError("Ollama chat timeout fallback")

    monkeypatch.setattr("aria.core.llm.ollama.AsyncClient", lambda host, **kwargs: hanging_client)  # noqa: ARG005
    monkeypatch.setattr("aria.core.llm.ollama.get_settings", _settings_for_tests)
    monkeypatch.setattr("aria.core.llm.ollama.get_circuit_breaker", lambda _: FakeBreaker())

    client = OllamaClient()
    client._request_timeout_seconds = 0.01
    monkeypatch.setattr(client, "_chat_http", _timeout_http)

    with pytest.raises(OllamaTransientError, match="timeout"):
        await client.generate(
            [Message(role="user", content="test")],
            role=ModelRole.BRAIN,
            retries=0,
        )

    assert hanging_client.calls == 1


def test_retryable_exception_detects_resource_limited_500() -> None:
    exc = RuntimeError(
        "model runner has unexpectedly stopped, resource limitations (status code: 500)",
    )
    assert OllamaClient._is_retryable_exception(exc) is True


@pytest.mark.asyncio
async def test_http_fallback_payload_includes_keep_alive(monkeypatch: pytest.MonkeyPatch) -> None:
    class _FallbackResponse:
        status_code = 200
        content = b'{"message":{"content":"ok"}}'

        @staticmethod
        def json() -> dict[str, object]:
            return {
                "message": {"content": "ok"},
                "eval_count": 1,
                "done_reason": "stop",
            }

    class _CaptureHttpClient:
        def __init__(self) -> None:
            self.base_url = httpx.URL("http://localhost:11434")
            self.payloads: list[dict[str, object]] = []

        async def post(self, _path: str, json: dict[str, object]) -> _FallbackResponse:
            self.payloads.append(json)
            return _FallbackResponse()

    monkeypatch.setattr("aria.core.llm.ollama.AsyncClient", lambda host, **kwargs: _AlwaysFailAsyncClient())  # noqa: ARG005
    monkeypatch.setattr("aria.core.llm.ollama.get_settings", _settings_for_tests)
    monkeypatch.setattr("aria.core.llm.ollama.get_circuit_breaker", lambda _: FakeBreaker())

    client = OllamaClient()
    capture_client = _CaptureHttpClient()
    client._http_client = capture_client

    response = await client.generate(
        [Message(role="user", content="test")],
        role=ModelRole.BRAIN,
        retries=0,
    )

    assert response.content == "ok"
    assert capture_client.payloads
    assert capture_client.payloads[0].get("keep_alive") == "45m"


@pytest.mark.asyncio
async def test_configured_ollama_sdk_does_not_inherit_http_proxy(monkeypatch):
    captured = {}

    def create_client(**kwargs):
        captured.update(kwargs)
        return FakeAsyncClient()

    monkeypatch.setattr("aria.core.llm.ollama.AsyncClient", create_client)
    monkeypatch.setattr("aria.core.llm.ollama.get_settings", _settings_for_tests)
    client = OllamaClient()
    try:
        assert captured == {"host": "http://localhost:11434", "trust_env": False}
        assert client._http_client.trust_env is False
    finally:
        await client._http_client.aclose()
