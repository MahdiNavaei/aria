"""Helpers for building Mem0 runtime configuration from ARIA settings."""

from __future__ import annotations

import os
from importlib.util import find_spec
from typing import Any

from aria.config import get_settings
from aria.utils.logging import get_logger

logger = get_logger(__name__)

_SENTENCE_TRANSFORMER_PROVIDERS = {
    "sentence_transformers",
    "sentence-transformers",
    "sentence_transformer",
}


def _normalize_embedder_provider(provider: str) -> str:
    normalized = provider.strip().lower()
    if normalized in _SENTENCE_TRANSFORMER_PROVIDERS:
        return "huggingface"
    return provider


def _build_embedder_settings() -> dict[str, Any]:
    mem0_settings = get_settings().memory.mem0
    raw_config = mem0_settings.embedder.config.model_dump(exclude_none=True)

    model = raw_config.pop("model", None) or raw_config.pop("model_name", None)
    embedding_dims = raw_config.pop("embedding_dims", None)
    max_sequence_length = raw_config.pop("max_sequence_length", None)

    config: dict[str, Any] = {}
    if model:
        config["model"] = model
    if embedding_dims is not None:
        config["embedding_dims"] = embedding_dims
    if max_sequence_length is not None:
        logger.info(
            "Skipping Mem0 embedder max_sequence_length override for sentence-transformers compatibility",
            max_sequence_length=max_sequence_length,
        )

    provider = _normalize_embedder_provider(mem0_settings.embedder.provider)
    if provider != mem0_settings.embedder.provider:
        logger.info(
            "Normalizing embedder provider for Mem0",
            configured_provider=mem0_settings.embedder.provider,
            resolved_provider=provider,
        )

    if provider == "huggingface" and not allow_mem0_asset_download():
        config["model_kwargs"] = {"local_files_only": True, "trust_remote_code": False}

    return {
        "provider": provider,
        "config": config,
    }


def allow_mem0_asset_download() -> bool:
    """Only explicit operator opt-in permits upstream model provisioning."""
    return os.getenv("ARIA_MEM0_ALLOW_DOWNLOAD", "").strip().lower() in {"1", "true", "yes"}


def require_mem0_local_assets() -> None:
    """Prevent Mem0 2.2's implicit spaCy pip/download during normal operation."""
    if not allow_mem0_asset_download() and find_spec("en_core_web_sm") is None:
        raise RuntimeError("mem0_spacy_model_missing: provision en_core_web_sm before runtime")


def build_mem0_runtime_config(*, collection_name: str | None = None) -> dict[str, Any]:
    """Build Mem0 config dict with provider-specific key mapping."""
    settings = get_settings()
    mem0_settings = settings.memory.mem0

    vector_store_config = mem0_settings.vector_store.config.model_dump(exclude_none=True)
    if collection_name is not None:
        vector_store_config["collection_name"] = collection_name

    embedder = _build_embedder_settings()
    if mem0_settings.vector_store.provider == "qdrant":
        dims = embedder["config"].get("embedding_dims")
        if not isinstance(dims, int) or isinstance(dims, bool) or dims < 1:
            raise ValueError("qdrant_embedding_dimensions_required")
        vector_store_config["embedding_model_dims"] = dims

    llm_config = mem0_settings.llm.config.model_dump(exclude_none=True)
    if mem0_settings.llm.provider == "ollama":
        base_url = settings.llm.ollama.base_url or settings.llm.base_url
        if base_url and "ollama_base_url" not in llm_config:
            llm_config["ollama_base_url"] = base_url

    return {
        "vector_store": {
            "provider": mem0_settings.vector_store.provider,
            "config": vector_store_config,
        },
        "embedder": embedder,
        "llm": {
            "provider": mem0_settings.llm.provider,
            "config": llm_config,
        },
    }
