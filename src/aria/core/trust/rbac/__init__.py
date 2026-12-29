"""RBAC (Role-Based Access Control) for ARIA AI Agent."""

from __future__ import annotations

from aria.core.trust.rbac.audit import AccessAuditLog, AuditDecision, AuditEntry, get_audit_log
from aria.core.trust.rbac.context import (
    ContextManager,
    DataSourceTrust,
    PermissionScope,
    TaskContext,
    get_context_manager,
)
from aria.core.trust.rbac.policy import (
    PermissionPolicy,
    PolicyDecision,
    PolicyEngine,
    get_policy_engine,
)
from aria.core.trust.rbac.roles import (
    ROLE_DEFINITIONS,
    AgentRole,
    RolePermissions,
    get_role_permissions,
)

__all__ = [
    "AccessAuditLog",
    "AgentRole",
    "AuditDecision",
    "AuditEntry",
    "ContextManager",
    "DataSourceTrust",
    "PermissionPolicy",
    "PermissionScope",
    "PolicyDecision",
    "PolicyEngine",
    "ROLE_DEFINITIONS",
    "RolePermissions",
    "TaskContext",
    "get_audit_log",
    "get_context_manager",
    "get_policy_engine",
    "get_role_permissions",
]
