"""Data Governance schema — categories, retention, deletion."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class DataCategory(str, Enum):
    USER_PROVIDED = "user_provided"
    CREDENTIALS_SECRETS = "credentials_secrets"
    EXECUTION_ARTIFACTS = "execution_artifacts"
    MEMORY_LEARNED = "memory_learned"
    LOGS_AUDIT = "logs_audit"
    SYSTEM_METADATA = "system_metadata"


class DeletionType(str, Enum):
    HARD_DELETE = "hard_delete"
    LOGICAL_DELETE = "logical_delete"
    REDACTION = "redaction"


class RetentionPolicy(BaseModel):
    category: DataCategory
    retention_window_days: int | None = None
    retention_while_active: bool = False
    deletion_type: DeletionType
    deletion_triggers: list[str]
    audit_required: bool = True


class DeletionRecord(BaseModel):
    deletion_id: str = Field(default_factory=lambda: f"del-{uuid4().hex[:12]}")
    data_category: DataCategory
    trigger: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    operator: str = "system"
    data_ids: list[str] = Field(default_factory=list)
    deletion_type: DeletionType
    audit_log_id: str | None = None


RETENTION_POLICIES: dict[DataCategory, RetentionPolicy] = {
    DataCategory.USER_PROVIDED: RetentionPolicy(
        category=DataCategory.USER_PROVIDED, retention_while_active=True,
        deletion_type=DeletionType.HARD_DELETE,
        deletion_triggers=["user_deletion_request", "account_closure", "explicit_replacement"],
    ),
    DataCategory.CREDENTIALS_SECRETS: RetentionPolicy(
        category=DataCategory.CREDENTIALS_SECRETS,
        deletion_type=DeletionType.HARD_DELETE,
        deletion_triggers=["ttl_expiry", "manual_revoke", "suspected_compromise"],
    ),
    DataCategory.EXECUTION_ARTIFACTS: RetentionPolicy(
        category=DataCategory.EXECUTION_ARTIFACTS, retention_window_days=30,
        deletion_type=DeletionType.LOGICAL_DELETE,
        deletion_triggers=["task_completion_grace_period", "user_purge", "storage_pressure"],
    ),
    DataCategory.MEMORY_LEARNED: RetentionPolicy(
        category=DataCategory.MEMORY_LEARNED, retention_while_active=True,
        deletion_type=DeletionType.LOGICAL_DELETE,
        deletion_triggers=["forgetting_decision", "user_triggered_purge", "model_deprecation"],
    ),
    DataCategory.LOGS_AUDIT: RetentionPolicy(
        category=DataCategory.LOGS_AUDIT, retention_window_days=365,
        deletion_type=DeletionType.REDACTION,
        deletion_triggers=["legal_expiry_window", "explicit_compliance_rule"],
    ),
    DataCategory.SYSTEM_METADATA: RetentionPolicy(
        category=DataCategory.SYSTEM_METADATA,
        deletion_type=DeletionType.HARD_DELETE,
        deletion_triggers=["version_deprecation", "environment_teardown"],
        audit_required=False,
    ),
}
