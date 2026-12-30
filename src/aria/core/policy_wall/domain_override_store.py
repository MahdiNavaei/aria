"""Runtime domain override store for policy wall HITL approvals/blocks."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock
from typing import Any

from . import rules


def _project_root() -> Path:
    return Path(__file__).resolve().parents[4]


def _default_store_path() -> Path:
    return _project_root() / "data" / "policy_wall" / "domain_overrides.json"


def _normalize_domain(value: str | None, *, exact: bool = False) -> str:
    raw = str(value or "").strip()
    if not raw:
        return ""
    domain = rules.canonical_domain(raw)
    host = str(domain or "").strip().lower()
    return host if exact else host.removeprefix("www.")


def _dedupe_domains(values: list[str], *, exact: bool = False) -> list[str]:
    seen: set[str] = set()
    output: list[str] = []
    for item in values:
        domain = _normalize_domain(item, exact=exact)
        if not domain or domain in seen:
            continue
        seen.add(domain)
        output.append(domain)
    return output


@dataclass(frozen=True, slots=True)
class DomainOverrideSnapshot:
    allow_domains: list[str]
    block_domains: list[str]
    exact_allows: bool = False

    def allows_runtime_url(self, url: str) -> bool:
        """An authenticated review grants exactly one canonical host."""
        if not self.allow_domains:
            return False
        if self.exact_allows:
            host = rules.canonical_domain(url)
            return bool(host and host in self.allow_domains)
        return rules.is_domain_allowlisted(url, self.allow_domains)


class DomainOverrideStoreError(RuntimeError):
    """The persisted domain policy cannot be safely read."""


class PolicyWallDomainOverrideStore:
    """Small JSON-backed store for runtime user-approved domain overrides."""

    def __init__(
        self, path: Path | None = None, *, global_denies: PolicyWallDomainOverrideStore | None = None,
    ) -> None:
        self._path = path or _default_store_path()
        self._global_denies = global_denies
        self._exact_allows = global_denies is not None
        self._schema_version = 2 if self._exact_allows else 1
        self._lock = Lock()
        self._has_seen_store = False
        self._cache_payload: dict[str, Any] = {
            "schema_version": self._schema_version,
            "allow_domains": [],
            "block_domains": [],
            "audit_log": [],
        }

    @property
    def path(self) -> Path:
        return self._path

    def snapshot(self) -> DomainOverrideSnapshot:
        payload = self._read_payload()
        blocked = list(payload.get("block_domains") or [])
        if self._global_denies is not None:
            # Prior global user decisions cannot be attributed to an API
            # principal. Preserve only their restrictive effect.
            blocked.extend(self._global_denies.snapshot().block_domains)
        return DomainOverrideSnapshot(
            allow_domains=list(payload.get("allow_domains") or []),
            block_domains=_dedupe_domains(blocked),
            exact_allows=self._exact_allows,
        )

    def add_domain_to_allowlist(
        self,
        domain_or_url: str,
        *,
        source: str = "hitl",
        session_id: str | None = None,
        request_id: str | None = None,
    ) -> bool:
        return self._record_domain_decision(
            domain_or_url,
            decision="allow",
            source=source,
            session_id=session_id,
            request_id=request_id,
        )

    def add_domain_to_blocklist(
        self,
        domain_or_url: str,
        *,
        source: str = "hitl",
        session_id: str | None = None,
        request_id: str | None = None,
    ) -> bool:
        return self._record_domain_decision(
            domain_or_url,
            decision="block",
            source=source,
            session_id=session_id,
            request_id=request_id,
        )

    def remove_domain_from_allowlist(
        self,
        domain_or_url: str,
        *,
        source: str = "manual",
        session_id: str | None = None,
        request_id: str | None = None,
    ) -> bool:
        return self._remove_domain_decision(
            domain_or_url,
            list_name="allow",
            source=source,
            session_id=session_id,
            request_id=request_id,
        )

    def remove_domain_from_blocklist(
        self,
        domain_or_url: str,
        *,
        source: str = "manual",
        session_id: str | None = None,
        request_id: str | None = None,
    ) -> bool:
        return self._remove_domain_decision(
            domain_or_url,
            list_name="block",
            source=source,
            session_id=session_id,
            request_id=request_id,
        )

    def _record_domain_decision(
        self,
        domain_or_url: str,
        *,
        decision: str,
        source: str,
        session_id: str | None,
        request_id: str | None,
    ) -> bool:
        domain = _normalize_domain(domain_or_url, exact=self._exact_allows and decision == "allow")
        if not domain:
            return False
        with self._lock:
            payload = self._read_payload_locked()
            allow_domains = _dedupe_domains(list(payload.get("allow_domains") or []), exact=self._exact_allows)
            block_domains = _dedupe_domains(list(payload.get("block_domains") or []))
            changed = False
            if decision == "allow":
                if domain not in allow_domains:
                    allow_domains.append(domain)
                    changed = True
                if not self._exact_allows and domain in block_domains:
                    block_domains = [item for item in block_domains if item != domain]
                    changed = True
            elif decision == "block":
                if domain not in block_domains:
                    block_domains.append(domain)
                    changed = True
                if domain in allow_domains:
                    allow_domains = [item for item in allow_domains if item != domain]
                    changed = True
            else:
                return False

            payload["schema_version"] = self._schema_version
            payload["updated_at"] = datetime.now(UTC).isoformat()
            payload["allow_domains"] = allow_domains
            payload["block_domains"] = block_domains
            audit_log = list(payload.get("audit_log") or [])
            audit_log.append(
                {
                    "ts": datetime.now(UTC).isoformat(),
                    "decision": decision,
                    "domain": domain,
                    "source": str(source or "hitl"),
                    "session_id": str(session_id or ""),
                    "request_id": str(request_id or ""),
                },
            )
            payload["audit_log"] = audit_log[-200:]
            if changed:
                self._write_payload_locked(payload)
            return changed

    def _remove_domain_decision(
        self,
        domain_or_url: str,
        *,
        list_name: str,
        source: str,
        session_id: str | None,
        request_id: str | None,
    ) -> bool:
        domain = _normalize_domain(domain_or_url, exact=self._exact_allows and list_name == "allow")
        if not domain:
            return False
        with self._lock:
            payload = self._read_payload_locked()
            allow_domains = _dedupe_domains(list(payload.get("allow_domains") or []), exact=self._exact_allows)
            block_domains = _dedupe_domains(list(payload.get("block_domains") or []))
            changed = False
            if list_name == "allow":
                if domain in allow_domains:
                    allow_domains = [item for item in allow_domains if item != domain]
                    changed = True
            elif list_name == "block":
                if domain in block_domains:
                    block_domains = [item for item in block_domains if item != domain]
                    changed = True
            else:
                return False

            payload["schema_version"] = self._schema_version
            payload["updated_at"] = datetime.now(UTC).isoformat()
            payload["allow_domains"] = allow_domains
            payload["block_domains"] = block_domains
            audit_log = list(payload.get("audit_log") or [])
            audit_log.append(
                {
                    "ts": datetime.now(UTC).isoformat(),
                    "decision": f"remove_{list_name}",
                    "domain": domain,
                    "source": str(source or "manual"),
                    "session_id": str(session_id or ""),
                    "request_id": str(request_id or ""),
                },
            )
            payload["audit_log"] = audit_log[-200:]
            if changed:
                self._write_payload_locked(payload)
            return changed

    def _read_payload(self) -> dict[str, Any]:
        with self._lock:
            return self._read_payload_locked()

    def _read_payload_locked(self) -> dict[str, Any]:
        path = self._path
        try:
            path.stat()
        except FileNotFoundError as exc:
            # A genuinely uninitialized store is empty. A store that has been
            # observed in this process must not silently disappear.
            if self._has_seen_store:
                raise DomainOverrideStoreError("runtime_domain_policy_unavailable") from exc
            return json.loads(json.dumps(self._cache_payload, ensure_ascii=False))
        except OSError as exc:
            raise DomainOverrideStoreError("runtime_domain_policy_unavailable") from exc
        self._has_seen_store = True
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError) as exc:
            raise DomainOverrideStoreError("runtime_domain_policy_unavailable") from exc
        if not isinstance(payload, dict):
            raise DomainOverrideStoreError("runtime_domain_policy_invalid")
        version = payload.get("schema_version", 1)
        if type(version) is not int or version not in {1, self._schema_version}:
            raise DomainOverrideStoreError("runtime_domain_policy_invalid")
        for name in ("allow_domains", "block_domains"):
            values = payload.get(name)
            if not isinstance(values, list) or not all(
                isinstance(item, str) and rules.canonical_domain(item) for item in values
            ):
                raise DomainOverrideStoreError("runtime_domain_policy_invalid")
            if name == "allow_domains" and self._exact_allows:
                # Version 1 irreversibly removed the www prefix and allowed
                # suffix matches. No old allow can prove which host was reviewed.
                payload[name] = _dedupe_domains(values, exact=True) if version == 2 else []
            else:
                payload[name] = _dedupe_domains(values)
        payload["schema_version"] = self._schema_version
        if not isinstance(payload.get("audit_log"), list):
            payload["audit_log"] = []
        self._cache_payload = payload
        return json.loads(json.dumps(self._cache_payload, ensure_ascii=False))

    def _write_payload_locked(self, payload: dict[str, Any]) -> None:
        path = self._path
        path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = path.with_suffix(path.suffix + ".tmp")
        serialized = json.dumps(payload, ensure_ascii=False, indent=2)
        temp_path.write_text(serialized, encoding="utf-8")
        temp_path.replace(path)
        self._has_seen_store = True
        self._cache_payload = json.loads(json.dumps(payload, ensure_ascii=False))


_STORE: PolicyWallDomainOverrideStore | None = None
_PRINCIPAL_STORES: dict[tuple[Path, str], PolicyWallDomainOverrideStore] = {}
_STORE_LOCK = Lock()


def get_policy_wall_domain_override_store(*, principal_id: str | None = None) -> PolicyWallDomainOverrideStore:
    """Use authenticated task principal or explicitly server-verified principal.

    Callers outside a task scope must pass a principal verified by their entry
    point; never pass caller-supplied response metadata. Legacy CLI retains its
    original local store. Authenticated principals do not inherit global allows.
    """
    from aria.core.task_scope import active_task_scope, current_task_scope

    scope = current_task_scope()
    if scope is not None:
        if scope.closed or active_task_scope(scope.session_id) is not scope:
            raise DomainOverrideStoreError("runtime_domain_principal_scope_closed")
        if principal_id is not None and principal_id != scope.user_id:
            raise DomainOverrideStoreError("runtime_domain_principal_scope_mismatch")
        principal_id = scope.user_id
    if principal_id is not None and (
        not isinstance(principal_id, str) or not principal_id or principal_id.strip() != principal_id
    ):
        raise DomainOverrideStoreError("runtime_domain_principal_invalid")
    global _STORE  # noqa: PLW0603
    with _STORE_LOCK:
        if _STORE is None:
            _STORE = PolicyWallDomainOverrideStore()
        if principal_id is None:
            return _STORE
        key = hashlib.sha256(principal_id.encode("utf-8")).hexdigest()
        base = _STORE.path.parent.resolve()
        path = base / "by-principal" / key / "domain_overrides.json"
        if path.resolve() != path:
            raise DomainOverrideStoreError("runtime_domain_principal_path_invalid")
        cache_key = (base, key)
        if cache_key not in _PRINCIPAL_STORES:
            _PRINCIPAL_STORES[cache_key] = PolicyWallDomainOverrideStore(path, global_denies=_STORE)
        return _PRINCIPAL_STORES[cache_key]
