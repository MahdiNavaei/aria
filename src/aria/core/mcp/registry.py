"""Config-driven MCP registry with runtime metadata and catalog helpers."""

from __future__ import annotations

import shlex
import sys
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import Any

from aria.utils.logging import get_logger

logger = get_logger(__name__)

_RISK_TIERS = {"low", "medium", "high"}
_COST_TIERS = {"low", "medium", "high"}
_DEFAULT_RISK = "medium"
_DEFAULT_COST = "low"
_DEFAULT_RELIABILITY = 0.7
_DEFAULT_LATENCY_MS = 250
_DEFAULT_ALLOWED_TENANTS = ("*",)
_REGISTRY_CONFIG_PATH = Path("config/mcp_registry.yaml")


@dataclass(frozen=True, slots=True)
class MCPServerMetadata:
    """Typed metadata for one MCP server entry."""

    server_name: str
    label: str
    description: str
    source: str
    command: tuple[str, ...]
    endpoint: str | None
    required_paths: tuple[str, ...]
    domain_fit: tuple[str, ...]
    reliability: float
    latency_ms: int
    risk: str
    cost: str
    allowed_tenants: tuple[str, ...]
    tags: tuple[str, ...]
    enabled: bool

    def to_catalog_dict(
        self,
        *,
        available: bool,
        missing_reason: str | None,
        allowlisted: bool,
        authorized: bool,
        connected: bool,
    ) -> dict[str, Any]:
        """Render metadata payload for API/UI catalog."""
        return {
            "server_name": self.server_name,
            "label": self.label,
            "description": self.description,
            "default_command": list(self.command) if self.command else None,
            "default_endpoint": self.endpoint,
            "source": self.source,
            "available": available,
            "missing_reason": missing_reason,
            "allowlisted": allowlisted,
            "authorized": authorized,
            "connected": connected,
            "requires_explicit_approval": not allowlisted,
            "domain_fit": list(self.domain_fit),
            "reliability": self.reliability,
            "latency_ms": self.latency_ms,
            "risk": self.risk,
            "cost": self.cost,
            "allowed_tenants": list(self.allowed_tenants),
            "tags": list(self.tags),
            "enabled": self.enabled,
        }


_CACHE_LOCK = Lock()
_CACHE: dict[str, MCPServerMetadata] | None = None
_CACHE_MTIME: float | None = None


def _project_root() -> Path:
    return Path(__file__).resolve().parents[4]


def _registry_path() -> Path:
    return (_project_root() / _REGISTRY_CONFIG_PATH).resolve()


def _clean_str(value: Any) -> str | None:  # noqa: ANN401
    text = str(value or "").strip()
    return text or None


def _to_float(value: Any, default: float) -> float:  # noqa: ANN401
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _to_int(value: Any, default: int) -> int:  # noqa: ANN401
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _as_command(value: Any) -> tuple[str, ...]:  # noqa: ANN401
    if isinstance(value, list):
        return tuple(str(item).strip() for item in value if str(item).strip())
    if isinstance(value, str):
        try:
            parsed = [part.strip() for part in shlex.split(value) if part.strip()]
        except ValueError:
            parsed = [part.strip() for part in value.split(" ") if part.strip()]
        return tuple(parsed)
    return ()


def _as_tuple(value: Any) -> tuple[str, ...]:  # noqa: ANN401
    if isinstance(value, list):
        return tuple(str(item).strip() for item in value if str(item).strip())
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return ()
        return (text,)
    return ()


