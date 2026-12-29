#!/usr/bin/env python
"""Managed launcher for vendored Python MCP servers.

This keeps Python-based MCP servers behind one stable path:
`tools/mcp/managed/*`.
"""

from __future__ import annotations

import argparse
import importlib
import sys
from pathlib import Path


_REPO_ROOT = Path(__file__).resolve().parents[3]

_SERVER_MAP: dict[str, dict[str, str]] = {
    "fetch": {
        "python_path": "vendor/servers/src/fetch/src",
        "module": "mcp_server_fetch",
        "entrypoint": "main",
    },
    "git": {
        "python_path": "vendor/servers/src/git/src",
        "module": "mcp_server_git",
        "entrypoint": "main",
    },
    "time": {
        "python_path": "vendor/servers/src/time/src",
        "module": "mcp_server_time",
        "entrypoint": "main",
    },
    "windows": {
        "python_path": "vendor/Windows-MCP/src",
        "module": "windows_mcp.__main__",
        "entrypoint": "main",
    },
}


def _resolve_server(server_name: str) -> tuple[Path, str, str]:
    spec = _SERVER_MAP.get(server_name.strip().lower())
    if not spec:
        choices = ", ".join(sorted(_SERVER_MAP.keys()))
        msg = f"Unknown managed MCP server '{server_name}'. Supported: {choices}"
        raise SystemExit(msg)

    python_path = (_REPO_ROOT / spec["python_path"]).resolve()
    if not python_path.exists():
        msg = f"Managed MCP path not found: {python_path}"
        raise SystemExit(msg)
    return python_path, spec["module"], spec["entrypoint"]


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Launch a vendored Python MCP server from managed path.",
    )
    parser.add_argument("server", help="Managed server key (fetch|git|time|windows)")
    args, passthrough = parser.parse_known_args()

    python_path, module_name, entrypoint_name = _resolve_server(args.server)
    if str(python_path) not in sys.path:
        sys.path.insert(0, str(python_path))

    try:
        module = importlib.import_module(module_name)
    except Exception as exc:  # noqa: BLE001
        msg = f"Failed to import managed MCP module '{module_name}': {exc}"
        raise SystemExit(msg) from exc

    entrypoint = getattr(module, entrypoint_name, None)
    if not callable(entrypoint):
        msg = f"Managed MCP module '{module_name}' does not expose callable '{entrypoint_name}'."
        raise SystemExit(msg)

    # Forward unknown args to server CLI parser.
    sys.argv = [module_name, *passthrough]
    entrypoint()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
