"""Shared AuditLogger for compliance audit trail.

Append-only JSON audit log used by ownership, decay, and governance modules.
Based on APAAI Protocol (Action-Policy-Evidence) pattern.

Writes to data/audit/ directory with daily rotation.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from aria.utils.logging import get_logger

logger = get_logger(__name__)

DEFAULT_AUDIT_DIR = "data/audit"


class AuditLogger:
    """Append-only JSON audit logger for compliance.

    Each entry records: who, what, when, why, evidence.
    """

    def __init__(self, audit_dir: str = DEFAULT_AUDIT_DIR) -> None:
        self._dir = Path(audit_dir)
        self._dir.mkdir(parents=True, exist_ok=True)

    def _get_log_path(self) -> Path:
        """Get today's audit log file path."""
        date_str = datetime.now(UTC).strftime("%Y-%m-%d")
        return self._dir / f"audit_{date_str}.jsonl"

    def _append(self, entry: dict[str, Any]) -> None:
        """Append an entry to today's audit log."""
        entry["timestamp"] = datetime.now(UTC).isoformat()
        path = self._get_log_path()
        try:
            with path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(entry, default=str, ensure_ascii=False) + "\n")
        except OSError as exc:
            logger.warning("Audit log write failed", error=str(exc))

    def log_ownership(
        self,
        failure_id: str,
        owner_layer: str,
        recovery_strategy: str,
        resolved: bool,
        details: dict[str, Any] | None = None,
    ) -> None:
        """Log a failure ownership assignment."""
        self._append({
            "type": "ownership",
            "failure_id": failure_id,
            "owner_layer": owner_layer,
            "recovery_strategy": recovery_strategy,
            "resolved": resolved,
            "details": details or {},
        })

    def log_forgetting(
        self,
        category: str,
        trigger: str,
        action: str,
        unit_id: str = "",
        reversible: bool = True,
    ) -> None:
        """Log a knowledge forgetting action."""
        self._append({
            "type": "forgetting",
            "category": category,
            "trigger": trigger,
            "action": action,
            "unit_id": unit_id,
            "reversible": reversible,
        })

    def log_deletion(
        self,
        category: str,
        deletion_type: str,
        record_id: str = "",
        reason: str = "",
        items_affected: int = 0,
    ) -> None:
        """Log a data deletion action."""
        self._append({
            "type": "deletion",
            "category": category,
            "deletion_type": deletion_type,
            "record_id": record_id,
            "reason": reason,
            "items_affected": items_affected,
        })

    def log_compliance(
        self,
        article: str,
        action: str,
        status: str = "compliant",
        details: dict[str, Any] | None = None,
    ) -> None:
        """Log a GDPR compliance action."""
        self._append({
            "type": "compliance",
            "article": article,
            "action": action,
            "status": status,
            "details": details or {},
        })

    def get_audit_trail(
        self,
        hours: int = 24,
        audit_type: str | None = None,
    ) -> list[dict[str, Any]]:
        """Retrieve recent audit entries."""
        entries: list[dict[str, Any]] = []
        cutoff = datetime.now(UTC).isoformat()

        # Read recent log files
        for path in sorted(self._dir.glob("audit_*.jsonl"), reverse=True):
            try:
                for line in path.read_text(encoding="utf-8").strip().split("\n"):
                    if not line:
                        continue
                    entry = json.loads(line)
                    if audit_type and entry.get("type") != audit_type:
                        continue
                    entries.append(entry)
            except (json.JSONDecodeError, OSError):
                continue
            # Only read last 2 files max for performance
            if len(entries) > 500:
                break

        return entries[:500]


# Singleton
_audit_logger: AuditLogger | None = None


def get_audit_logger() -> AuditLogger:
    """Get the shared audit logger singleton."""
    global _audit_logger  # noqa: PLW0603
    if _audit_logger is None:
        _audit_logger = AuditLogger()
    return _audit_logger
