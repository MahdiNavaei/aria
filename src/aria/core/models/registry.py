"""Persistent registry for managed model versions."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class ModelState(str, Enum):
    """Lifecycle state of a model artifact."""

    REGISTERED = "registered"
    ACTIVE = "active"
    DEPRECATED = "deprecated"
    QUARANTINED = "quarantined"


class ModelRecord(BaseModel):
    """One model version entry."""

    model_id: str
    version: str
    provider: str = "ollama"
    checksum: str | None = None
    memory_gb: float | None = None
    tags: dict[str, Any] = Field(default_factory=dict)
    state: ModelState = ModelState.REGISTERED
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ModelRegistry:
    """Persistent model registry with activation/deprecation controls."""

    def __init__(self, path: str = "data/models/registry.json") -> None:
        self._path = Path(path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._models: dict[str, ModelRecord] = {}
        self._load()

    def register(
        self,
        model_id: str,
        version: str,
        *,
        provider: str = "ollama",
        checksum: str | None = None,
        memory_gb: float | None = None,
        tags: dict[str, Any] | None = None,
    ) -> ModelRecord:
        """Register or replace one model record."""
        now = datetime.now(UTC)
        record = ModelRecord(
            model_id=model_id,
            version=version,
            provider=provider,
            checksum=checksum,
            memory_gb=memory_gb,
            tags=tags or {},
            state=ModelState.REGISTERED,
            created_at=now,
            updated_at=now,
        )
        self._models[model_id] = record
        self._save()
        logger.info("Model registered", model_id=model_id, version=version)
        return record.model_copy(deep=True)

    def activate(self, model_id: str) -> ModelRecord:
        """Mark one model as active."""
        record = self._models.get(model_id)
        if record is None:
            msg = f"Unknown model_id: {model_id}"
            raise ValueError(msg)
        record.state = ModelState.ACTIVE
        record.updated_at = datetime.now(UTC)
        self._save()
        return record.model_copy(deep=True)

    def deprecate(self, model_id: str) -> ModelRecord:
        """Deprecate one model."""
        record = self._models.get(model_id)
        if record is None:
            msg = f"Unknown model_id: {model_id}"
            raise ValueError(msg)
        record.state = ModelState.DEPRECATED
        record.updated_at = datetime.now(UTC)
        self._save()
        return record.model_copy(deep=True)

    def quarantine(self, model_id: str) -> ModelRecord:
        """Quarantine one model."""
        record = self._models.get(model_id)
        if record is None:
            msg = f"Unknown model_id: {model_id}"
            raise ValueError(msg)
        record.state = ModelState.QUARANTINED
        record.updated_at = datetime.now(UTC)
        self._save()
        return record.model_copy(deep=True)

    def get(self, model_id: str) -> ModelRecord | None:
        """Get one model by id."""
        record = self._models.get(model_id)
        return record.model_copy(deep=True) if record else None

    def list_all(self) -> list[ModelRecord]:
        """List all models."""
        return [record.model_copy(deep=True) for record in self._models.values()]

    def list_by_state(self, state: ModelState) -> list[ModelRecord]:
        """List models by lifecycle state."""
        return [record.model_copy(deep=True) for record in self._models.values() if record.state == state]

    def _load(self) -> None:
        if not self._path.exists():
            return
        try:
            payload = json.loads(self._path.read_text(encoding="utf-8"))
            if not isinstance(payload, list):
                return
            models: dict[str, ModelRecord] = {}
            for item in payload:
                record = ModelRecord.model_validate(item)
                models[record.model_id] = record
            self._models = models
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to load model registry", error=str(exc))

    def _save(self) -> None:
        payload = [record.model_dump(mode="json") for record in self._models.values()]
        self._path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


_registry: ModelRegistry | None = None


def get_model_registry() -> ModelRegistry:
    """Return singleton model registry."""
    global _registry  # noqa: PLW0603
    if _registry is None:
        _registry = ModelRegistry()
    return _registry
