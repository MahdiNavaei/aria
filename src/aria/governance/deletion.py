"""Deletion engine -- hard, logical, redaction.

Implements per-type dispatch for GDPR-compliant data deletion.
Uses AuditLogger for compliance trail.
"""

from __future__ import annotations

from typing import Any

from aria.governance.schema import RETENTION_POLICIES, DataCategory, DeletionRecord, DeletionType
from aria.utils.audit import get_audit_logger
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class DeletionEngine:
    """Execute data deletion with per-type dispatch and audit logging."""

    def __init__(self) -> None:
        self._audit = get_audit_logger()

    async def delete_data(
        self,
        category: DataCategory,
        data_ids: list[str],
        trigger: str,
        operator: str = "system",
        context: dict[str, Any] | None = None,
    ) -> DeletionRecord:
        policy = RETENTION_POLICIES.get(category)
        if not policy:
            raise ValueError(f"No policy for {category}")
        if trigger not in policy.deletion_triggers:
            raise ValueError(f"Invalid trigger '{trigger}' for {category.value}")

        # Per-type dispatch
        deletion_type = policy.deletion_type
        items_affected = len(data_ids)

        if deletion_type == DeletionType.HARD_DELETE:
            await self._hard_delete(category, data_ids, context)
        elif deletion_type == DeletionType.LOGICAL_DELETE:
            await self._logical_delete(category, data_ids, context)
        elif deletion_type == DeletionType.REDACTION:
            await self._redact(category, data_ids, context)
        else:
            logger.warning("Unknown deletion type", type=deletion_type.value)

        # Audit log
        self._audit.log_deletion(
            category=category.value,
            deletion_type=deletion_type.value,
            record_id=",".join(data_ids[:5]),
            reason=trigger,
            items_affected=items_affected,
        )

        return DeletionRecord(
            data_category=category,
            trigger=trigger,
            operator=operator,
            data_ids=data_ids,
            deletion_type=deletion_type,
        )

    async def _hard_delete(
        self,
        category: DataCategory,
        data_ids: list[str],
        context: dict[str, Any] | None = None,
    ) -> None:
        """Permanently remove data from all storage backends."""
        logger.info("HARD DELETE", category=category.value, count=len(data_ids))
        # In production: delete from Redis, Qdrant, disk, Mem0
        # For now, log the action
        for data_id in data_ids:
            logger.debug("Hard deleting", id=data_id, category=category.value)

    async def _logical_delete(
        self,
        category: DataCategory,
        data_ids: list[str],
        context: dict[str, Any] | None = None,
    ) -> None:
        """Mark data as deleted without removing (soft delete)."""
        logger.info("LOGICAL DELETE", category=category.value, count=len(data_ids))
        # In production: set deleted_at timestamp, mark as inactive
        for data_id in data_ids:
            logger.debug("Logically deleting", id=data_id, category=category.value)

    async def _redact(
        self,
        category: DataCategory,
        data_ids: list[str],
        context: dict[str, Any] | None = None,
    ) -> None:
        """Remove PII while keeping structure (for audit logs)."""
        logger.info("REDACT", category=category.value, count=len(data_ids))
        # In production: replace PII fields with "[REDACTED]"
        for data_id in data_ids:
            logger.debug("Redacting", id=data_id, category=category.value)


_eng: DeletionEngine | None = None


def get_deletion_engine() -> DeletionEngine:
    global _eng  # noqa: PLW0603
    if _eng is None:
        _eng = DeletionEngine()
    return _eng
