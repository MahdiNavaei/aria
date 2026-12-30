"""Ollama LLM client implementation."""

from __future__ import annotations

import asyncio
import json
import os
from typing import TYPE_CHECKING, Any
from urllib.parse import urlparse

import httpx
from ollama import AsyncClient

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

from aria.config import get_settings
from aria.core.llm.base import LLMClient, LLMResponse, Message, ModelRole
from aria.core.llm.resource_guard import LocalInferenceResourceGuard, ResourceGuardError
from aria.core.memory import get_embedder
from aria.core.resilience.circuit_breaker import get_circuit_breaker
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class OllamaError(RuntimeError):
    """Base error for Ollama client failures."""


class OllamaConfigError(OllamaError):
    """Raised when Ollama configuration is invalid."""


class OllamaResponseError(OllamaError):
    """Raised when Ollama response is invalid."""


class OllamaTransientError(OllamaResponseError):
    """Raised for retryable/transient Ollama failures."""


class OllamaClient(LLMClient):
    """Ollama LLM client with basic retry and rate limiting."""

    def __init__(self) -> None:
        """Initialize Ollama client."""
        settings = get_settings().llm
        self._settings = settings
        self._base_url = settings.ollama.base_url or settings.base_url
        self._request_timeout_seconds = self._resolve_request_timeout_seconds()
        parsed = self._validate_base_url(self._base_url)
        self._base_scheme = str(parsed.scheme)
        self._base_host = str(parsed.hostname or "").lower()
        self._base_port = parsed.port
        self._client = AsyncClient(host=self._base_url, trust_env=False)
        self._http_client = httpx.AsyncClient(
            base_url=self._base_url.rstrip("/"),
            timeout=httpx.Timeout(self._request_timeout_seconds, connect=15.0),
            trust_env=False,
        )
        self._resource_guard = LocalInferenceResourceGuard(self._settings.ollama.resource_guard)
        self._semaphore = asyncio.Semaphore(self._resource_guard.max_concurrent_requests)
        self._request_keep_alive = self._resolve_request_keep_alive()

    @staticmethod
    def _resolve_request_timeout_seconds() -> float:
        raw = str(os.getenv("ARIA_OLLAMA_REQUEST_TIMEOUT_SECONDS", "")).strip()
        default = 120.0
        minimum = 10.0
        if not raw:
            return default
        try:
            value = float(raw)
        except (TypeError, ValueError):
            return default
        if value < minimum:
            return minimum
        return value

    def _resolve_request_keep_alive(self) -> str | int | None:
        configured = self._settings.ollama.startup_warmup.request_keep_alive
        if configured is None:
            return None
        if isinstance(configured, int):
            return configured
        cleaned = str(configured).strip()
        if not cleaned:
            return None
        if cleaned.lstrip("-").isdigit():
            try:
                return int(cleaned)
            except (TypeError, ValueError):
                return cleaned
        return cleaned

    @staticmethod
    def _validate_base_url(base_url: str) -> Any:  # noqa: ANN401
        """Validate base URL scheme/port combinations before runtime calls."""
        parsed = urlparse(str(base_url or "").strip())
        if parsed.scheme not in {"http", "https"}:
            msg = f"Invalid Ollama base URL scheme: {base_url!r}"
            raise OllamaConfigError(msg)
        if not parsed.hostname:
            msg = f"Invalid Ollama base URL host: {base_url!r}"
            raise OllamaConfigError(msg)
        try:
            port = parsed.port
        except ValueError as exc:
            msg = f"Invalid Ollama base URL port: {base_url!r}"
            raise OllamaConfigError(msg) from exc
        if parsed.scheme == "http" and port == 443:
            msg = (
                "Invalid Ollama base URL: HTTP scheme with HTTPS port 443. "
                f"Use https:// for {base_url!r}."
            )
            raise OllamaConfigError(msg)
        if parsed.scheme == "https" and port == 80:
            msg = (
                "Invalid Ollama base URL: HTTPS scheme with HTTP port 80. "
                f"Use http:// for {base_url!r}."
            )
            raise OllamaConfigError(msg)
        return parsed

    def _breaker_name(self) -> str:
        default_port = 443 if self._base_scheme == "https" else 80
        port = self._base_port or default_port
        return f"ollama:{self._base_scheme}://{self._base_host}:{port}"

    def _http_fallback_allowed(self) -> bool:
        endpoint = self._http_client.base_url
        return endpoint.host == self._base_host and endpoint.scheme == self._base_scheme

    @staticmethod
    def _chat_options(options: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
        """Move thinking and output grammar controls into chat API fields."""
        sampling = dict(options)
        think = sampling.pop("think", None)
        if think is not None and not (
            isinstance(think, bool) or isinstance(think, str) and think in {"low", "medium", "high"}
        ):
            raise OllamaConfigError("Invalid Ollama thinking control")
        controls: dict[str, Any] = {"think": think} if think is not None else {}
        output_format = sampling.pop("format", None)
        if output_format is not None:
            if output_format != "json" and not isinstance(output_format, dict):
                raise OllamaConfigError("Invalid Ollama output format")
            controls["format"] = output_format
        return sampling, controls

    async def _chat_http(
        self,
        *,
        model: str,
        ollama_messages: list[dict[str, Any]],
        options: dict[str, Any],
    ) -> dict[str, Any]:
        """Call Ollama chat endpoint via raw HTTP for runtime stability."""
        sampling, controls = self._chat_options(options)
        payload = {
            "model": model,
            "messages": ollama_messages,
            "options": sampling,
            "stream": False,
            **controls,
        }
        if self._request_keep_alive is not None:
            payload["keep_alive"] = self._request_keep_alive
        response = await self._http_client.post("/api/chat", json=payload)
        status_code = int(response.status_code)
        response_length = len(response.content or b"")
        if status_code in {502, 503, 504}:
            logger.warning(
                "Ollama transient HTTP response",
                model=model,
                status_code=status_code,
                response_length=response_length,
            )
            raise OllamaTransientError(f"Ollama chat HTTP {status_code}")
        if status_code >= 400:
            raise OllamaResponseError(f"Ollama chat HTTP {status_code}")
        if response_length == 0:
            logger.warning(
                "Ollama HTTP response body was empty",
                model=model,
                status_code=status_code,
                response_length=response_length,
            )
            raise OllamaTransientError("Ollama chat returned empty body")
        try:
            data = response.json()
        except ValueError as exc:
            logger.warning(
                "Ollama HTTP response was not JSON",
                model=model,
                status_code=status_code,
                response_length=response_length,
            )
            raise OllamaTransientError("Ollama chat returned non-JSON body") from exc
        if not isinstance(data, dict):
            raise OllamaResponseError("Ollama chat response payload is not an object")
        return data

    @staticmethod
    def _should_retry_via_http(exc: Exception) -> bool:
        """Decide whether AsyncClient failures should retry via raw HTTP."""
        if isinstance(exc, (ConnectionError, TimeoutError, json.JSONDecodeError)):
            return True
        if isinstance(exc, (httpx.TransportError, httpx.TimeoutException)):
            return True

        text = str(exc).lower()
        markers = (
            "failed to connect to ollama",
            "plain http request was sent to https port",
            "expecting value",
            "status code: 503",
            "status code: 502",
            "readerror",
            "connection reset",
        )
        return any(marker in text for marker in markers)

    @staticmethod
    def _is_retryable_exception(exc: Exception) -> bool:
        if isinstance(
            exc,
            (
                ConnectionError,
                TimeoutError,
                json.JSONDecodeError,
                httpx.TransportError,
                httpx.TimeoutException,
                OllamaTransientError,
            ),
        ):
            return True
        text = str(exc).lower()
        return any(
            marker in text
            for marker in (
                "status code: 503",
                "status code: 502",
                "status code: 500",
                "timeout",
                "resource limitations",
                "internal error",
                "model runner has unexpectedly stopped",
            )
        )

    @staticmethod
    def _normalize_chat_response(response: Any) -> dict[str, Any]:
        """Normalize Ollama chat response to dict for _parse_chat_response.

        Supports: dict (legacy), ChatResponse/pydantic-like objects (new), plain string.
        """
        if isinstance(response, dict):
            return response

        if isinstance(response, str):
            return {"message": {"content": response}, "eval_count": 0, "done_reason": "stop"}

        # Pydantic-like: model_dump() or dict()
        if hasattr(response, "model_dump") and callable(response.model_dump):
            try:
                out = response.model_dump()
                if isinstance(out, dict):
                    return out
            except Exception:
                pass
        if hasattr(response, "dict") and callable(response.dict):
            try:
                out = response.dict()
                if isinstance(out, dict):
                    return out
            except Exception:
                pass

        # ChatResponse-like: response.message.content
        if hasattr(response, "message"):
            msg = getattr(response, "message", None)
            if msg is not None:
                content = getattr(msg, "content", None)
                if content is not None:
                    return {
                        "message": {"content": str(content)},
                        "eval_count": getattr(response, "eval_count", None),
                        "done_reason": getattr(response, "done_reason", None),
                    }

        type_name = type(response).__name__
        raise OllamaResponseError(
            f"Ollama chat response missing message/content (got {type_name})"
        )

    @staticmethod
    def _parse_chat_response(response: dict[str, Any]) -> tuple[str, int, str]:
        message_payload = response.get("message")
        if not isinstance(message_payload, dict):
            raise OllamaResponseError("Ollama chat response missing message payload")
        content = message_payload.get("content")
        if content is None:
            raise OllamaResponseError("Ollama chat response missing message content")
        if not isinstance(content, str):
            content = str(content)
        raw_eval_count = response.get("eval_count")
        try:
            tokens_used = int(raw_eval_count or 0)
        except (TypeError, ValueError):
            tokens_used = 0
        finish_reason = str(response.get("done_reason") or "stop")
        if not content.strip():
            raise OllamaResponseError(f"Ollama chat returned no final content (finish_reason={finish_reason})")
        return content, tokens_used, finish_reason

    def _get_model(self, role: ModelRole) -> str:
        """Get model name for given role."""
        models = self._settings.ollama.models
        role_map = {
            ModelRole.BRAIN: models.brain,
            ModelRole.BRAIN_PERSIAN: models.brain_persian,
            ModelRole.BRAIN_PERSIAN_REASONING: models.brain_persian_reasoning,
            ModelRole.CODER: models.coder,
            ModelRole.EYE: models.eye,
            ModelRole.ML: models.embedding or models.ml,
            ModelRole.AUDIO: models.audio,
        }
        model = role_map.get(role) or self._settings.model_name

        legacy_role = self._settings.roles.get(role.value)
        if legacy_role and legacy_role.model_name:
            model = legacy_role.model_name

        return model

    def _resolve_options(
        self,
        role: ModelRole,
        temperature: float,
        max_tokens: int,
    ) -> dict[str, Any]:
        """Resolve Ollama options for given role."""
        options = self._settings.ollama.options.model_dump(exclude_none=True)
        options.update({"temperature": temperature, "num_predict": max_tokens})

        override = self._settings.ollama.model_options.get(role.value)
        if override:
            options.update(override.model_dump(exclude_none=True))

        legacy_role = self._settings.roles.get(role.value)
        if legacy_role:
            if legacy_role.temperature is not None:
                options["temperature"] = legacy_role.temperature
            if legacy_role.max_tokens is not None:
                options["num_predict"] = legacy_role.max_tokens

        return options

    def _get_fallback_models(
        self,
        role: ModelRole,
        model_override: str | None = None,
        fallback_models: list[str] | None = None,
    ) -> list[str]:
        """Return ordered fallback models for a role."""
        models: list[str] = []
        if model_override:
            models.extend([item for item in fallback_models or [] if item])
            return models

        models.extend(self._settings.ollama.fallbacks.for_role(role.value))
        models.extend([item for item in fallback_models or [] if item])
        return models

    async def _await_resource_capacity(
        self,
        *,
        role: ModelRole,
        model: str,
    ) -> dict[str, Any] | None:
        """Wait for local CPU/GPU headroom before dispatching inference."""
        try:
            sample = await self._resource_guard.wait_for_capacity(role=role.value, model=model)
        except ResourceGuardError as exc:
            raise OllamaTransientError(str(exc)) from exc
        if sample is None:
            return None
        return sample.as_metadata()

    @staticmethod
    def _dedupe_models(primary_model: str, fallback_models: list[str]) -> list[str]:
        """Deduplicate model list while preserving order."""
        candidates: list[str] = []
        seen: set[str] = set()
        for model in [primary_model, *fallback_models]:
            normalized = model.strip()
            if not normalized or normalized in seen:
                continue
            seen.add(normalized)
            candidates.append(normalized)
        return candidates

    async def _chat_sdk(
        self,
        *,
        model: str,
        ollama_messages: list[dict[str, Any]],
        options: dict[str, Any],
    ) -> Any:  # noqa: ANN401
        sampling, controls = self._chat_options(options)
        kwargs: dict[str, Any] = {
            "model": model,
            "messages": ollama_messages,
            "options": sampling,
            **controls,
        }
        if self._request_keep_alive is not None:
            kwargs["keep_alive"] = self._request_keep_alive
        try:
            return await self._client.chat(**kwargs)
        except TypeError:
            kwargs.pop("keep_alive", None)
            return await self._client.chat(**kwargs)

    async def _generate_for_model(
        self,
        *,
        model: str,
        ollama_messages: list[dict[str, Any]],
        options: dict[str, Any],
        retries: int,
        breaker: Any,  # noqa: ANN401
    ) -> LLMResponse:
        """Generate a completion for one model with retries."""
        bounded_retries = min(2, max(0, int(retries)))
        for attempt in range(bounded_retries + 1):
            try:
                try:
                    response = await asyncio.wait_for(
                        self._chat_sdk(
                            model=model,
                            ollama_messages=ollama_messages,
                            options=options,
                        ),
                        timeout=self._request_timeout_seconds,
                    )
                except asyncio.TimeoutError as timeout_exc:
                    raise OllamaTransientError(
                        f"Ollama chat timeout after {self._request_timeout_seconds:.1f}s",
                    ) from timeout_exc
                except Exception as client_exc:  # noqa: BLE001
                    if self._should_retry_via_http(client_exc):
                        if not self._http_fallback_allowed():
                            msg = "Unsafe Ollama HTTP fallback blocked due to endpoint mismatch"
                            raise OllamaConfigError(msg)
                        logger.warning(
                            "Ollama AsyncClient chat failed, retrying via raw HTTP",
                            model=model,
                            error=type(client_exc).__name__,
                        )
                        response = await self._chat_http(
                            model=model,
                            ollama_messages=ollama_messages,
                            options=options,
                        )
                    else:
                        raise
                normalized = self._normalize_chat_response(response)
                content, tokens_used, finish_reason = self._parse_chat_response(normalized)
                if options.get("format") is not None:
                    if finish_reason == "length":
                        raise OllamaResponseError("Ollama structured completion exhausted its token budget")
                    try:
                        parsed = json.loads(content)
                    except (TypeError, ValueError) as exc:
                        raise OllamaResponseError("Ollama structured completion was not valid JSON") from exc
                    if not isinstance(parsed, dict):
                        raise OllamaResponseError("Ollama structured completion was not a JSON object")
                breaker.record_success()
                return LLMResponse(
                    content=content,
                    model=model,
                    tokens_used=tokens_used,
                    finish_reason=finish_reason,
                )
            except Exception as exc:  # noqa: BLE001
                if isinstance(exc, asyncio.CancelledError):
                    raise
                breaker.record_failure()
                if attempt >= bounded_retries or not self._is_retryable_exception(exc):
                    logger.exception("Ollama request failed", model=model)
                    raise
                delay = 0.5 * (attempt + 1)
                logger.warning(
                    "Ollama request retry",
                    attempt=attempt + 1,
                    delay=delay,
                    model=model,
                    error=str(exc),
                )
                await asyncio.sleep(delay)

        msg = "Ollama request failed"
        raise RuntimeError(msg)

    async def generate(
        self,
        messages: list[Message],
        role: ModelRole = ModelRole.BRAIN,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs: Any,  # noqa: ANN401
    ) -> LLMResponse:
        """Generate completion using Ollama."""
        model_override = kwargs.get("model") or kwargs.get("model_name")
        model = str(model_override) if model_override else self._get_model(role)
        raw_fallback_models = kwargs.get("fallback_models")
        fallback_models = raw_fallback_models if isinstance(raw_fallback_models, list) else None
        candidates = self._dedupe_models(
            model,
            self._get_fallback_models(role, str(model_override) if model_override else None, fallback_models),
        )
        options = self._resolve_options(role, temperature, max_tokens)
        for control in ("think", "format"):
            if control in kwargs:
                options[control] = kwargs[control]
        breaker = get_circuit_breaker(self._breaker_name())
        if not breaker.allow_request():
            msg = "Ollama circuit breaker open"
            raise RuntimeError(msg)

        ollama_messages = []
        for msg in messages:
            payload = {"role": msg.role, "content": msg.content}
            if msg.images:
                payload["images"] = msg.images
            ollama_messages.append(payload)

        retries_raw = kwargs.get("retries", 2)
        try:
            retries = max(0, int(retries_raw))
        except (TypeError, ValueError):
            retries = 2

        async with self._semaphore:
            errors: list[Exception] = []
            for candidate in candidates:
                try:
                    resource_metadata = await self._await_resource_capacity(role=role, model=candidate)
                    result = await self._generate_for_model(
                        model=candidate,
                        ollama_messages=ollama_messages,
                        options=options,
                        retries=retries,
                        breaker=breaker,
                    )
                    if candidate != model:
                        result.metadata["fallback_used"] = True
                        result.metadata["fallback_from"] = model
                        result.metadata["selected_model"] = candidate
                    result.metadata["attempted_models"] = candidates
                    if resource_metadata:
                        result.metadata["resource_guard"] = resource_metadata
                    return result
                except Exception as exc:  # noqa: BLE001
                    if isinstance(exc, asyncio.CancelledError):
                        raise
                    errors.append(exc)
                    logger.warning(
                        "Ollama model failed, trying fallback when available",
                        failed_model=candidate,
                        primary_model=model,
                        error=str(exc),
                    )
                    continue

        if errors:
            raise errors[-1]
        msg = "Ollama request failed"
        raise RuntimeError(msg)

    async def generate_stream(
        self,
        messages: list[Message],
        role: ModelRole = ModelRole.BRAIN,
        **kwargs: Any,  # noqa: ANN401
    ) -> AsyncIterator[str]:
        """Stream completion tokens from Ollama."""
        model_override = kwargs.get("model") or kwargs.get("model_name")
        model = str(model_override) if model_override else self._get_model(role)
        temperature = kwargs.get("temperature", 0.7)
        max_tokens = kwargs.get("max_tokens", 2000)
        options = self._resolve_options(role, temperature, max_tokens)
        for control in ("think", "format"):
            if control in kwargs:
                options[control] = kwargs[control]
        sampling, controls = self._chat_options(options)

        ollama_messages = []
        for msg in messages:
            payload = {"role": msg.role, "content": msg.content}
            if msg.images:
                payload["images"] = msg.images
            ollama_messages.append(payload)

        async with self._semaphore:
            await self._await_resource_capacity(role=role, model=model)
            payload = {
                "model": model,
                "messages": ollama_messages,
                "options": sampling,
                "stream": True,
                **controls,
            }
            if self._request_keep_alive is not None:
                payload["keep_alive"] = self._request_keep_alive
            visible = False
            finish_reason = "unknown"
            async with self._http_client.stream("POST", "/api/chat", json=payload) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    chunk = line.strip()
                    if not chunk:
                        continue
                    try:
                        data = json.loads(chunk)
                    except ValueError:
                        continue
                    if not isinstance(data, dict):
                        continue
                    if data.get("done"):
                        finish_reason = str(data.get("done_reason") or "stop")
                    content = data.get("message", {}).get("content")
                    if content:
                        visible = visible or bool(str(content).strip())
                        yield content
            if not visible:
                raise OllamaResponseError(f"Ollama stream returned no final content (finish_reason={finish_reason})")

    async def embed(self, text: str) -> list[float]:
        """Generate embeddings for text using Ollama or fallback."""
        model = self._get_model(ModelRole.ML)
        embedder = get_embedder()
        breaker = get_circuit_breaker(self._breaker_name())
        if not breaker.allow_request():
            return embedder.embed_single(text)

        if model and "Tooka" in model:
            return embedder.embed_single(text)

        async with self._semaphore:
            await self._await_resource_capacity(role=ModelRole.ML, model=model)
            try:
                response = await asyncio.wait_for(
                    self._client.embeddings(model=model, prompt=text),
                    timeout=self._request_timeout_seconds,
                )
                breaker.record_success()
                return response.get("embedding", [])
            except (ConnectionError, TimeoutError, ValueError, KeyError) as exc:
                breaker.record_failure()
                logger.warning(
                    "Ollama embeddings failed, using local embedder",
                    error=str(exc),
                )
                return embedder.embed_single(text)

    async def aclose(self) -> None:
        """Close underlying async HTTP client to avoid event-loop leaks."""
        await self._http_client.aclose()
        inner_client = getattr(self._client, "_client", None)
        if inner_client is None:
            return
        close_method = getattr(inner_client, "aclose", None)
        if callable(close_method):
            await close_method()
