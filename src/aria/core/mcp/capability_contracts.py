"""Capability-to-MCP contract resolution (primary/fallback mapping)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import Any

from aria.utils.logging import get_logger

logger = get_logger(__name__)

_CONTRACTS_CONFIG_PATH = Path("config/mcp_capability_contracts.yaml")


@dataclass(frozen=True, slots=True)
class MCPDomainContract:
    """Domain-level default MCP contract."""

    required: bool
    primary: tuple[str, ...]
    fallback: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class MCPCapabilityContract:
    """Capability-level MCP contract."""

    pattern: str
    required: bool
    primary: tuple[str, ...]
    fallback: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class MCPResolvedContract:
    """Resolved contract for runtime selection."""

    capability: str
    domain: str
    required: bool
    primary: tuple[str, ...]
    fallback: tuple[str, ...]
    matched_pattern: str | None

    @property
    def all_candidates(self) -> tuple[str, ...]:
        seen: set[str] = set()
        ordered: list[str] = []
        for name in (*self.primary, *self.fallback):
            key = str(name).strip()
            if not key or key in seen:
                continue
            seen.add(key)
            ordered.append(key)
        return tuple(ordered)


_CACHE_LOCK = Lock()
_DOMAIN_CACHE: dict[str, MCPDomainContract] | None = None
_CAPABILITY_CACHE: tuple[MCPCapabilityContract, ...] | None = None
_CACHE_MTIME: float | None = None


def _project_root() -> Path:
    return Path(__file__).resolve().parents[4]


def _contracts_path() -> Path:
    return (_project_root() / _CONTRACTS_CONFIG_PATH).resolve()


def _as_tuple(value: Any) -> tuple[str, ...]:  # noqa: ANN401
    if isinstance(value, list):
        return tuple(str(item).strip() for item in value if str(item).strip())
    if isinstance(value, str):
        text = value.strip()
        if text:
            return (text,)
    return ()


def _load_from_config() -> tuple[dict[str, MCPDomainContract], tuple[MCPCapabilityContract, ...]]:
    path = _contracts_path()
    if not path.exists():
        return {}, ()

    try:
        import yaml  # noqa: PLC0415

        payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed loading mcp_capability_contracts", path=str(path), error=str(exc))
        return {}, ()

    root = payload.get("mcp_capability_contracts") if isinstance(payload, dict) else {}
    domain_defaults_raw = root.get("domain_defaults") if isinstance(root, dict) else {}
    contracts_raw = root.get("contracts") if isinstance(root, dict) else []

    domains: dict[str, MCPDomainContract] = {}
    if isinstance(domain_defaults_raw, dict):
        for domain_name, config in domain_defaults_raw.items():
            if not isinstance(config, dict):
                continue
            domains[str(domain_name).strip().lower()] = MCPDomainContract(
                required=bool(config.get("required", False)),
                primary=_as_tuple(config.get("primary")),
                fallback=_as_tuple(config.get("fallback")),
            )

    capabilities: list[MCPCapabilityContract] = []
    if isinstance(contracts_raw, list):
        for item in contracts_raw:
            if not isinstance(item, dict):
                continue
            pattern = str(item.get("pattern") or "").strip()
            if not pattern:
                continue
            capabilities.append(
                MCPCapabilityContract(
                    pattern=pattern,
                    required=bool(item.get("required", False)),
                    primary=_as_tuple(item.get("primary")),
                    fallback=_as_tuple(item.get("fallback")),
                ),
            )
    return domains, tuple(capabilities)


def _default_domain_contracts() -> dict[str, MCPDomainContract]:
    return {
        "cursor": MCPDomainContract(required=True, primary=("cursor",), fallback=("filesystem", "git")),
        "desktop": MCPDomainContract(required=True, primary=("cursor",), fallback=("filesystem",)),
        "job_apply": MCPDomainContract(required=False, primary=("playwright",), fallback=("mcp-playwright", "fetch")),
        "generic": MCPDomainContract(required=False, primary=(), fallback=("time", "fetch")),
    }


def _default_capability_contracts() -> tuple[MCPCapabilityContract, ...]:
    return (
        MCPCapabilityContract(pattern="cursor.*", required=True, primary=("cursor",), fallback=("filesystem", "git")),
        MCPCapabilityContract(
            pattern="web.extract",
            required=False,
            primary=("fetch",),
            fallback=("playwright", "mcp-playwright"),
        ),
    )


def load_mcp_capability_contracts(*, force_reload: bool = False) -> tuple[dict[str, MCPDomainContract], tuple[MCPCapabilityContract, ...]]:
    """Load and cache MCP capability contracts."""

    global _DOMAIN_CACHE, _CAPABILITY_CACHE, _CACHE_MTIME  # noqa: PLW0603
    path = _contracts_path()
    mtime = path.stat().st_mtime if path.exists() else -1.0

    with _CACHE_LOCK:
        if not force_reload and _DOMAIN_CACHE is not None and _CAPABILITY_CACHE is not None and _CACHE_MTIME == mtime:
            return dict(_DOMAIN_CACHE), tuple(_CAPABILITY_CACHE)

        domains = _default_domain_contracts()
        capabilities = list(_default_capability_contracts())
        loaded_domains, loaded_capabilities = _load_from_config()

        domains.update(loaded_domains)
        if loaded_capabilities:
            capabilities = list(loaded_capabilities)

        _DOMAIN_CACHE = dict(domains)
        _CAPABILITY_CACHE = tuple(capabilities)
        _CACHE_MTIME = mtime
        return dict(domains), tuple(capabilities)


def clear_mcp_capability_contracts_cache() -> None:
    """Clear cached contract data."""

    global _DOMAIN_CACHE, _CAPABILITY_CACHE, _CACHE_MTIME  # noqa: PLW0603
    with _CACHE_LOCK:
        _DOMAIN_CACHE = None
        _CAPABILITY_CACHE = None
        _CACHE_MTIME = None


def _pattern_matches(pattern: str, capability: str) -> bool:
    normalized_pattern = str(pattern or "").strip().lower()
    normalized_capability = str(capability or "").strip().lower()
    if not normalized_pattern or not normalized_capability:
        return False
    if normalized_pattern.endswith("*"):
        return normalized_capability.startswith(normalized_pattern[:-1])
    return normalized_pattern == normalized_capability


def resolve_capability_contract(*, capability: str, domain: str) -> MCPResolvedContract:
    """Resolve best capability contract with deterministic fallback to domain default."""

    domains, capabilities = load_mcp_capability_contracts()
    normalized_domain = str(domain or "").strip().lower()
    normalized_capability = str(capability or "").strip()

    domain_contract = domains.get(normalized_domain) or domains.get("generic") or MCPDomainContract(
        required=False,
        primary=(),
        fallback=(),
    )

    matched: MCPCapabilityContract | None = None
    for contract in capabilities:
        if _pattern_matches(contract.pattern, normalized_capability):
            if matched is None or len(contract.pattern) > len(matched.pattern):
                matched = contract

    if matched is None:
        return MCPResolvedContract(
            capability=normalized_capability,
            domain=normalized_domain,
            required=domain_contract.required,
            primary=domain_contract.primary,
            fallback=domain_contract.fallback,
            matched_pattern=None,
        )

    return MCPResolvedContract(
        capability=normalized_capability,
        domain=normalized_domain,
        required=matched.required,
        primary=matched.primary or domain_contract.primary,
        fallback=matched.fallback or domain_contract.fallback,
        matched_pattern=matched.pattern,
    )
