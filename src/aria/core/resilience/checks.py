"""Built-in health checks."""

from __future__ import annotations

import asyncio
import ipaddress
import json
import re
import shutil
import time
import tracemalloc
from datetime import UTC, datetime
from urllib.parse import urlsplit, urlunsplit

import httpx

from aria.config import get_settings
from aria.core.resilience.health import (
    ComponentType,
    HealthCheckResult,
    HealthStatus,
)

_OLLAMA_PROBE_CACHE: HealthCheckResult | None = None
_OLLAMA_PROBE_CACHE_TS: float = 0.0
_OLLAMA_PROBE_TTL_SECONDS = 45.0
_OLLAMA_PROBE_CACHE_FAST: HealthCheckResult | None = None
_OLLAMA_PROBE_CACHE_FAST_TS: float = 0.0
_OLLAMA_PROBE_FAST_TTL_SECONDS = 15.0
_OLLAMA_PROBE_CACHE_KEY: tuple[str, str] | None = None
_OLLAMA_PROBE_CACHE_FAST_KEY: tuple[str, str] | None = None
_MAX_HEALTH_RESPONSE_BYTES = 1024 * 1024


def _validate_service_base_url(value: str) -> str:
    """Only direct HTTP(S) requests to an operator-configured endpoint."""
    if not isinstance(value, str) or any(ord(char) <= 32 or ord(char) == 127 for char in value):
        raise ValueError("Invalid service health endpoint")
    try:
        parts = urlsplit(value)
        if (
            parts.scheme not in {"http", "https"} or not parts.hostname
            or parts.username is not None or parts.password is not None
            or parts.query or parts.fragment or "\\" in value
            or "%" in parts.netloc or "?" in value or "#" in value
            or (parts.port is not None and not 1 <= parts.port <= 65535)
        ):
            raise ValueError("Invalid service health endpoint")
        return urlunsplit((parts.scheme, parts.netloc, parts.path.rstrip("/"), "", ""))
    except ValueError:
        raise ValueError("Invalid service health endpoint") from None


def _qdrant_base_url(host: str, port: int) -> str:
    if not isinstance(host, str) or not 1 <= port <= 65535:
        raise ValueError("Invalid Qdrant health endpoint")
    try:
        address = ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        if not re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9.-]*[a-zA-Z0-9])?\.?", host):
            raise ValueError("Invalid Qdrant health endpoint") from None
        address_text = host
    else:
        address_text = f"[{address}]" if address.version == 6 else str(address)
    return _validate_service_base_url(f"http://{address_text}:{port}")


def _probe_http(url: str, *, timeout: float, body: dict | None = None) -> tuple[int, bytes]:
    """Never follow redirects or inherit proxy credentials for local health probes."""
    with httpx.Client(follow_redirects=False, trust_env=False, timeout=timeout) as client:
        with client.stream("POST" if body is not None else "GET", url, json=body) as response:
            response.raise_for_status()
            chunks = bytearray()
            for chunk in response.iter_bytes():
                if len(chunks) + len(chunk) > _MAX_HEALTH_RESPONSE_BYTES:
                    raise ValueError("Service health response exceeds size limit")
                chunks.extend(chunk)
            return response.status_code, bytes(chunks)


async def check_redis() -> HealthCheckResult:
    """Health check for Redis."""
    try:
        from aria.adapters.redis.state_store import get_state_store

        store = await get_state_store()
        start = datetime.now(UTC)
        await store._execute("ping")  # noqa: SLF001
        latency = (datetime.now(UTC) - start).total_seconds() * 1000
        return HealthCheckResult(
            component_name="redis",
            component_type=ComponentType.SERVICE,
            status=HealthStatus.HEALTHY,
            latency_ms=latency,
        )
    except Exception as exc:  # noqa: BLE001
        return HealthCheckResult(
            component_name="redis",
            component_type=ComponentType.SERVICE,
            status=HealthStatus.UNHEALTHY,
            error=str(exc),
        )


