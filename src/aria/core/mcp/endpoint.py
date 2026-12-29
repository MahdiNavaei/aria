"""MCP endpoint resolution and fallback discovery."""

from __future__ import annotations

import os
import shlex
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

from aria.config import ARIASettings, get_settings

_DEFAULT_ENDPOINT = "stdio://cursor-mcp-server"
_DEFAULT_HTTP_PORT = 8931
_CURSOR_ALIASES = {
    "cursor-mcp-server",
    "cursor-mcp-server.js",
    "tools/cursor-mcp-server.js",
    ".\\tools\\cursor-mcp-server.js",
    "./tools/cursor-mcp-server.js",
}


class MCPResolveError(RuntimeError):
    """Raised when MCP endpoint cannot be resolved into a runnable target."""

    def __init__(self, *, code: str, message: str, hint: str) -> None:
        super().__init__(message)
        self.code = code
        self.hint = hint


@dataclass(slots=True)
class MCPResolvedEndpoint:
    """Normalized MCP runtime target."""

    configured_endpoint: str
    transport: str
    endpoint: str
    command: list[str] | None
    url: str | None
    start_command_hint: str
    fallback_used: bool = False


def resolve_mcp_endpoint(
    *,
    endpoint: str | None = None,
    command: list[str] | None = None,
    env: Mapping[str, str] | None = None,
    project_root: Path | None = None,
    settings: ARIASettings | None = None,
) -> MCPResolvedEndpoint:
    """Resolve MCP endpoint from explicit args, env, and settings defaults."""
    root = project_root or _project_root()
    env_map = dict(env or os.environ)
    cfg = settings or get_settings()

    if command:
        return _resolve_stdio_command(
            command=command,
            project_root=root,
            fallback_allowed=True,
            configured_endpoint=f"stdio://{_join_command(command)}",
        )

    endpoint_value = endpoint or env_map.get("ARIA_MCP_ENDPOINT") or cfg.mcp.endpoint or _DEFAULT_ENDPOINT
    transport_override = (
        env_map.get("ARIA_MCP_TRANSPORT")
        or cfg.mcp.transport
    )

    cmd_env = env_map.get("ARIA_MCP_CMD")
    args_env = env_map.get("ARIA_MCP_ARGS", "")
    explicit_command = _build_explicit_command(
        cmd=cmd_env or cfg.mcp.cmd,
        args=(shlex.split(args_env) if cmd_env and args_env else cfg.mcp.args),
    )
    if explicit_command:
        return _resolve_stdio_command(
            command=explicit_command,
            project_root=root,
            fallback_allowed=True,
            configured_endpoint=f"stdio://{_join_command(explicit_command)}",
        )

    if transport_override == "http":
        port_value = env_map.get("ARIA_MCP_PORT")
        port = int(port_value) if port_value else int(cfg.mcp.port or _DEFAULT_HTTP_PORT)
        url = endpoint_value if endpoint_value.startswith(("http://", "https://")) else f"http://127.0.0.1:{port}"
        return MCPResolvedEndpoint(
            configured_endpoint=endpoint_value,
            transport="http",
            endpoint=url,
            command=None,
            url=url,
            start_command_hint=f"python -m mcp.server --port {port}",
        )

    if endpoint_value.startswith(("http://", "https://")):
        return MCPResolvedEndpoint(
            configured_endpoint=endpoint_value,
            transport="http",
            endpoint=endpoint_value,
            command=None,
            url=endpoint_value,
            start_command_hint=f"Ensure MCP HTTP server is running at {endpoint_value}",
        )

    if endpoint_value.startswith("stdio://"):
        raw = endpoint_value[len("stdio://") :].strip()
        if not raw:
            return _discover_default_stdio_command(project_root=root)
        try:
            tokens = shlex.split(raw)
        except ValueError as exc:
            raise MCPResolveError(
                code="MCP_ENDPOINT_INVALID",
                message=f"Invalid stdio endpoint syntax: {endpoint_value}",
                hint="Use format: stdio://node tools/cursor-mcp-server.js",
            ) from exc
        return _resolve_stdio_command(
            command=tokens,
            project_root=root,
            fallback_allowed=True,
            configured_endpoint=endpoint_value,
        )

    return _resolve_stdio_command(
        command=shlex.split(endpoint_value),
        project_root=root,
        fallback_allowed=True,
        configured_endpoint=endpoint_value,
    )


