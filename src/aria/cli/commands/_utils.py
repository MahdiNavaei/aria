"""Shared helpers for CLI command modules."""

from __future__ import annotations

import asyncio
import json
from typing import Any

import click


def run_async(coro: Any) -> Any:  # noqa: ANN401
    """Run async coroutine from sync CLI context."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    msg = "Cannot run command inside an active event loop"
    raise click.ClickException(msg)


def echo_json(payload: Any) -> None:  # noqa: ANN401
    """Pretty-print JSON payload."""
    click.echo(json.dumps(payload, ensure_ascii=False, indent=2, default=str))
