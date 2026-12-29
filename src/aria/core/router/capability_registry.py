"""Capability registry for task routing (configurable, no hardcoded tool names)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from aria.utils.logging import get_logger

logger = get_logger(__name__)


def _load_registry_config() -> dict[str, Any]:
    """Load registry from config YAML (no code change to add domains)."""
    root = Path(__file__).resolve().parents[3]
    config_path = root / "config" / "routing.yaml"
    if not config_path.exists():
        return {}
    try:
        import yaml  # noqa: PLC0415

        with config_path.open("r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        return data.get("capability_registry", data.get("task_domains", {}))
    except Exception as exc:  # noqa: BLE001
        logger.debug("Failed to load capability registry", path=str(config_path), error=str(exc))
        return {}


def _default_registry() -> dict[str, dict[str, Any]]:
    """Built-in defaults when config is absent."""
    return {
        "job_apply": {
            "domain": "job_apply",
            "required_tools": ["web.agent", "web.navigate", "web.click", "web.fill"],
            "risk_level": "medium",
            "keywords": ["job", "apply", "resume", "linkedin", "indeed", "cover letter", "جاب ویژن", "کاریابی", "اپلای"],
            "mcp_required": False,
        },
        "cursor": {
            "domain": "cursor",
            "required_tools": ["cursor.chat", "cursor.edit", "cursor.run_command"],
            "risk_level": "low",
            "keywords": ["code", "refactor", "commit", "debug", "cursor", "terminal", "کد", "گیت"],
            "mcp_required": True,
        },
        "desktop": {
            "domain": "desktop",
            "required_tools": ["desktop.type", "desktop.click", "desktop.screenshot"],
            "risk_level": "high",
            "keywords": ["excel", "desktop", "window", "file", "click", "اکسل", "کلیک"],
            "mcp_required": True,
        },
        "generic": {
            "domain": "generic",
            "required_tools": [],
            "risk_level": "low",
            "keywords": [],
            "mcp_required": False,
        },
    }


def get_capability_registry() -> dict[str, dict[str, Any]]:
    """Return merged registry (config overrides defaults)."""
    config = _load_registry_config()
    defaults = _default_registry()
    if not config:
        return defaults
    merged = dict(defaults)
    for domain, entry in config.items():
        if isinstance(entry, dict):
            merged[domain] = {**merged.get(domain, {}), **entry}
    return merged