def _resolve_stdio_command(
    *,
    command: list[str],
    project_root: Path,
    fallback_allowed: bool,
    configured_endpoint: str,
) -> MCPResolvedEndpoint:
    tokens = [str(token).strip() for token in command if str(token).strip()]
    if not tokens:
        raise MCPResolveError(
            code="MCP_COMMAND_NOT_FOUND",
            message="Empty MCP command.",
            hint="Set ARIA_MCP_ENDPOINT or ARIA_MCP_CMD to a runnable command.",
        )

    first = tokens[0].lower()
    if first in _CURSOR_ALIASES and fallback_allowed:
        fallback = _discover_default_stdio_command(project_root=project_root)
        return MCPResolvedEndpoint(
            configured_endpoint=configured_endpoint,
            transport=fallback.transport,
            endpoint=fallback.endpoint,
            command=fallback.command,
            url=fallback.url,
            start_command_hint=fallback.start_command_hint,
            fallback_used=True,
        )

    normalized = list(tokens)
    if first in {"node", "node.exe"} and len(tokens) > 1:
        script_token = tokens[1]
        resolved_script = _resolve_script_path(script_token, project_root=project_root)
        if resolved_script is None and Path(script_token).name.lower() in _CURSOR_ALIASES and fallback_allowed:
            fallback = _discover_default_stdio_command(project_root=project_root)
            return MCPResolvedEndpoint(
                configured_endpoint=configured_endpoint,
                transport=fallback.transport,
                endpoint=fallback.endpoint,
                command=fallback.command,
                url=fallback.url,
                start_command_hint=fallback.start_command_hint,
                fallback_used=True,
            )
        if resolved_script is None and script_token.endswith(".js"):
            raise MCPResolveError(
                code="MCP_SCRIPT_MISSING",
                message=f"MCP script not found: {script_token}",
                hint="Create tools/cursor-mcp-server.js or set ARIA_MCP_ENDPOINT to a valid MCP server command.",
            )
        if resolved_script is not None:
            normalized[1] = str(resolved_script)

    endpoint = f"stdio://{_join_command(normalized)}"
    return MCPResolvedEndpoint(
        configured_endpoint=configured_endpoint,
        transport="stdio",
        endpoint=endpoint,
        command=normalized,
        url=None,
        start_command_hint=_join_command(normalized),
    )


def _discover_default_stdio_command(*, project_root: Path) -> MCPResolvedEndpoint:
    wrapper = project_root / "tools" / "cursor-mcp-server.js"
    vendor_script = project_root / "vendor" / "mcp-playwright" / "dist" / "index.js"

    if wrapper.exists():
        command = ["node", str(wrapper)]
    elif vendor_script.exists():
        command = ["node", str(vendor_script)]
    else:
        raise MCPResolveError(
            code="MCP_SCRIPT_MISSING",
            message=(
                "No MCP bootstrap script found. Missing both "
                "tools/cursor-mcp-server.js and vendor/mcp-playwright/dist/index.js."
            ),
            hint="Restore vendor/mcp-playwright or create tools/cursor-mcp-server.js wrapper.",
        )

    return MCPResolvedEndpoint(
        configured_endpoint=_DEFAULT_ENDPOINT,
        transport="stdio",
        endpoint=f"stdio://{_join_command(command)}",
        command=command,
        url=None,
        start_command_hint=_join_command(command),
        fallback_used=False,
    )


def _build_explicit_command(*, cmd: str | None, args: list[str] | None) -> list[str] | None:
    if not cmd:
        return None
    command = [cmd]
    for arg in (args or []):
        token = str(arg).strip()
        if token:
            command.append(token)
    return command


def _resolve_script_path(script: str, *, project_root: Path) -> Path | None:
    path = Path(script)
    if path.is_absolute():
        return path if path.exists() else None
    candidate = (project_root / path).resolve()
    if candidate.exists():
        return candidate
    cwd_candidate = Path(script).resolve()
    if cwd_candidate.exists():
        return cwd_candidate
    return None


def _project_root() -> Path:
    return Path(__file__).resolve().parents[4]


def _join_command(command: list[str]) -> str:
    return " ".join(shlex.quote(token) for token in command)
