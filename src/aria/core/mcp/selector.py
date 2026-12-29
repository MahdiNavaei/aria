"""Dynamic MCP selector: gate, score, pinning, fallback, and learning."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from aria.config import get_settings
from aria.core.hand.trust_score import get_tool_trust_registry
from aria.core.mcp.capability_contracts import MCPResolvedContract, resolve_capability_contract
from aria.core.mcp.registry import MCPServerMetadata, get_domain_candidate_servers, load_mcp_registry
from aria.core.policy_wall import rules as policy_rules
from aria.utils.logging import get_logger

logger = get_logger(__name__)

# Runtime state is not a tracked historical report. Never import the repository's
# old outputs implicitly, and serialize updates across workers using SQLite.
_LEARNING_STORE_PATH = Path("data/mcp/selection_learning.sqlite3")
_PIN_STORE_PATH = Path("data/mcp/session_pins.sqlite3")


@contextmanager
def _store_connection(path: Path) -> Iterator[sqlite3.Connection]:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    connection = sqlite3.connect(path, timeout=10)
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


@dataclass(frozen=True, slots=True)
class MCPSelectionCandidate:
    """One scored candidate server."""

    server_name: str
    total_score: float
    allowed: bool
    blocked_reason: str | None
    score_breakdown: dict[str, float]


@dataclass(frozen=True, slots=True)
class MCPSelectionResult:
    """Final runtime selection result for one step."""

    capability: str
    domain: str
    required: bool
    selected_server: str | None
    fallback_servers: tuple[str, ...]
    contract: MCPResolvedContract
    candidates: tuple[MCPSelectionCandidate, ...]
    pinned_server: str | None
    preferred_server: str | None

    def to_metadata(self) -> dict[str, Any]:
        """Serialize result into execution metadata."""
        return {
            "selected_server": self.selected_server,
            "fallback_servers": list(self.fallback_servers),
            "required": self.required,
            "contract_primary": list(self.contract.primary),
            "contract_fallback": list(self.contract.fallback),
            "matched_pattern": self.contract.matched_pattern,
            "pinned_server": self.pinned_server,
            "preferred_server": self.preferred_server,
            "candidates": [
                {
                    "server_name": item.server_name,
                    "score": round(item.total_score, 4),
                    "allowed": item.allowed,
                    "blocked_reason": item.blocked_reason,
                    "score_breakdown": {k: round(v, 4) for k, v in item.score_breakdown.items()},
                }
                for item in self.candidates
            ],
        }


class _MCPSelectionLearningStore:
    def __init__(self, path: Path) -> None:
        self._path = path

    @staticmethod
    def _ensure_table(connection: sqlite3.Connection) -> None:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS selection_stats (key TEXT PRIMARY KEY, payload TEXT NOT NULL)"
        )

    @staticmethod
    def _key(*, capability: str, server_name: str) -> str:
        return f"{capability.strip().lower()}::{server_name.strip().lower()}"

    def get_stats(self, *, capability: str, server_name: str) -> dict[str, Any]:
        key = self._key(capability=capability, server_name=server_name)
        with _store_connection(self._path) as connection:
            self._ensure_table(connection)
            row = connection.execute(
                "SELECT payload FROM selection_stats WHERE key = ?", (key,)
            ).fetchone()
        raw = json.loads(row[0]) if row else {}
        return {
            "success_count": int(raw.get("success_count", 0)),
            "failure_count": int(raw.get("failure_count", 0)),
            "total_calls": int(raw.get("total_calls", 0)),
            "avg_latency_ms": raw.get("avg_latency_ms"),
            "last_error_code": raw.get("last_error_code"),
        }

    def record(
        self,
        *,
        capability: str,
        server_name: str,
        success: bool,
        latency_ms: int | None,
        error_code: str | None,
    ) -> None:
        key = self._key(capability=capability, server_name=server_name)
        with _store_connection(self._path) as connection:
            # One transaction protects both the read and update, across processes.
            connection.execute("BEGIN IMMEDIATE")
            self._ensure_table(connection)
            row = connection.execute(
                "SELECT payload FROM selection_stats WHERE key = ?", (key,)
            ).fetchone()
            current = json.loads(row[0]) if row else {}
            success_count = int(current.get("success_count", 0)) + int(success)
            failure_count = int(current.get("failure_count", 0)) + int(not success)
            total_calls = int(current.get("total_calls", 0)) + 1
            avg_latency = current.get("avg_latency_ms")

            if isinstance(latency_ms, int) and latency_ms > 0:
                if isinstance(avg_latency, (int, float)) and avg_latency > 0:
                    avg_latency = round((float(avg_latency) * 0.8) + (float(latency_ms) * 0.2), 2)
                else:
                    avg_latency = float(latency_ms)

            payload = {
                "capability": capability,
                "server_name": server_name,
                "success_count": success_count,
                "failure_count": failure_count,
                "total_calls": total_calls,
                "avg_latency_ms": avg_latency,
                "last_error_code": str(error_code) if error_code else None,
            }
            connection.execute(
                "INSERT INTO selection_stats(key, payload) VALUES(?, ?) "
                "ON CONFLICT(key) DO UPDATE SET payload=excluded.payload",
                (key, json.dumps(payload, ensure_ascii=False)),
            )


class _MCPSessionPinStore:
    def __init__(self, path: Path) -> None:
        self._path = path

    @staticmethod
    def _ensure_table(connection: sqlite3.Connection) -> None:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS session_pins (session_id TEXT NOT NULL, "
            "scope TEXT NOT NULL, server_name TEXT NOT NULL, PRIMARY KEY(session_id, scope))"
        )

    @staticmethod
    def _scope_from_capability(capability: str) -> str:
        normalized = str(capability or "").strip().lower()
        if "." in normalized:
            return normalized.split(".", maxsplit=1)[0]
        return normalized or "generic"

    def get_pinned_server(self, *, session_id: str, capability: str) -> str | None:
        scope = self._scope_from_capability(capability)
        with _store_connection(self._path) as connection:
            self._ensure_table(connection)
            row = connection.execute(
                "SELECT server_name FROM session_pins WHERE session_id = ? AND scope = ?",
                (session_id, scope),
            ).fetchone()
            return (str(row[0]).strip() or None) if row else None

    def pin_server(self, *, session_id: str, capability: str, server_name: str) -> None:
        session_key = str(session_id or "").strip()
        if not session_key:
            return
        scope = self._scope_from_capability(capability)
        with _store_connection(self._path) as connection:
            self._ensure_table(connection)
            connection.execute(
                "INSERT INTO session_pins(session_id, scope, server_name) VALUES(?, ?, ?) "
                "ON CONFLICT(session_id, scope) DO UPDATE SET server_name=excluded.server_name",
                (session_key, scope, str(server_name).strip()),
            )

    def clear_pin(self, *, session_id: str, capability: str, server_name: str | None = None) -> None:
        session_key = str(session_id or "").strip()
        scope = self._scope_from_capability(capability)
        with _store_connection(self._path) as connection:
            self._ensure_table(connection)
            if server_name is None:
                connection.execute(
                    "DELETE FROM session_pins WHERE session_id = ? AND scope = ?",
                    (session_key, scope),
                )
            else:
                connection.execute(
                    "DELETE FROM session_pins WHERE session_id = ? AND scope = ? AND server_name = ?",
                    (session_key, scope, str(server_name).strip()),
                )


_LEARNING_STORE = _MCPSelectionLearningStore(_LEARNING_STORE_PATH)
_PIN_STORE = _MCPSessionPinStore(_PIN_STORE_PATH)


def _extract_mcp_preferences(user_preferences: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(user_preferences, dict):
        return {}
    raw = user_preferences.get("mcp")
    if not isinstance(raw, dict):
        return {}
    return dict(raw)


def _preferred_server(user_preferences: dict[str, Any] | None) -> str | None:
    prefs = _extract_mcp_preferences(user_preferences)
    for key in ("preferred_server", "selected_server", "server_name", "server"):
        value = str(prefs.get(key) or "").strip()
        if value:
            return value
    return None


def _candidate_order(
    *,
    capability: str,
    domain: str,
    contract: MCPResolvedContract,
    pinned_server: str | None,
    preferred_server: str | None,
) -> list[str]:
    ordered: list[str] = []
    if preferred_server:
        ordered.append(preferred_server)
    if pinned_server:
        ordered.append(pinned_server)
    ordered.extend(contract.all_candidates)
    ordered.extend(item.server_name for item in get_domain_candidate_servers(domain))

    seen: set[str] = set()
    deduped: list[str] = []
    for name in ordered:
        normalized = str(name or "").strip()
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        deduped.append(normalized)
    _ = capability  # explicit for future specialization
    return deduped


def _risk_score(risk: str) -> float:
    normalized = str(risk or "").strip().lower()
    if normalized == "low":
        return 1.0
    if normalized == "medium":
        return 0.75
    return 0.45


def _cost_score(cost: str) -> float:
    normalized = str(cost or "").strip().lower()
    if normalized == "low":
        return 1.0
    if normalized == "medium":
        return 0.75
    return 0.5


def _latency_score(latency_ms: int | float | None) -> float:
    if not isinstance(latency_ms, (int, float)):
        return 0.5
    value = float(latency_ms)
    if value <= 0:
        return 0.5
    return max(0.1, min(1.0, 1.0 - (value / 1500.0)))


def _task_fit_score(*, metadata: MCPServerMetadata, domain: str, capability: str) -> float:
    normalized_domain = str(domain or "").strip().lower()
    normalized_capability = str(capability or "").strip().lower()
    capability_prefix = normalized_capability.split(".", maxsplit=1)[0] if "." in normalized_capability else normalized_capability
    if normalized_domain and normalized_domain in metadata.domain_fit:
        return 1.0
    if capability_prefix and capability_prefix in metadata.domain_fit:
        return 0.85
    if "generic" in metadata.domain_fit:
        return 0.5
    return 0.2


def _learning_score(*, capability: str, server_name: str) -> float:
    stats = _LEARNING_STORE.get_stats(capability=capability, server_name=server_name)
    total = int(stats.get("total_calls", 0))
    success = int(stats.get("success_count", 0))
    if total <= 0:
        return 0.55
    success_rate = success / max(total, 1)
    learned_latency = _latency_score(stats.get("avg_latency_ms"))
    return max(0.0, min(1.0, (success_rate * 0.7) + (learned_latency * 0.3)))


def _resolve_tenant_id(
    *,
    explicit_tenant_id: str | None,
    user_preferences: dict[str, Any] | None,
) -> str:
    if explicit_tenant_id and explicit_tenant_id.strip():
        return explicit_tenant_id.strip()
    if isinstance(user_preferences, dict):
        value = str(user_preferences.get("tenant_id") or "").strip()
        if value:
            return value
    return "default"


def _tenant_allowed(*, metadata: MCPServerMetadata, tenant_id: str) -> bool:
    if not metadata.allowed_tenants:
        return True
    if "*" in metadata.allowed_tenants:
        return True
    return tenant_id in metadata.allowed_tenants


def _passes_gate(
    *,
    capability: str,
    metadata: MCPServerMetadata,
    tenant_id: str,
) -> tuple[bool, str | None, float]:
    settings = get_settings()
    allowlisted = {
        str(item).strip()
        for item in settings.policy_wall.allowlist.mcp_servers
        if str(item).strip()
    }
    authorized = {
        str(item).strip()
        for item in settings.tooling_execution.sandbox.mcp_authorized_endpoints
        if str(item).strip()
    }
    allowed_servers = allowlisted | authorized
    if allowed_servers and metadata.server_name not in allowed_servers:
        return False, "blocked_by_allowlist", 0.0

    if not _tenant_allowed(metadata=metadata, tenant_id=tenant_id):
        return False, "blocked_by_tenant_rule", 0.0

    sandbox_cfg = settings.tooling_execution.sandbox
    requires_sandbox_auth = (
        sandbox_cfg.enabled
        and capability in set(sandbox_cfg.require_for_capabilities)
    )
    if requires_sandbox_auth and metadata.server_name not in authorized:
        return False, "blocked_by_sandbox_authorization", 0.0

    trust_score = 0.7
    if settings.tooling_execution.trust.enabled:
        high_risk = policy_rules.is_high_impact_capability(capability)
        trust_resolution = get_tool_trust_registry().resolve(
            tool_id=capability,
            mcp_server=metadata.server_name,
            high_risk=high_risk,
            metadata=None,
        )
        trust_score = float(trust_resolution.trust_score)
        if trust_resolution.requires_judge and high_risk:
            return False, "blocked_by_trust_judge_requirement", trust_score

    return True, None, trust_score


def _connected_servers_snapshot(mcp_client: Any | None) -> set[str]:  # noqa: ANN401
    if mcp_client is None:
        return set()
    sessions = getattr(mcp_client, "sessions", None)
    if not isinstance(sessions, dict):
        return set()
    return {
        str(name).strip()
        for name in sessions.keys()
        if str(name).strip()
    }


def _pseudo_metadata(server_name: str) -> MCPServerMetadata:
    return MCPServerMetadata(
        server_name=server_name,
        label=server_name,
        description="Ad-hoc MCP server (not in registry).",
        source="runtime",
        command=(),
        endpoint=None,
        required_paths=(),
        domain_fit=("generic",),
        reliability=0.55,
        latency_ms=300,
        risk="medium",
        cost="low",
        allowed_tenants=("*",),
        tags=(),
        enabled=True,
    )


def select_mcp_for_step(
    *,
    capability: str,
    domain: str,
    session_id: str,
    user_preferences: dict[str, Any] | None = None,
    tenant_id: str | None = None,
    mcp_client: Any | None = None,  # noqa: ANN401
) -> MCPSelectionResult:
    """Select best MCP server for one step using policy-aware scoring."""

    resolved_contract = resolve_capability_contract(capability=capability, domain=domain)
    preferred = _preferred_server(user_preferences)
    pinned = _PIN_STORE.get_pinned_server(session_id=session_id, capability=capability)
    candidate_names = _candidate_order(
        capability=capability,
        domain=domain,
        contract=resolved_contract,
        pinned_server=pinned,
        preferred_server=preferred,
    )

    tenant = _resolve_tenant_id(explicit_tenant_id=tenant_id, user_preferences=user_preferences)
    connected_servers = _connected_servers_snapshot(mcp_client)
    registry = load_mcp_registry()

    scored_candidates: list[MCPSelectionCandidate] = []
    allowed_ranked: list[tuple[str, float]] = []

    for name in candidate_names:
        metadata = registry.get(name) or _pseudo_metadata(name)
        gate_allowed, blocked_reason, trust_score = _passes_gate(
            capability=capability,
            metadata=metadata,
            tenant_id=tenant,
        )

        fit_score = _task_fit_score(metadata=metadata, domain=domain, capability=capability)
        health_score = 1.0 if name in connected_servers else 0.55
        latency_score = _latency_score(metadata.latency_ms)
        risk_score = _risk_score(metadata.risk)
        cost_score = _cost_score(metadata.cost)
        reliability_score = float(metadata.reliability)
        learning_score = _learning_score(capability=capability, server_name=name)
        pin_bonus = 0.08 if pinned and pinned == name else 0.0

        total = (
            (fit_score * 0.28)
            + (health_score * 0.2)
            + (latency_score * 0.12)
            + (risk_score * 0.1)
            + (cost_score * 0.05)
            + (reliability_score * 0.15)
            + (trust_score * 0.1)
            + (learning_score * 0.1)
            + pin_bonus
        )
        if not gate_allowed:
            total = 0.0

        breakdown = {
            "task_fit": fit_score,
            "health": health_score,
            "latency": latency_score,
            "risk": risk_score,
            "cost": cost_score,
            "reliability": reliability_score,
            "trust": trust_score,
            "learning": learning_score,
            "pin_bonus": pin_bonus,
        }
        scored = MCPSelectionCandidate(
            server_name=name,
            total_score=float(total),
            allowed=gate_allowed,
            blocked_reason=blocked_reason,
            score_breakdown=breakdown,
        )
        scored_candidates.append(scored)
        if gate_allowed:
            allowed_ranked.append((name, float(total)))

    allowed_ranked.sort(key=lambda item: (-item[1], item[0]))
    selected = allowed_ranked[0][0] if allowed_ranked else None
    fallbacks = tuple(name for name, _score in allowed_ranked[1:])

    # If capability is required and all candidates are blocked, keep explicit no-selection.
    return MCPSelectionResult(
        capability=capability,
        domain=domain,
        required=resolved_contract.required,
        selected_server=selected,
        fallback_servers=fallbacks,
        contract=resolved_contract,
        candidates=tuple(scored_candidates),
        pinned_server=pinned,
        preferred_server=preferred,
    )


def record_mcp_selection_outcome(
    *,
    capability: str,
    session_id: str,
    server_name: str,
    success: bool,
    latency_ms: int | None = None,
    error_code: str | None = None,
) -> None:
    """Persist runtime outcome for future MCP selection decisions."""

    normalized_server = str(server_name or "").strip()
    if not normalized_server:
        return

    _LEARNING_STORE.record(
        capability=capability,
        server_name=normalized_server,
        success=bool(success),
        latency_ms=latency_ms,
        error_code=error_code,
    )
    if success:
        _PIN_STORE.pin_server(
            session_id=session_id,
            capability=capability,
            server_name=normalized_server,
        )
    else:
        _PIN_STORE.clear_pin(
            session_id=session_id,
            capability=capability,
            server_name=normalized_server,
        )
