from __future__ import annotations

import io
import json
import urllib.error
import urllib.request
from types import SimpleNamespace

import pytest

from aria.config.llm import LLMConfig
from aria.core.resilience.checks import check_kafka, check_ollama
from aria.core.resilience.health import HealthStatus


class FakeHTTPResponse:
    def __init__(self, payload: dict, status: int = 200) -> None:
        self._payload = payload
        self.status = status

    def read(self) -> bytes:
        return json.dumps(self._payload).encode("utf-8")

    def __enter__(self) -> FakeHTTPResponse:
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:  # noqa: ANN001
        return False


def _settings() -> SimpleNamespace:
    cfg = LLMConfig.model_validate(
        {
            "provider": "ollama",
            "model_name": "aria-brain",
            "ollama": {
                "base_url": "http://localhost:11434",
                "models": {
                    "brain": "aria-brain",
                    "eye": "aria-eye",
                    "coder": "aria-coder",
                },
            },
        },
    )
    return SimpleNamespace(llm=cfg)


def _fake_urlopen_factory(*, tags: list[str], broken_models: set[str] | None = None):
    broken_models = broken_models or set()

    def _fake_urlopen(req, timeout=0):  # noqa: ANN001, ARG001
        request = req
        url = request if isinstance(request, str) else request.full_url

        if url.endswith("/api/tags"):
            return FakeHTTPResponse({"models": [{"model": model} for model in tags]})

        if url.endswith("/api/chat"):
            assert isinstance(request, urllib.request.Request)
            payload = json.loads(request.data.decode("utf-8"))
            model = payload["model"]
            if model in broken_models:
                raise urllib.error.HTTPError(
                    url=url,
                    code=500,
                    msg="model failed",
                    hdrs=None,
                    fp=io.BytesIO(b'{"error":"model failed"}'),
                )
            return FakeHTTPResponse({"message": {"content": "OK"}, "eval_count": 1})

        raise RuntimeError(f"unexpected URL: {url}")

    return _fake_urlopen


@pytest.mark.asyncio
async def test_check_ollama_reports_healthy_when_models_present(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("aria.core.resilience.checks._OLLAMA_PROBE_CACHE", None)
    monkeypatch.setattr("aria.core.resilience.checks._OLLAMA_PROBE_CACHE_TS", 0.0)
    monkeypatch.setattr("aria.core.resilience.checks.get_settings", _settings)
    monkeypatch.setattr(
        "aria.core.resilience.checks.urllib.request.urlopen",
        _fake_urlopen_factory(tags=["aria-brain:latest", "aria-eye:latest", "aria-coder:latest"]),
    )

    result = await check_ollama()

    assert result.status == HealthStatus.HEALTHY
    assert result.details is not None
    assert result.details["missing_models"] == []
    assert result.details["probe_results"]["aria-brain"] == "healthy"
    assert result.details["probe_results"]["aria-eye"] == "healthy"


@pytest.mark.asyncio
async def test_check_ollama_reports_unhealthy_when_eye_probe_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("aria.core.resilience.checks._OLLAMA_PROBE_CACHE", None)
    monkeypatch.setattr("aria.core.resilience.checks._OLLAMA_PROBE_CACHE_TS", 0.0)
    monkeypatch.setattr("aria.core.resilience.checks.get_settings", _settings)
    monkeypatch.setattr(
        "aria.core.resilience.checks.urllib.request.urlopen",
        _fake_urlopen_factory(
            tags=["aria-brain:latest", "aria-eye:latest", "aria-coder:latest"],
            broken_models={"aria-eye"},
        ),
    )

    result = await check_ollama()

    assert result.status == HealthStatus.UNHEALTHY
    assert result.details is not None
    assert result.details["probe_results"]["aria-eye"] == "unhealthy"
    assert "aria-eye" in result.details["probe_errors"]


@pytest.mark.asyncio
async def test_check_kafka_allows_bootstrap_without_port(monkeypatch: pytest.MonkeyPatch) -> None:
    class _Sock:
        def close(self) -> None:
            return

    monkeypatch.setattr(
        "aria.config.get_settings",
        lambda: SimpleNamespace(kafka=SimpleNamespace(bootstrap_servers="localhost")),
    )
    monkeypatch.setattr(
        "socket.create_connection",
        lambda *args, **kwargs: _Sock(),  # noqa: ARG005, ANN002, ANN003
    )

    result = await check_kafka()
    assert result.status == HealthStatus.HEALTHY
    assert result.details is not None
    assert result.details["bootstrap_servers"] == "localhost"