def _materialize_entry(raw: dict[str, Any]) -> MCPServerMetadata | None:
    server_name = _clean_str(raw.get("server_name"))
    if not server_name:
        return None

    command = _as_command(raw.get("command"))
    endpoint = _clean_str(raw.get("endpoint"))
    if not endpoint and command:
        endpoint = f"stdio://{' '.join(command)}"

    reliability = min(1.0, max(0.0, _to_float(raw.get("reliability"), _DEFAULT_RELIABILITY)))
    latency_ms = max(1, _to_int(raw.get("latency_ms"), _DEFAULT_LATENCY_MS))

    risk = str(raw.get("risk") or _DEFAULT_RISK).strip().lower()
    if risk not in _RISK_TIERS:
        risk = _DEFAULT_RISK

    cost = str(raw.get("cost") or _DEFAULT_COST).strip().lower()
    if cost not in _COST_TIERS:
        cost = _DEFAULT_COST

    allowed_tenants = _as_tuple(raw.get("allowed_tenants")) or _DEFAULT_ALLOWED_TENANTS
    domain_fit = tuple(item.lower() for item in _as_tuple(raw.get("domain_fit")))

    return MCPServerMetadata(
        server_name=server_name,
        label=_clean_str(raw.get("label")) or server_name,
        description=_clean_str(raw.get("description")) or "",
        source=_clean_str(raw.get("source")) or "config",
        command=command,
        endpoint=endpoint,
        required_paths=_as_tuple(raw.get("required_paths")),
        domain_fit=domain_fit,
        reliability=reliability,
        latency_ms=latency_ms,
        risk=risk,
        cost=cost,
        allowed_tenants=allowed_tenants,
        tags=_as_tuple(raw.get("tags")),
        enabled=bool(raw.get("enabled", True)),
    )


def _default_registry() -> dict[str, MCPServerMetadata]:
    defaults = [
        {
            "server_name": "cursor",
            "label": "Cursor MCP Wrapper",
            "description": "ARIA managed Cursor MCP wrapper.",
            "source": "default",
            "command": ["node", "tools/mcp/managed/launch_node_mcp.js", "cursor"],
            "endpoint": "stdio://node tools/mcp/managed/launch_node_mcp.js cursor",
            "required_paths": ["tools/mcp/managed/launch_node_mcp.js", "tools/cursor-mcp-server.js"],
            "domain_fit": ["cursor", "desktop"],
            "reliability": 0.9,
            "latency_ms": 180,
            "risk": "medium",
            "cost": "low",
            "allowed_tenants": ["*"],
            "tags": ["primary"],
            "enabled": True,
        },
        {
            "server_name": "playwright",
            "label": "Playwright MCP",
            "description": "Playwright MCP CLI from vendor checkout.",
            "source": "default",
            "command": ["node", "tools/mcp/managed/launch_node_mcp.js", "playwright"],
            "endpoint": "stdio://node tools/mcp/managed/launch_node_mcp.js playwright",
            "required_paths": ["tools/mcp/managed/launch_node_mcp.js", "vendor/playwright-mcp/packages/playwright-mcp/cli.js"],
            "domain_fit": ["job_apply", "web", "generic"],
            "reliability": 0.85,
            "latency_ms": 260,
            "risk": "medium",
            "cost": "low",
            "allowed_tenants": ["*"],
            "tags": ["web"],
            "enabled": True,
        },
    ]
    payload: dict[str, MCPServerMetadata] = {}
    for raw in defaults:
        meta = _materialize_entry(raw)
        if meta:
            payload[meta.server_name] = meta
    return payload


def _load_registry_from_config(path: Path) -> dict[str, MCPServerMetadata]:
    if not path.exists():
        return {}
    try:
        import yaml  # noqa: PLC0415

        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed loading mcp_registry config", path=str(path), error=str(exc))
        return {}

    root = data.get("mcp_registry") if isinstance(data, dict) else {}
    servers = root.get("servers") if isinstance(root, dict) else None
    if not isinstance(servers, list):
        return {}

    parsed: dict[str, MCPServerMetadata] = {}
    for item in servers:
        if not isinstance(item, dict):
            continue
        meta = _materialize_entry(item)
        if meta is None:
            continue
        parsed[meta.server_name] = meta
    return parsed


def load_mcp_registry(*, force_reload: bool = False) -> dict[str, MCPServerMetadata]:
    """Load and cache MCP registry entries."""

    global _CACHE, _CACHE_MTIME  # noqa: PLW0603
    path = _registry_path()
    mtime = path.stat().st_mtime if path.exists() else -1.0

    with _CACHE_LOCK:
        if not force_reload and _CACHE is not None and _CACHE_MTIME == mtime:
            return dict(_CACHE)

        merged = _default_registry()
        from_config = _load_registry_from_config(path)
        merged.update(from_config)

        _CACHE = dict(merged)
        _CACHE_MTIME = mtime
        return dict(merged)


def clear_mcp_registry_cache() -> None:
    """Clear in-process registry cache (tests/dev hot-reload)."""

    global _CACHE, _CACHE_MTIME  # noqa: PLW0603
    with _CACHE_LOCK:
        _CACHE = None
        _CACHE_MTIME = None


