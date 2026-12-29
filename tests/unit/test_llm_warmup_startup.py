from __future__ import annotations

from types import SimpleNamespace

import pytest

from aria.config.llm import LLMConfig
from aria.core.llm import warmup as warmup_module


def _settings_for_warmup() -> SimpleNamespace:
    config = LLMConfig.model_validate(
        {
            "provider": "ollama",
            "model_name": "aria-brain",
            "ollama": {
                "base_url": "http://localhost:11434",
                "models": {
                    "brain": "aria-brain",
                    "brain_persian_reasoning": "aria-brain-persian",
                    "brain_persian": "aria-persian-chat",
                    "coder": "aria-coder",
                    "eye": "aria-eye",
                },
                "fallbacks": {
                    "brain": ["qwen3:8b"],
                    "eye": ["qwen3-vl:4b"],
                },
                "resource_guard": {
                    "enabled": True,
                    "max_concurrent_requests": 1,
                    "cpu_max_percent": 70.0,
                    "gpu_max_percent": 70.0,
                },
                "startup_warmup": {
                    "enabled": True,
                    "run_on_startup": True,
                    "block_startup": False,
                    "include_embedding": False,
                    "include_stt": False,
                    "include_fallback_models": False,
                    "max_models_per_run": 4,
                    "per_model_timeout_seconds": 30,
                    "inter_model_delay_seconds": 0.0,
                    "retry_count": 1,
                    "use_resource_guard": True,
                    "request_keep_alive": "45m",
                    "skip_environments": ["test"],
                },
            },
        },
    )
    return SimpleNamespace(env="development", llm=config)


def test_resolve_warmup_models_order_and_limit() -> None:
    settings = _settings_for_warmup()
    models = warmup_module.resolve_warmup_models(settings.llm)
    assert models == [
        "aria-brain",
        "aria-brain-persian",
        "aria-persian-chat",
        "aria-coder",
    ]


