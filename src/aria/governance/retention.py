"""Retention manager — tracks windows and triggers deletion."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from aria.governance.schema import RETENTION_POLICIES, DataCategory


class RetentionManager:
    def check_expiry(self, category: DataCategory, created_at: datetime, context: dict[str, Any] | None = None) -> bool:
        ctx = context or {}
        policy = RETENTION_POLICIES.get(category)
        if not policy:
            return False
        if policy.retention_while_active and ctx.get("is_active", False):
            return False
        if policy.retention_window_days:
            return (datetime.now(UTC) - created_at) > timedelta(days=policy.retention_window_days)
        return False

    def get_triggers(self, category: DataCategory) -> list[str]:
        policy = RETENTION_POLICIES.get(category)
        return policy.deletion_triggers if policy else []


_mgr: RetentionManager | None = None


def get_retention_manager() -> RetentionManager:
    global _mgr  # noqa: PLW0603
    if _mgr is None:
        _mgr = RetentionManager()
    return _mgr