def get_mcp_server_metadata(server_name: str) -> MCPServerMetadata | None:
    """Return metadata for one server."""
    key = str(server_name or "").strip()
    if not key:
        return None
    return load_mcp_registry().get(key)


def get_domain_candidate_servers(domain: str) -> list[MCPServerMetadata]:
    """Return registry candidates sorted by fit/reliability for one domain."""

    normalized_domain = str(domain or "").strip().lower()
    entries = [item for item in load_mcp_registry().values() if item.enabled]

    def _fit(meta: MCPServerMetadata) -> float:
        if normalized_domain and normalized_domain in meta.domain_fit:
            return 1.0
        if "generic" in meta.domain_fit:
            return 0.4
        return 0.0

    ranked = sorted(
        entries,
        key=lambda meta: (
            -_fit(meta),
            -float(meta.reliability),
            int(meta.latency_ms),
            meta.server_name,
        ),
    )
    return [item for item in ranked if _fit(item) > 0.0]


def resolve_default_connect_target(server_name: str) -> tuple[list[str] | None, str | None]:
    """Resolve default command/endpoint for one registered server."""
    meta = get_mcp_server_metadata(server_name)
    if meta is None:
        return None, None
    command = list(meta.command) if meta.command else None
    if command:
        first = str(command[0]).strip().lower()
        if first in {"python", "python.exe", "python3"}:
            # Use current backend interpreter to avoid running MCP servers outside
            # the active virtualenv (which breaks managed python MCP deps).
            command[0] = sys.executable
    return command, meta.endpoint


def check_server_availability(meta: MCPServerMetadata, *, project_root: Path | None = None) -> tuple[bool, str | None]:
    """Best-effort local availability check for one registry entry."""

    root = project_root or _project_root()
    if not meta.enabled:
        return False, "Server is disabled in registry."

    for rel_path in meta.required_paths:
        candidate = (root / rel_path).resolve()
        if not candidate.exists():
            return False, f"Missing required path: {candidate}"

    if meta.command:
        binary = meta.command[0].strip().lower()
        if binary in {"node", "node.exe", "python", "python.exe", "python3"} and len(meta.command) > 1:
            script_token = meta.command[1].strip().strip("\"'")
            if script_token and script_token not in {"-m"} and (script_token.endswith(".js") or script_token.endswith(".py")):
                script_path = Path(script_token)
                if not script_path.is_absolute():
                    script_path = (root / script_path).resolve()
                if not script_path.exists():
                    return False, f"Missing script: {script_path}"

    return True, None


def build_mcp_catalog_entries(
    *,
    allowlisted_servers: set[str],
    authorized_servers: set[str],
    connected_servers: set[str],
) -> list[dict[str, Any]]:
    """Build MCP catalog payload from registry + runtime status."""

    registry = load_mcp_registry()
    entries: list[dict[str, Any]] = []

    for server_name, meta in registry.items():
        available, missing_reason = check_server_availability(meta)
        connected = server_name in connected_servers
        entry = meta.to_catalog_dict(
            available=available or connected,
            missing_reason=None if available or connected else missing_reason,
            allowlisted=server_name in allowlisted_servers,
            authorized=server_name in authorized_servers,
            connected=connected,
        )
        entries.append(entry)

    configured_servers = allowlisted_servers | authorized_servers | connected_servers
    missing = configured_servers.difference(registry.keys())
    for server_name in sorted(missing):
        entries.append(
            {
                "server_name": server_name,
                "label": server_name,
                "description": "Configured MCP server without registry metadata.",
                "default_command": None,
                "default_endpoint": None,
                "source": "config",
                "available": False,
                "missing_reason": "No registry entry.",
                "allowlisted": server_name in allowlisted_servers,
                "authorized": server_name in authorized_servers,
                "connected": server_name in connected_servers,
                "requires_explicit_approval": server_name not in allowlisted_servers,
                "domain_fit": [],
                "reliability": _DEFAULT_RELIABILITY,
                "latency_ms": _DEFAULT_LATENCY_MS,
                "risk": _DEFAULT_RISK,
                "cost": _DEFAULT_COST,
                "allowed_tenants": ["*"],
                "tags": [],
                "enabled": False,
            },
        )

    entries.sort(
        key=lambda item: (
            not bool(item.get("connected")),
            not bool(item.get("allowlisted")),
            str(item.get("server_name", "")),
        ),
    )
    return entries
