"""Security audit logging utilities."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class SecurityAuditEntry(BaseModel):
    """One immutable security audit event."""

    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    event_type: str
    actor: str | None = None
    resource: str | None = None
    outcome: str = "success"
    details: dict[str, Any] = Field(default_factory=dict)


class SecurityAuditLog:
    """Append-only JSONL audit log."""

    def __init__(self, path: str = "data/security/audit.jsonl") -> None:
        self._path = Path(path)
        self._path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, entry: SecurityAuditEntry) -> None:
        """Write one audit entry."""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry.model_dump(mode="json"), ensure_ascii=False) + "\n")

    def log(
        self,
        event_type: str,
        *,
        actor: str | None = None,
        resource: str | None = None,
        outcome: str = "success",
        details: dict[str, Any] | None = None,
    ) -> SecurityAuditEntry:
        """Create and persist one entry."""
        entry = SecurityAuditEntry(
            event_type=event_type,
            actor=actor,
            resource=resource,
            outcome=outcome,
            details=details or {},
        )
        self.write(entry)
        logger.info(
            "Security audit",
            event_type=entry.event_type,
            actor=entry.actor,
            resource=entry.resource,
            outcome=entry.outcome,
        )
        return entry


_audit_log: SecurityAuditLog | None = None


def get_security_audit_log() -> SecurityAuditLog:
    """Return process-wide audit log."""
    global _audit_log  # noqa: PLW0603
    if _audit_log is None:
        _audit_log = SecurityAuditLog()
    return _audit_log
