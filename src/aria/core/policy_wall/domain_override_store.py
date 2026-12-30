"""Runtime domain override store for policy wall HITL approvals/blocks."""

from __future__ import annotations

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


def _normalize_domain(value: str | None) -> str:
    raw = str(value or "").strip()
    if not raw:
        return ""
    domain = rules.canonical_domain(raw)
    return str(domain or "").strip().lower().removeprefix("www.")


def _dedupe_domains(values: list[str]) -> list[str]:
    seen: set[str] = set()
    output: list[str] = []
    for item in values:
        domain = _normalize_domain(item)
        if not domain or domain in seen:
            continue
        seen.add(domain)
        output.append(domain)
    return output


@dataclass(frozen=True, slots=True)
class DomainOverrideSnapshot:
    allow_domains: list[str]
    block_domains: list[str]


class DomainOverrideStoreError(RuntimeError):
    """The persisted domain policy cannot be safely read."""


class PolicyWallDomainOverrideStore:
    """Small JSON-backed store for runtime user-approved domain overrides."""

    def __init__(self, path: Path | None = None) -> None:
        self._path = path or _default_store_path()
        self._lock = Lock()
        self._has_seen_store = False
        self._cache_payload: dict[str, Any] = {
            "schema_version": 1,
            "allow_domains": [],
            "block_domains": [],
            "audit_log": [],
        }

    @property
    def path(self) -> Path:
        return self._path

    def snapshot(self) -> DomainOverrideSnapshot:
        payload = self._read_payload()
        return DomainOverrideSnapshot(
            allow_domains=list(payload.get("allow_domains") or []),
            block_domains=list(payload.get("block_domains") or []),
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
        domain = _normalize_domain(domain_or_url)
        if not domain:
            return False
        with self._lock:
            payload = self._read_payload_locked()
            allow_domains = _dedupe_domains(list(payload.get("allow_domains") or []))
            block_domains = _dedupe_domains(list(payload.get("block_domains") or []))
            changed = False
            if decision == "allow":
                if domain not in allow_domains:
                    allow_domains.append(domain)
                    changed = True
                if domain in block_domains:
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

            payload["schema_version"] = 1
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
        domain = _normalize_domain(domain_or_url)
        if not domain:
            return False
        with self._lock:
            payload = self._read_payload_locked()
            allow_domains = _dedupe_domains(list(payload.get("allow_domains") or []))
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

            payload["schema_version"] = 1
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
        if not isinstance(payload, dict) or payload.get("schema_version", 1) != 1:
            raise DomainOverrideStoreError("runtime_domain_policy_invalid")
        for name in ("allow_domains", "block_domains"):
            values = payload.get(name)
            if not isinstance(values, list) or not all(
                isinstance(item, str) and rules.canonical_domain(item) for item in values
            ):
                raise DomainOverrideStoreError("runtime_domain_policy_invalid")
            payload[name] = _dedupe_domains(values)
        payload.setdefault("schema_version", 1)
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


def get_policy_wall_domain_override_store() -> PolicyWallDomainOverrideStore:
    global _STORE  # noqa: PLW0603
    if _STORE is None:
        _STORE = PolicyWallDomainOverrideStore()
    return _STORE
