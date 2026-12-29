"""Access audit log for RBAC decisions."""

from __future__ import annotations

from collections import deque
from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class AuditDecision(str, Enum):
    ALLOW = "allow"
    DENY = "deny"
    REQUIRE_CONFIRMATION = "require_confirmation"
    ESCALATE = "escalate"


class AuditEntry(BaseModel):
    entry_id: str = Field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))

    context_id: str
    resource: str
    action: str
    capability: str | None = None

    decision: AuditDecision
    role: str
    trust_level: str
    reason: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class AccessAuditLog:
    """In-memory ring-buffer audit log."""

    def __init__(self, max_entries: int = 10_000) -> None:
        self._entries: deque[AuditEntry] = deque(maxlen=max_entries)
        self._by_context: dict[str, list[AuditEntry]] = {}

    async def log(self, entry: AuditEntry) -> None:
        self._entries.append(entry)
        self._by_context.setdefault(entry.context_id, []).append(entry)
        logger.info(
            "RBAC audit",
            entry_id=entry.entry_id,
            decision=entry.decision.value,
            resource=entry.resource,
            action=entry.action,
            reason=entry.reason[:100],
        )

    def get_recent(self, count: int = 100) -> list[AuditEntry]:
        return list(self._entries)[-count:]

    def get_for_context(self, context_id: str) -> list[AuditEntry]:
        return self._by_context.get(context_id, [])

    def get_denials(self) -> list[AuditEntry]:
        return [e for e in self._entries if e.decision == AuditDecision.DENY]

    def get_summary(self) -> dict[str, Any]:
        if not self._entries:
            return {"total": 0, "by_decision": {}}
        by_decision: dict[str, int] = {}
        for e in self._entries:
            by_decision[e.decision.value] = by_decision.get(e.decision.value, 0) + 1
        return {"total": len(self._entries), "by_decision": by_decision, "unique_contexts": len(self._by_context)}


_audit_log: AccessAuditLog | None = None


def get_audit_log() -> AccessAuditLog:
    global _audit_log  # noqa: PLW0603
    if _audit_log is None:
        _audit_log = AccessAuditLog()
    return _audit_log