async def check_ollama(*, fast: bool = False) -> HealthCheckResult:
    """Health check for Ollama."""
    global _OLLAMA_PROBE_CACHE, _OLLAMA_PROBE_CACHE_TS  # noqa: PLW0603
    global _OLLAMA_PROBE_CACHE_FAST, _OLLAMA_PROBE_CACHE_FAST_TS  # noqa: PLW0603
    global _OLLAMA_PROBE_CACHE_KEY, _OLLAMA_PROBE_CACHE_FAST_KEY  # noqa: PLW0603
    settings = get_settings().llm
    try:
        base_url = _validate_service_base_url(settings.ollama.base_url or settings.base_url)
    except ValueError:
        return HealthCheckResult(
            component_name="ollama",
            component_type=ComponentType.SERVICE,
            status=HealthStatus.UNHEALTHY,
            error="Invalid service health endpoint",
        )
    cache_key = (base_url, settings.ollama.models.model_dump_json())
    now = time.time()
    if fast:
        if _OLLAMA_PROBE_CACHE_FAST and _OLLAMA_PROBE_CACHE_FAST_KEY == cache_key and (
            now - _OLLAMA_PROBE_CACHE_FAST_TS
        ) < _OLLAMA_PROBE_FAST_TTL_SECONDS:
            return _OLLAMA_PROBE_CACHE_FAST
    elif (
        _OLLAMA_PROBE_CACHE and _OLLAMA_PROBE_CACHE_KEY == cache_key
        and (now - _OLLAMA_PROBE_CACHE_TS) < _OLLAMA_PROBE_TTL_SECONDS
    ):
        return _OLLAMA_PROBE_CACHE

    def _normalize_model_name(name: str) -> str:
        normalized = name.strip()
        if not normalized:
            return normalized
        if ":" in normalized:
            return normalized
        return f"{normalized}:latest"

    def _is_registered(name: str, tags: set[str]) -> bool:
        normalized = _normalize_model_name(name)
        if normalized in tags:
            return True
        if normalized.endswith(":latest"):
            return normalized.replace(":latest", "") in tags
        return f"{normalized}:latest" in tags

    def _fetch_tags(timeout_seconds: float = 3.0) -> set[str]:
        _, raw = _probe_http(f"{base_url}/api/tags", timeout=timeout_seconds)
        payload = json.loads(raw.decode("utf-8"))
        models = payload.get("models", [])
        tags: set[str] = set()
        for item in models:
            if isinstance(item, dict):
                model_name = item.get("model") or item.get("name")
                if isinstance(model_name, str) and model_name.strip():
                    tags.add(model_name.strip())
        return tags

    def _probe_model(model_name: str, timeout_seconds: int = 20) -> tuple[bool, str | None]:
        body = {
            "model": model_name,
            "messages": [{"role": "user", "content": "Reply with OK"}],
            "stream": False,
            "options": {"temperature": 0, "num_predict": 4},
        }
        try:
            _probe_http(f"{base_url}/api/chat", body=body, timeout=timeout_seconds)
            return True, None
        except httpx.TimeoutException:
            return False, "Model probe timed out"
        except httpx.HTTPStatusError as exc:
            return False, f"Model probe HTTP {exc.response.status_code}"
        except Exception as exc:  # noqa: BLE001
            return False, f"Model probe failed ({type(exc).__name__})"

    try:
        start = datetime.now(UTC)
        tags = await asyncio.to_thread(_fetch_tags, 1.5 if fast else 3.0)
        required_models = [
            settings.ollama.models.brain,
            settings.ollama.models.brain_persian,
            settings.ollama.models.brain_persian_reasoning,
            settings.ollama.models.coder,
            settings.ollama.models.eye,
            settings.ollama.models.ml,
            settings.ollama.models.embedding,
            settings.ollama.models.audio,
        ]
        required = [model for model in required_models if model]
        missing = sorted({model for model in required if not _is_registered(model, tags)})

        probe_targets = []
        for model_name in [
            settings.ollama.models.brain,
            settings.ollama.models.eye,
            settings.ollama.models.coder,
        ]:
            if model_name and model_name not in probe_targets:
                probe_targets.append(model_name)

        active_probe_targets = [
            model for model in [settings.ollama.models.brain, settings.ollama.models.eye] if model
        ]
        probe_results: dict[str, str] = {}
        probe_errors: dict[str, str] = {}
        if fast:
            for model_name in probe_targets:
                probe_results[model_name] = "registered" if model_name not in missing else "missing"
        else:
            for model_name in active_probe_targets:
                ok, error = await asyncio.to_thread(_probe_model, model_name)
                if (
                    not ok
                    and error
                    and "timed out" in error.lower()
                    and model_name == settings.ollama.models.eye
                ):
                    # Vision models can require a long cold-start load on first request.
                    ok, error = await asyncio.to_thread(_probe_model, model_name, 120)

                if ok:
                    probe_results[model_name] = "healthy"
                elif error and "timed out" in error.lower():
                    probe_results[model_name] = "warming_up"
                else:
                    probe_results[model_name] = "unhealthy"
                if not ok and error:
                    probe_errors[model_name] = error

            for model_name in probe_targets:
                if model_name not in probe_results:
                    probe_results[model_name] = (
                        "registered" if model_name not in missing else "missing"
                    )

        if fast:
            status = HealthStatus.UNHEALTHY if missing else HealthStatus.HEALTHY
        else:
            timeout_only_errors = probe_errors and all(
                "timed out" in message.lower() for message in probe_errors.values()
            )
            if missing:
                status = HealthStatus.UNHEALTHY
            elif probe_errors and not timeout_only_errors:
                status = HealthStatus.UNHEALTHY
            elif probe_errors and timeout_only_errors:
                status = HealthStatus.DEGRADED
            else:
                status = HealthStatus.HEALTHY

        latency = (datetime.now(UTC) - start).total_seconds() * 1000

        result = HealthCheckResult(
            component_name="ollama",
            component_type=ComponentType.SERVICE,
            status=status,
            latency_ms=latency,
            details={
                "registered_models": len(tags),
                "required_models": sorted(set(required)),
                "missing_models": missing,
                "probe_results": probe_results,
                "probe_errors": probe_errors,
            },
            error=None if status == HealthStatus.HEALTHY else "Ollama model health check failed",
        )
        if fast:
            _OLLAMA_PROBE_CACHE_FAST = result
            _OLLAMA_PROBE_CACHE_FAST_TS = now
            _OLLAMA_PROBE_CACHE_FAST_KEY = cache_key
        else:
            _OLLAMA_PROBE_CACHE = result
            _OLLAMA_PROBE_CACHE_TS = now
            _OLLAMA_PROBE_CACHE_KEY = cache_key
        return result
    except Exception as exc:  # noqa: BLE001
        result = HealthCheckResult(
            component_name="ollama",
            component_type=ComponentType.SERVICE,
            status=HealthStatus.UNHEALTHY,
            error=f"Service health probe failed ({type(exc).__name__})",
        )
        if fast:
            _OLLAMA_PROBE_CACHE_FAST = result
            _OLLAMA_PROBE_CACHE_FAST_TS = now
            _OLLAMA_PROBE_CACHE_FAST_KEY = cache_key
        else:
            _OLLAMA_PROBE_CACHE = result
            _OLLAMA_PROBE_CACHE_TS = now
            _OLLAMA_PROBE_CACHE_KEY = cache_key
        return result


