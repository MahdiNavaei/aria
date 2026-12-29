"""Warmup helpers for local Ollama and local model dependencies."""

from __future__ import annotations

import asyncio
import os
import time
from collections import OrderedDict
from typing import Any

import httpx

from aria.config import get_settings
from aria.config.llm import LLMConfig
from aria.core.llm.resource_guard import LocalInferenceResourceGuard, ResourceGuardError
from aria.utils.logging import get_logger

logger = get_logger(__name__)


DEFAULT_MODEL_WARMUP_TIMEOUT_SECONDS = 120.0
WARMUP_PROMPT = "ok"


def _normalize_keep_alive(value: str | int | None) -> str | int | None:
    if value is None:
        return None
    if isinstance(value, int):
        return value
    cleaned = str(value).strip()
    return cleaned or None


def _normalize_model_name(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = str(value).strip()
    return cleaned or None


def _dedupe_models(items: list[str | None]) -> list[str]:
    ordered: OrderedDict[str, None] = OrderedDict()
    for item in items:
        normalized = _normalize_model_name(item)
        if normalized:
            ordered.setdefault(normalized, None)
    return list(ordered.keys())


def resolve_warmup_models(llm_config: LLMConfig | None = None) -> list[str]:
    """Resolve ordered model list for startup warmup from active settings."""
    cfg = llm_config or get_settings().llm
    ollama = cfg.ollama
    startup = ollama.startup_warmup

    core_models = _dedupe_models(
        [
            ollama.models.brain,
            ollama.models.brain_persian_reasoning,
            ollama.models.brain_persian,
            ollama.models.coder,
            ollama.models.eye,
            ollama.models.ml,
            ollama.models.embedding,
            ollama.models.audio,
        ],
    )

    if startup.include_fallback_models:
        fallback_models: list[str | None] = []
        for role in (
            "brain",
            "brain_persian_reasoning",
            "brain_persian",
            "coder",
            "eye",
            "ml",
            "embedding",
            "audio",
        ):
            fallback_models.extend(ollama.fallbacks.for_role(role))
        core_models = _dedupe_models([*core_models, *_dedupe_models(fallback_models)])

    limit = max(1, int(startup.max_models_per_run))
    return core_models[:limit]


def should_run_startup_warmup(*, env_name: str | None = None) -> bool:
    """Return True when startup warmup should run in current process."""
    settings = get_settings()
    llm = settings.llm
    startup = llm.ollama.startup_warmup
    current_env = (env_name or getattr(settings, "env", "") or "").strip().lower()
    skip_envs = {str(item).strip().lower() for item in startup.skip_environments if str(item).strip()}

    if llm.provider != "ollama":
        return False
    if not startup.enabled or not startup.run_on_startup:
        return False
    if os.getenv("PYTEST_CURRENT_TEST"):
        return False
    if current_env in skip_envs:
        return False
    return True


def warmup_embedding_model() -> bool:
    """Preload embedding model into memory."""
    start = time.time()
    logger.info("Warmup embedding model started")
    try:
        from aria.core.memory.semantic import is_semantic_mem0_client_initialized  # noqa: PLC0415

        if is_semantic_mem0_client_initialized():
            elapsed = time.time() - start
            logger.info(
                "Warmup embedding model skipped",
                reason="semantic_mem0_already_initialized",
                duration_seconds=round(elapsed, 3),
            )
            return True

        from aria.core.memory import get_embedder  # noqa: PLC0415

        embedder = get_embedder()
        embedder.load()
        _ = embedder.embed_single("test")
        elapsed = time.time() - start
        logger.info("Warmup embedding model completed", duration_seconds=round(elapsed, 3))
        return True
    except Exception as exc:  # noqa: BLE001
        logger.warning("Warmup embedding model failed", error=str(exc))
        return False


def warmup_semantic_mem0() -> bool:
    """Preload shared semantic Mem0 client to avoid first-task cold start."""
    start = time.time()
    logger.info("Warmup semantic Mem0 started")
    try:
        from aria.core.memory.semantic import warmup_semantic_mem0_client  # noqa: PLC0415

        ok = bool(warmup_semantic_mem0_client())
        elapsed = time.time() - start
        if ok:
            logger.info("Warmup semantic Mem0 completed", duration_seconds=round(elapsed, 3))
        else:
            logger.warning("Warmup semantic Mem0 skipped", duration_seconds=round(elapsed, 3))
        return ok
    except Exception as exc:  # noqa: BLE001
        logger.warning("Warmup semantic Mem0 failed", error=str(exc))
        return False


def warmup_stt_model() -> bool:
    """Preload STT model into memory."""
    start = time.time()
    logger.info("Warmup STT model started")
    try:
        from aria.core.voice.stt import get_stt  # noqa: PLC0415

        stt = get_stt()
        stt.load()
        elapsed = time.time() - start
        logger.info("Warmup STT model completed", duration_seconds=round(elapsed, 3))
        return True
    except Exception as exc:  # noqa: BLE001
        logger.warning("Warmup STT model skipped", error=str(exc))
        return False


async def warmup_model(
    model: str,
    timeout: float = DEFAULT_MODEL_WARMUP_TIMEOUT_SECONDS,
    *,
    base_url: str | None = None,
    keep_alive: str | int | None = None,
    retries: int = 0,
) -> bool:
    """Preload one Ollama model with a minimal generation call."""
    normalized_model = _normalize_model_name(model)
    if not normalized_model:
        return False

    settings = get_settings().llm
    endpoint_base = (base_url or settings.ollama.base_url or settings.base_url).rstrip("/")
    endpoint = f"{endpoint_base}/api/generate"
    keep_alive_value = _normalize_keep_alive(keep_alive)
    max_attempts = max(1, int(retries) + 1)

    payload: dict[str, Any] = {
        "model": normalized_model,
        "prompt": WARMUP_PROMPT,
        "stream": False,
        "options": {
            "num_predict": 1,
            "temperature": 0,
        },
    }
    if keep_alive_value is not None:
        payload["keep_alive"] = keep_alive_value

    for attempt in range(1, max_attempts + 1):
        started = time.time()
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(endpoint, json=payload)
            if response.status_code == 200:
                elapsed = time.time() - started
                logger.info(
                    "Warmup model completed",
                    model=normalized_model,
                    attempt=attempt,
                    duration_seconds=round(elapsed, 3),
                )
                return True
            logger.warning(
                "Warmup model failed with non-200 response",
                model=normalized_model,
                attempt=attempt,
                status_code=response.status_code,
            )
        except httpx.TimeoutException:
            logger.warning("Warmup model timeout", model=normalized_model, attempt=attempt)
        except httpx.ConnectError as exc:
            logger.warning(
                "Warmup model connection failed",
                model=normalized_model,
                attempt=attempt,
                error=str(exc),
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "Warmup model failed",
                model=normalized_model,
                attempt=attempt,
                error=str(exc),
            )

        if attempt < max_attempts:
            await asyncio.sleep(0.25 * attempt)

    return False


async def _await_guard_capacity(
    guard: LocalInferenceResourceGuard | None,
    *,
    role: str,
    model: str,
) -> bool:
    if guard is None or not guard.enabled:
        return True
    try:
        await guard.wait_for_capacity(role=role, model=model)
        return True
    except ResourceGuardError as exc:
        logger.warning(
            "Warmup skipped by resource guard",
            role=role,
            model=model,
            error=str(exc),
        )
        return False


async def warmup_all_models(
    ollama_models: list[str] | None = None,
    *,
    include_embedding: bool = True,
    include_semantic_mem0: bool | None = None,
    include_stt: bool = False,
    timeout_seconds: float | None = None,
    inter_model_delay_seconds: float | None = None,
    retries: int | None = None,
    use_resource_guard: bool | None = None,
    keep_alive: str | int | None = None,
) -> dict[str, bool]:
    """Preload configured models with safe admission control."""
    if include_semantic_mem0 is None:
        include_semantic_mem0 = include_embedding
    settings = get_settings().llm
    startup = settings.ollama.startup_warmup
    models = ollama_models if ollama_models is not None else resolve_warmup_models(settings)
    if not models and not include_embedding and not include_stt and not include_semantic_mem0:
        return {}

    effective_timeout = float(
        timeout_seconds if timeout_seconds is not None else startup.per_model_timeout_seconds,
    )
    effective_delay = max(
        0.0,
        float(
            inter_model_delay_seconds
            if inter_model_delay_seconds is not None
            else startup.inter_model_delay_seconds
        ),
    )
    effective_retries = int(retries if retries is not None else startup.retry_count)
    keep_alive_value = _normalize_keep_alive(
        keep_alive if keep_alive is not None else startup.request_keep_alive,
    )
    use_guard = startup.use_resource_guard if use_resource_guard is None else bool(use_resource_guard)
    guard = LocalInferenceResourceGuard(settings.ollama.resource_guard) if use_guard else None

    total = len(models) + int(include_embedding) + int(include_stt) + int(include_semantic_mem0)
    logger.info(
        "Warmup run started",
        total_targets=total,
        ollama_models=models,
        include_embedding=include_embedding,
        include_semantic_mem0=include_semantic_mem0,
        include_stt=include_stt,
        use_resource_guard=use_guard,
    )

    results: dict[str, bool] = {}
    start = time.time()

    # Prioritize semantic/embedding preload so first-task memory access does not race long model warmups.
    if include_semantic_mem0:
        admitted = await _await_guard_capacity(guard, role="semantic_mem0_warmup", model="mem0-semantic")
        results["mem0-semantic"] = warmup_semantic_mem0() if admitted else False

    if include_embedding:
        admitted = await _await_guard_capacity(guard, role="embedding_warmup", model="tooka-sbert")
        results["tooka-sbert"] = warmup_embedding_model() if admitted else False

    if include_stt:
        admitted = await _await_guard_capacity(guard, role="stt_warmup", model="whisper-persian")
        results["whisper-persian"] = warmup_stt_model() if admitted else False

    for index, model in enumerate(models):
        admitted = await _await_guard_capacity(guard, role="warmup", model=model)
        if not admitted:
            results[model] = False
        else:
            results[model] = await warmup_model(
                model,
                timeout=effective_timeout,
                base_url=settings.ollama.base_url or settings.base_url,
                keep_alive=keep_alive_value,
                retries=effective_retries,
            )
        if effective_delay > 0 and index < (len(models) - 1):
            await asyncio.sleep(effective_delay)

    elapsed = time.time() - start
    success_count = sum(1 for ok in results.values() if ok)
    logger.info(
        "Warmup run completed",
        total_targets=total,
        successful_targets=success_count,
        duration_seconds=round(elapsed, 3),
    )
    return results


async def warmup_from_settings() -> dict[str, bool]:
    """Run warmup using active startup_warmup configuration."""
    settings = get_settings().llm
    startup = settings.ollama.startup_warmup
    models = resolve_warmup_models(settings)
    return await warmup_all_models(
        models,
        include_embedding=startup.include_embedding,
        include_semantic_mem0=startup.include_embedding,
        include_stt=startup.include_stt,
        timeout_seconds=startup.per_model_timeout_seconds,
        inter_model_delay_seconds=startup.inter_model_delay_seconds,
        retries=startup.retry_count,
        use_resource_guard=startup.use_resource_guard,
        keep_alive=startup.request_keep_alive,
    )


def warmup_sync(
    ollama_models: list[str] | None = None,
    *,
    include_embedding: bool = True,
    include_semantic_mem0: bool | None = None,
    include_stt: bool = False,
) -> dict[str, bool]:
    """Sync wrapper for warmup_all_models."""
    return asyncio.run(
        warmup_all_models(
            ollama_models,
            include_embedding=include_embedding,
            include_semantic_mem0=include_semantic_mem0,
            include_stt=include_stt,
        ),
    )


async def check_model_loaded(model: str) -> bool:
    """Check whether a model is currently loaded in Ollama runtime."""
    normalized_model = _normalize_model_name(model)
    if not normalized_model:
        return False
    base_url = (get_settings().llm.ollama.base_url or get_settings().llm.base_url).rstrip("/")
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{base_url}/api/ps")
        if response.status_code != 200:
            return False
        data = response.json()
        loaded_models = [str(item.get("name", "")).strip() for item in data.get("models", []) if isinstance(item, dict)]
        return any(normalized_model == loaded or normalized_model in loaded for loaded in loaded_models)
    except Exception as exc:  # noqa: BLE001
        logger.debug("Warmup check_model_loaded failed", model=normalized_model, error=str(exc))
        return False


async def ensure_model_loaded(model: str) -> bool:
    """Ensure one model is loaded, warming it up when necessary."""
    normalized_model = _normalize_model_name(model)
    if not normalized_model:
        return False
    if await check_model_loaded(normalized_model):
        return True
    settings = get_settings().llm
    startup = settings.ollama.startup_warmup
    return await warmup_model(
        normalized_model,
        timeout=float(startup.per_model_timeout_seconds),
        base_url=settings.ollama.base_url or settings.base_url,
        keep_alive=startup.request_keep_alive,
        retries=int(startup.retry_count),
    )


if __name__ == "__main__":
    import sys

    include_stt = "--stt" in sys.argv
    include_embedding = "--no-embedding" not in sys.argv
    input_models = [item for item in sys.argv[1:] if not item.startswith("--")] or None
    resolved = input_models or resolve_warmup_models()

    print("=" * 54)
    print("ARIA Startup Warmup")
    print("=" * 54)
    print(f"Ollama models: {resolved}")
    print(f"Embedding: {'yes' if include_embedding else 'no'}")
    print(f"STT: {'yes' if include_stt else 'no'}")
    print("=" * 54)

    output = warmup_sync(
        resolved,
        include_embedding=include_embedding,
        include_semantic_mem0=include_embedding,
        include_stt=include_stt,
    )
    ok = sum(1 for value in output.values() if value)
    print(f"Completed: {ok}/{len(output)}")
    for model_name, success in output.items():
        print(f"- {model_name}: {'ok' if success else 'failed'}")