def test_should_run_startup_warmup_respects_env_and_skip(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = _settings_for_warmup()
    monkeypatch.setattr(warmup_module, "get_settings", lambda: settings)
    monkeypatch.setenv("PYTEST_CURRENT_TEST", "")
    assert warmup_module.should_run_startup_warmup(env_name="development") is True
    assert warmup_module.should_run_startup_warmup(env_name="test") is False


@pytest.mark.asyncio
async def test_warmup_model_sends_keep_alive(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: list[dict[str, object]] = []

    class _FakeResponse:
        status_code = 200

    class _FakeHttpClient:
        def __init__(self, *, timeout: float) -> None:
            self.timeout = timeout

        async def __aenter__(self) -> "_FakeHttpClient":
            return self

        async def __aexit__(self, exc_type, exc, tb) -> bool:  # noqa: ANN001
            return False

        async def post(self, endpoint: str, json: dict[str, object]) -> _FakeResponse:
            captured.append({"endpoint": endpoint, "json": json})
            return _FakeResponse()

    monkeypatch.setattr(
        warmup_module.httpx,
        "AsyncClient",
        lambda timeout: _FakeHttpClient(timeout=timeout),
    )

    ok = await warmup_module.warmup_model(
        "aria-brain",
        base_url="http://localhost:11434",
        keep_alive="45m",
        timeout=5.0,
    )
    assert ok is True
    assert captured
    payload = captured[0]["json"]
    assert isinstance(payload, dict)
    assert payload.get("keep_alive") == "45m"


@pytest.mark.asyncio
async def test_warmup_all_models_uses_resource_guard(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = _settings_for_warmup()
    monkeypatch.setattr(warmup_module, "get_settings", lambda: settings)

    guard_calls: list[tuple[str, str]] = []
    model_calls: list[tuple[str, str | int | None, int]] = []

    class _FakeGuard:
        enabled = True

        def __init__(self, _config) -> None:  # noqa: ANN001
            pass

        async def wait_for_capacity(self, *, role: str, model: str) -> None:
            guard_calls.append((role, model))

    async def _fake_warmup_model(
        model: str,
        timeout: float = 120.0,
        *,
        base_url: str | None = None,
        keep_alive: str | int | None = None,
        retries: int = 0,
    ) -> bool:
        _ = (timeout, base_url)
        model_calls.append((model, keep_alive, retries))
        return True

    monkeypatch.setattr(warmup_module, "LocalInferenceResourceGuard", _FakeGuard)
    monkeypatch.setattr(warmup_module, "warmup_model", _fake_warmup_model)

    result = await warmup_module.warmup_all_models(
        ["aria-brain", "aria-eye"],
        include_embedding=False,
        include_stt=False,
    )

    assert result == {"aria-brain": True, "aria-eye": True}
    assert guard_calls == [("warmup", "aria-brain"), ("warmup", "aria-eye")]
    assert model_calls == [("aria-brain", "45m", 1), ("aria-eye", "45m", 1)]


@pytest.mark.asyncio
async def test_warmup_all_models_skips_when_guard_blocks(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = _settings_for_warmup()
    monkeypatch.setattr(warmup_module, "get_settings", lambda: settings)

    class _BlockingGuard:
        enabled = True

        def __init__(self, _config) -> None:  # noqa: ANN001
            pass

        async def wait_for_capacity(self, *, role: str, model: str) -> None:  # noqa: ARG002
            msg = "resource_guard_threshold_exceeded"
            raise warmup_module.ResourceGuardError(msg)

    async def _must_not_run(  # noqa: ARG001
        model: str,
        timeout: float = 120.0,
        *,
        base_url: str | None = None,
        keep_alive: str | int | None = None,
        retries: int = 0,
    ) -> bool:
        msg = "warmup_model should not be called when guard blocks"
        raise AssertionError(msg)

    monkeypatch.setattr(warmup_module, "LocalInferenceResourceGuard", _BlockingGuard)
    monkeypatch.setattr(warmup_module, "warmup_model", _must_not_run)

    result = await warmup_module.warmup_all_models(
        ["aria-brain"],
        include_embedding=False,
        include_stt=False,
    )
    assert result == {"aria-brain": False}


@pytest.mark.asyncio
async def test_warmup_all_models_preloads_semantic_mem0_with_embedding(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = _settings_for_warmup()
    monkeypatch.setattr(warmup_module, "get_settings", lambda: settings)

    model_calls: list[str] = []
    embedding_calls = 0
    semantic_calls = 0

    async def _fake_warmup_model(  # noqa: ARG001
        model: str,
        timeout: float = 120.0,
        *,
        base_url: str | None = None,
        keep_alive: str | int | None = None,
        retries: int = 0,
    ) -> bool:
        _ = (timeout, base_url, keep_alive, retries)
        model_calls.append(model)
        return True

    def _fake_embedding() -> bool:
        nonlocal embedding_calls
        embedding_calls += 1
        return True

    def _fake_semantic() -> bool:
        nonlocal semantic_calls
        semantic_calls += 1
        return True

    monkeypatch.setattr(warmup_module, "warmup_model", _fake_warmup_model)
    monkeypatch.setattr(warmup_module, "warmup_embedding_model", _fake_embedding)
    monkeypatch.setattr(warmup_module, "warmup_semantic_mem0", _fake_semantic)

    result = await warmup_module.warmup_all_models(
        ["aria-brain"],
        include_embedding=True,
        include_semantic_mem0=True,
        include_stt=False,
        use_resource_guard=False,
    )

    assert result["aria-brain"] is True
    assert result["tooka-sbert"] is True
    assert result["mem0-semantic"] is True
    assert model_calls == ["aria-brain"]
    assert embedding_calls == 1
    assert semantic_calls == 1


def test_warmup_embedding_model_skips_if_semantic_mem0_already_initialized(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "aria.core.memory.semantic.is_semantic_mem0_client_initialized",
        lambda: True,
    )

    def _fail_get_embedder():  # noqa: D401
        raise AssertionError("get_embedder should not be called when semantic mem0 is already initialized")

    monkeypatch.setattr("aria.core.memory.get_embedder", _fail_get_embedder)

    assert warmup_module.warmup_embedding_model() is True