async def check_memory() -> HealthCheckResult:
    """Health check for memory usage."""
    if not tracemalloc.is_tracing():
        return HealthCheckResult(
            component_name="memory",
            component_type=ComponentType.RESOURCE,
            status=HealthStatus.UNKNOWN,
            details={"reason": "tracemalloc not enabled"},
        )

    current, peak = tracemalloc.get_traced_memory()
    return HealthCheckResult(
        component_name="memory",
        component_type=ComponentType.RESOURCE,
        status=HealthStatus.HEALTHY,
        details={"current_bytes": current, "peak_bytes": peak},
    )


async def check_kafka() -> HealthCheckResult:
    """Health check for Kafka/Redpanda connectivity."""
    start = time.time()
    try:
        from aria.config import get_settings  # noqa: PLC0415

        settings = get_settings()
        bootstrap = getattr(settings, "kafka", None)
        if not bootstrap:
            return HealthCheckResult(
                component_name="kafka",
                component_type=ComponentType.SERVICE,
                status=HealthStatus.UNKNOWN,
                details={"reason": "Kafka not configured"},
            )

        # Try to connect to Kafka bootstrap server
        import socket  # noqa: PLC0415

        bootstrap_servers = settings.kafka.bootstrap_servers
        if isinstance(bootstrap_servers, str):
            candidates = [item.strip() for item in bootstrap_servers.split(",") if item.strip()]
        elif isinstance(bootstrap_servers, list):
            candidates = [str(item).strip() for item in bootstrap_servers if str(item).strip()]
        else:
            candidates = []

        host_port = candidates[0] if candidates else ""
        if not host_port:
            msg = "Empty Kafka bootstrap server"
            raise ValueError(msg)

        default_port = 9092
        if host_port.startswith("["):
            end_idx = host_port.find("]")
            if end_idx < 0:
                msg = f"Invalid Kafka bootstrap server: {host_port}"
                raise ValueError(msg)
            host = host_port[1:end_idx]
            remainder = host_port[end_idx + 1 :]
            if remainder.startswith(":"):
                port = int(remainder[1:])
            elif remainder == "":
                port = default_port
            else:
                msg = f"Invalid Kafka bootstrap server: {host_port}"
                raise ValueError(msg)
        else:
            if ":" in host_port:
                host, raw_port = host_port.rsplit(":", 1)
                port = int(raw_port)
            else:
                host = host_port
                port = default_port

        host = host.strip()
        if not host:
            msg = f"Invalid Kafka bootstrap server: {host_port}"
            raise ValueError(msg)

        def _check():
            sock = socket.create_connection((host, int(port)), timeout=5)
            sock.close()

        await asyncio.to_thread(_check)
        latency_ms = (time.time() - start) * 1000

        return HealthCheckResult(
            component_name="kafka",
            component_type=ComponentType.SERVICE,
            status=HealthStatus.HEALTHY,
            latency_ms=latency_ms,
            details={"bootstrap_servers": host_port},
        )
    except Exception as exc:
        return HealthCheckResult(
            component_name="kafka",
            component_type=ComponentType.SERVICE,
            status=HealthStatus.UNHEALTHY,
            latency_ms=(time.time() - start) * 1000,
            error=str(exc),
        )


