"""Configuration inspection commands for ARIA CLI."""

from __future__ import annotations

from typing import Any

import click

from aria.cli.commands._utils import echo_json


@click.group()
def config() -> None:
    """Inspect and update runtime configuration."""


@config.command("show")
@click.option("--key", default=None, help="Dot path, e.g. llm.provider")
def config_show(key: str | None) -> None:
    """Show effective application configuration."""
    from aria.config import get_settings

    payload = get_settings().model_dump(mode="json")
    if not key:
        echo_json(payload)
        return

    value = _dot_get(payload, key)
    if value is None:
        raise click.ClickException(f"Key not found: {key}")
    echo_json({key: value})


@config.command("set")
@click.option("--key", required=True, help="Supported: FEATURE_* flags")
@click.option("--value", required=True, help="true/false")
@click.option("--rollout", default=None, type=int, help="Rollout percent (0-100)")
def config_set(key: str, value: str, rollout: int | None) -> None:
    """Set mutable runtime config values."""
    from aria.core.config import get_feature_flag_manager

    if not key.startswith("FEATURE_"):
        raise click.ClickException("Only FEATURE_* runtime keys are mutable from CLI")

    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        enabled = True
    elif normalized in {"0", "false", "no", "off"}:
        enabled = False
    else:
        raise click.ClickException("Value must be true/false")

    manager = get_feature_flag_manager()
    updated = manager.set_flag(key, enabled=enabled, rollout_percent=rollout)
    echo_json(updated.model_dump(mode="json"))


def _dot_get(payload: dict[str, Any], key: str) -> Any:  # noqa: ANN401
    current: Any = payload
    for part in key.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current
