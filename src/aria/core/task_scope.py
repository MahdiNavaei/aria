"""Task-local runtime resources for authenticated API runs.

This scope prevents browser/page/screenshot service reuse across API tasks in
one worker. It is not a host, desktop, network, or external-MCP sandbox.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any, TypeVar

from aria.utils.logging import get_logger

logger = get_logger(__name__)
T = TypeVar("T")
PROXY_LEASE_SERVICE = "scoped_connect_proxy_lease"
PREPARED_TEXT_FILL_SERVICE = "scoped_prepared_text_fill"
REVIEWED_FILL_READINESS_SERVICE = "reviewed_fill_readiness"


@dataclass(slots=True)
class TaskRuntimeScope:
    session_id: str
    user_id: str
    services: dict[str, Any] = field(default_factory=dict)
    hand_lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    closed: bool = False

    def service(self, name: str, factory: Callable[[], T]) -> T:
        if self.closed:
            raise RuntimeError("task_runtime_scope_closed")
        if name not in self.services:
            self.services[name] = factory()
        return self.services[name]


_current: ContextVar[TaskRuntimeScope | None] = ContextVar("aria_task_runtime_scope", default=None)
_active: dict[str, TaskRuntimeScope] = {}


def current_task_scope() -> TaskRuntimeScope | None:
    return _current.get()


def active_task_scope(session_id: str) -> TaskRuntimeScope | None:
    scope = _active.get(session_id)
    return scope if scope is not None and not scope.closed else None


@asynccontextmanager
async def task_runtime_scope(session_id: str, user_id: str) -> AsyncIterator[TaskRuntimeScope]:
    if not session_id or not user_id or session_id in _active or _current.get() is not None:
        raise RuntimeError("task_runtime_scope_unavailable")
    scope = TaskRuntimeScope(session_id=session_id, user_id=user_id)
    _active[session_id] = scope
    token = _current.set(scope)
    try:
        yield scope
    finally:
        # Revoke visibility before closing resources. Late descendants cannot
        # acquire new services or fall back to the process-global CLI services.
        scope.closed = True
        if _active.get(session_id) is scope:
            del _active[session_id]
        try:
            # Revoke any retained opt-in proxy before other task resources.
            proxy_lease = scope.services.get(PROXY_LEASE_SERVICE)
            if proxy_lease is not None:
                try:
                    await proxy_lease.close()
                except Exception as exc:
                    logger.warning("Task-local proxy cleanup failed", error_type=type(exc).__name__)
            prepared = scope.services.get(PREPARED_TEXT_FILL_SERVICE)
            if prepared is not None:
                try:
                    await prepared.close()
                except Exception as exc:
                    logger.warning("Task-local review cleanup failed", error_type=type(exc).__name__)
            hand = scope.services.get("hand")
            if hand is not None:
                try:
                    await hand.cleanup()
                except Exception as exc:
                    logger.warning("Task-local hand cleanup failed", error_type=type(exc).__name__)
            memory = scope.services.get("uiref_memory")
            if memory is not None:
                try:
                    memory.close()
                except Exception as exc:
                    logger.warning("Task-local UIRef cleanup failed", error_type=type(exc).__name__)
        finally:
            scope.services.clear()
            _current.reset(token)
