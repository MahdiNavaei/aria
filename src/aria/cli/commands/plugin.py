"""Plugin management commands for ARIA CLI."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import click

from aria.cli.commands._utils import echo_json
from aria.plugins import CursorPlugin, DesktopPlugin, JobApplyPlugin

PLUGIN_STATE_PATH = Path("data") / "plugins_state.json"
logger = logging.getLogger(__name__)


def _available_plugins() -> dict[str, type[Any]]:
    return {
        "job_apply": JobApplyPlugin,
        "cursor": CursorPlugin,
        "desktop": DesktopPlugin,
    }


def _load_state() -> dict[str, bool]:
    PLUGIN_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not PLUGIN_STATE_PATH.exists():
        return {name: True for name in _available_plugins()}
    try:
        data = json.loads(PLUGIN_STATE_PATH.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return {name: bool(data.get(name, True)) for name in _available_plugins()}
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to load plugin state file %s: %s", PLUGIN_STATE_PATH, exc)
    return {name: True for name in _available_plugins()}


def _save_state(state: dict[str, bool]) -> None:
    PLUGIN_STATE_PATH.write_text(
        json.dumps(state, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


@click.group()
def plugin() -> None:
    """Manage plugin availability."""


@plugin.command("list")
def plugin_list() -> None:
    """List all plugins."""
    state = _load_state()
    rows = []
    for name, plugin_cls in _available_plugins().items():
        rows.append(
            {
                "name": name,
                "enabled": state.get(name, True),
                "version": getattr(plugin_cls, "version", "unknown"),
                "capabilities": len(getattr(plugin_cls, "capabilities", [])),
            },
        )
    echo_json(rows)


@plugin.command("enable")
@click.argument("plugin_name")
def plugin_enable(plugin_name: str) -> None:
    """Enable one plugin."""
    if plugin_name not in _available_plugins():
        raise click.ClickException(f"Unknown plugin: {plugin_name}")
    state = _load_state()
    state[plugin_name] = True
    _save_state(state)
    click.echo(f"Enabled plugin: {plugin_name}")


@plugin.command("disable")
@click.argument("plugin_name")
def plugin_disable(plugin_name: str) -> None:
    """Disable one plugin."""
    if plugin_name not in _available_plugins():
        raise click.ClickException(f"Unknown plugin: {plugin_name}")
    state = _load_state()
    state[plugin_name] = False
    _save_state(state)
    click.echo(f"Disabled plugin: {plugin_name}")
