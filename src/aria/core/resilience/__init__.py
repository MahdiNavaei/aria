"""Resilience utilities for ARIA."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from aria.utils.logging import get_logger

logger = get_logger(__name__)


def _project_root() -> Path:
    return Path(__file__).resolve().parents[4]


@lru_cache(maxsize=1)
def get_resilience_config() -> dict[str, Any]:
    """Load resilience configuration from YAML."""
    path = _project_root() / "config" / "resilience.yaml"
    if not path.exists():
        logger.debug("Resilience config not found", path=str(path))
        return {}
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to load resilience config", error=str(exc))
        return {}


__all__ = ["get_resilience_config"]