async def check_qdrant() -> HealthCheckResult:
    """Health check for Qdrant readiness."""
    try:
        settings = get_settings().memory.mem0.vector_store.config
        host = settings.host
        port = int(settings.port)
        base_url = _qdrant_base_url(host, port)

        def _probe(path: str) -> int:
            status, _ = _probe_http(f"{base_url}{path}", timeout=2.0)
            return status

        start = datetime.now(UTC)
        status_code = 0
        for path in ("/readyz", "/healthz", "/"):
            try:
                status_code = await asyncio.to_thread(_probe, path)
            except Exception:
                continue
            if status_code == 200:
                break

        latency = (datetime.now(UTC) - start).total_seconds() * 1000
        if status_code == 200:
            return HealthCheckResult(
                component_name="qdrant",
                component_type=ComponentType.SERVICE,
                status=HealthStatus.HEALTHY,
                latency_ms=latency,
                details={"host": host, "port": port},
            )
        return HealthCheckResult(
            component_name="qdrant",
            component_type=ComponentType.SERVICE,
            status=HealthStatus.UNHEALTHY,
            latency_ms=latency,
            error=f"unexpected_status:{status_code}",
            details={"host": host, "port": port},
        )
    except Exception as exc:  # noqa: BLE001
        return HealthCheckResult(
            component_name="qdrant",
            component_type=ComponentType.SERVICE,
            status=HealthStatus.UNHEALTHY,
            error=f"Qdrant health probe failed ({type(exc).__name__})",
        )


async def check_disk() -> HealthCheckResult:
    """Health check for disk usage."""
    usage = shutil.disk_usage(".")
    used_pct = (usage.used / usage.total) * 100
    status = HealthStatus.HEALTHY if used_pct < 90 else HealthStatus.DEGRADED
    return HealthCheckResult(
        component_name="disk",
        component_type=ComponentType.RESOURCE,
        status=status,
        details={
            "total_bytes": usage.total,
            "used_bytes": usage.used,
            "free_bytes": usage.free,
            "used_pct": used_pct,
        },
    )
