"""Task context for RBAC permission decisions."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class DataSourceTrust(str, Enum):
    AUTHENTICATED_USER = "authenticated_user"
    USER_DOCUMENT = "user_document"
    EXTERNAL_API = "external_api"
    UNTRUSTED = "untrusted"


class PermissionScope(str, Enum):
    TASK = "task"
    SESSION = "session"
    CONVERSATION = "conversation"
    TIME_BOUNDED = "time_bounded"


class TaskContext(BaseModel):
    """Context bound to a single task execution.

    Permissions are scoped to this context and automatically
    expire when it ends or times out.
    """

    context_id: str = Field(default_factory=lambda: str(uuid4()))

    user_id: str
    session_id: str
    task_id: str
    task_intent: str
    task_type: str

    instruction_source: DataSourceTrust = DataSourceTrust.AUTHENTICATED_USER
    scope: PermissionScope = PermissionScope.TASK

    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    expires_at: datetime | None = None
    max_duration_minutes: int = 30

    granted_permissions: list[str] = Field(default_factory=list)
    denied_permissions: list[str] = Field(default_factory=list)

    allowed_domains: list[str] = Field(default_factory=list)
    allowed_capabilities: list[str] = Field(default_factory=list)
    data_access_scope: dict[str, list[str]] = Field(default_factory=dict)

    is_active: bool = True
    completed_at: datetime | None = None
    revocation_reason: str | None = None

    def model_post_init(self, __context: Any) -> None:
        if self.expires_at is None:
            self.expires_at = self.created_at + timedelta(minutes=self.max_duration_minutes)

    @property
    def is_expired(self) -> bool:
        if self.expires_at:
            return datetime.now(UTC) > self.expires_at
        return False

    @property
    def remaining_time(self) -> timedelta | None:
        if self.expires_at:
            remaining = self.expires_at - datetime.now(UTC)
            return remaining if remaining.total_seconds() > 0 else timedelta(0)
        return None

    def has_permission(self, permission: str) -> bool:
        if not self.is_active or self.is_expired:
            return False
        if permission in self.denied_permissions:
            return False
        return permission in self.granted_permissions

    def revoke(self, reason: str = "task_completed") -> None:
        self.is_active = False
        self.completed_at = datetime.now(UTC)
        self.revocation_reason = reason
        self.granted_permissions = []

    def extend(self, minutes: int) -> bool:
        if not self.is_active:
            return False
        max_lifetime = timedelta(hours=2)
        new_expires = datetime.now(UTC) + timedelta(minutes=minutes)
        max_allowed = self.created_at + max_lifetime
        self.expires_at = min(new_expires, max_allowed)
        return True


class ContextManager:
    """Manage active TaskContexts."""

    def __init__(self) -> None:
        self._active: dict[str, TaskContext] = {}
        self._by_task: dict[str, str] = {}

    def create_context(
        self,
        user_id: str,
        session_id: str,
        task_id: str,
        task_intent: str,
        task_type: str,
        instruction_source: DataSourceTrust = DataSourceTrust.AUTHENTICATED_USER,
    ) -> TaskContext:
        if task_id in self._by_task:
            old_id = self._by_task[task_id]
            old = self._active.get(old_id)
            if old and old.is_active:
                old.revoke("replaced_by_new_context")

        ctx = TaskContext(
            user_id=user_id,
            session_id=session_id,
            task_id=task_id,
            task_intent=task_intent,
            task_type=task_type,
            instruction_source=instruction_source,
        )
        self._active[ctx.context_id] = ctx
        self._by_task[task_id] = ctx.context_id
        return ctx

    def get_context(self, context_id: str) -> TaskContext | None:
        ctx = self._active.get(context_id)
        if ctx and ctx.is_expired and ctx.is_active:
            ctx.revoke("expired")
        return ctx

    def get_context_for_task(self, task_id: str) -> TaskContext | None:
        cid = self._by_task.get(task_id)
        return self.get_context(cid) if cid else None

    def cleanup_expired(self) -> int:
        revoked = 0
        for ctx in self._active.values():
            if ctx.is_expired and ctx.is_active:
                ctx.revoke("expired")
                revoked += 1
        return revoked


_context_manager: ContextManager | None = None


def get_context_manager() -> ContextManager:
    global _context_manager  # noqa: PLW0603
    if _context_manager is None:
        _context_manager = ContextManager()
    return _context_manager
