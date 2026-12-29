from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from types import SimpleNamespace

import httpx
import pytest

from aria.config.llm import LLMConfig
from aria.core.resilience import checks
from aria.core.resilience.checks import check_kafka, check_ollama, check_qdrant
from aria.core.resilience.health import HealthStatus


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

    def _fake_urlopen(url, *, timeout=0, body=None):  # noqa: ANN001, ARG001
        if url.endswith("/api/tags"):
            return 200, json.dumps({"models": [{"model": model} for model in tags]}).encode()

        if url.endswith("/api/chat"):
            model = body["model"]
            if model in broken_models:
                request = httpx.Request("POST", url)
                response = httpx.Response(500, request=request)
                raise httpx.HTTPStatusError("model failed", request=request, response=response)
            return 200, b'{"message":{"content":"OK"},"eval_count":1}'

        raise RuntimeError(f"unexpected URL: {url}")

    return _fake_urlopen


@pytest.mark.asyncio
async def test_check_ollama_reports_healthy_when_models_present(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("aria.core.resilience.checks._OLLAMA_PROBE_CACHE", None)
    monkeypatch.setattr("aria.core.resilience.checks._OLLAMA_PROBE_CACHE_TS", 0.0)
    monkeypatch.setattr("aria.core.resilience.checks.get_settings", _settings)
    monkeypatch.setattr(
        "aria.core.resilience.checks._probe_http",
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
        "aria.core.resilience.checks._probe_http",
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


@pytest.mark.parametrize("base", [
    "file:///etc/passwd", "ftp://localhost", "http://user:secret@localhost",
    "http://localhost?token=secret", "http://localhost/#fragment",
    "http://localhost\\evil", "http://localhost:0", "http://localhost:99999",
    "http://localhost\n", "http:///missing-host", "http://local%40host",
])
@pytest.mark.asyncio
async def test_invalid_ollama_endpoint_fails_before_network(base, monkeypatch):
    cfg = _settings()
    cfg.llm.ollama.base_url = base
    monkeypatch.setattr(checks, "get_settings", lambda: cfg)

    def unexpected(*args, **kwargs):
        pytest.fail("invalid endpoint reached network")

    monkeypatch.setattr(checks, "_probe_http", unexpected)
    result = await check_ollama()
    assert result.status == HealthStatus.UNHEALTHY
    assert result.error == "Invalid service health endpoint"


@pytest.mark.parametrize("host", ["x@y", "127.0.0.1/path", "example.com?x=1", "localhost:42", "host#fragment"])
@pytest.mark.asyncio
async def test_invalid_qdrant_host_fails_before_network(host, monkeypatch):
    config = SimpleNamespace(host=host, port=6333)
    settings = SimpleNamespace(memory=SimpleNamespace(mem0=SimpleNamespace(
        vector_store=SimpleNamespace(config=config))))
    monkeypatch.setattr(checks, "get_settings", lambda: settings)
    monkeypatch.setattr(checks, "_probe_http", lambda *a, **k: pytest.fail("network"))
    assert (await check_qdrant()).status == HealthStatus.UNHEALTHY


def test_endpoint_validation_preserves_configured_prefix_and_ipv6():
    assert checks._validate_service_base_url("https://my-service.example/ollama/") == "https://my-service.example/ollama"
    assert checks._qdrant_base_url("::1", 6333) == "http://[::1]:6333"
    assert checks._qdrant_base_url("localhost", 6333) == "http://localhost:6333"


@pytest.fixture
def local_probe_server():
    seen = []
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append(self.path)
            if self.path == "/redirect":
                self.send_response(302)
                self.send_header("Location", "/sink")
                self.end_headers()
                return
            self.send_response(200)
            self.end_headers()
            if self.path == "/huge":
                self.wfile.write(b"x" * (checks._MAX_HEALTH_RESPONSE_BYTES + 1))
            else:
                self.wfile.write(b"ok")

        def log_message(self, fmt, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    worker = Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}", seen
    finally:
        server.shutdown()
        server.server_close()
        worker.join(timeout=3)


def test_actual_loopback_probes_do_not_follow_redirect_or_use_environment_proxy(local_probe_server, monkeypatch):
    url, seen = local_probe_server
    monkeypatch.setenv("HTTP_PROXY", "http://127.0.0.1:1")
    monkeypatch.setenv("NO_PROXY", "")
    assert checks._probe_http(url + "/readyz", timeout=2) == (200, b"ok")
    with pytest.raises(httpx.HTTPStatusError):
        checks._probe_http(url + "/redirect", timeout=2)
    assert seen == ["/readyz", "/redirect"]  # no redirect destination visited


def test_actual_loopback_probe_limits_response(local_probe_server):
    url, _ = local_probe_server
    with pytest.raises(ValueError, match="size limit"):
        checks._probe_http(url + "/huge", timeout=2)


@pytest.mark.asyncio
async def test_ollama_cache_is_not_reused_for_another_endpoint(monkeypatch):
    cfg = _settings()
    monkeypatch.setattr(checks, "get_settings", lambda: cfg)
    monkeypatch.setattr(checks, "_OLLAMA_PROBE_CACHE_FAST", None)
    calls = []
    def probe(url, **kwargs):
        calls.append(url)
        return 200, b'{"models":[{"model":"aria-brain"},{"model":"aria-eye"},{"model":"aria-coder"}]}'
    monkeypatch.setattr(checks, "_probe_http", probe)
    await check_ollama(fast=True)
    await check_ollama(fast=True)
    cfg.llm.ollama.base_url = "http://localhost:11435"
    await check_ollama(fast=True)
    assert calls == ["http://localhost:11434/api/tags", "http://localhost:11435/api/tags"]
