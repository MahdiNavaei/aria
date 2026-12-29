"""Tests for the RBAC system."""

from __future__ import annotations

import pytest

from aria.core.trust.rbac.audit import AccessAuditLog, AuditDecision, AuditEntry
from aria.core.trust.rbac.context import ContextManager, DataSourceTrust, TaskContext
from aria.core.trust.rbac.policy import PolicyDecision, PolicyEngine
from aria.core.trust.rbac.roles import (
    ASSISTANT_PERMISSIONS,
    EXECUTOR_PERMISSIONS,
    OBSERVER_PERMISSIONS,
    AgentRole,
    RolePermissions,
    get_role_permissions,
)


# ---------------------------------------------------------------------------
# TaskContext
# ---------------------------------------------------------------------------


def test_task_context_creation() -> None:
    ctx = TaskContext(
        user_id="u1", session_id="s1", task_id="t1",
        task_intent="Apply to job", task_type="job_apply",
    )
    assert ctx.is_active is True
    assert ctx.is_expired is False
    assert ctx.expires_at is not None


def test_task_context_permission() -> None:
    ctx = TaskContext(
        user_id="u1", session_id="s1", task_id="t1",
        task_intent="x", task_type="y",
    )
    ctx.granted_permissions.append("documents.read")
    assert ctx.has_permission("documents.read") is True
    assert ctx.has_permission("documents.write") is False


def test_task_context_denied_overrides() -> None:
    ctx = TaskContext(
        user_id="u1", session_id="s1", task_id="t1",
        task_intent="x", task_type="y",
    )
    ctx.granted_permissions.append("docs.read")
    ctx.denied_permissions.append("docs.read")
    assert ctx.has_permission("docs.read") is False


def test_task_context_revoke() -> None:
    ctx = TaskContext(
        user_id="u1", session_id="s1", task_id="t1",
        task_intent="x", task_type="y",
    )
    ctx.granted_permissions.append("docs.read")
    ctx.revoke("done")
    assert ctx.is_active is False
    assert ctx.has_permission("docs.read") is False
    assert ctx.revocation_reason == "done"


def test_task_context_extend() -> None:
    ctx = TaskContext(
        user_id="u1", session_id="s1", task_id="t1",
        task_intent="x", task_type="y",
    )
    old_expires = ctx.expires_at
    assert ctx.extend(60) is True
    assert ctx.expires_at is not None
    assert ctx.expires_at >= old_expires  # type: ignore[operator]


# ---------------------------------------------------------------------------
# ContextManager
# ---------------------------------------------------------------------------


def test_context_manager_create_and_get() -> None:
    mgr = ContextManager()
    ctx = mgr.create_context("u1", "s1", "t1", "intent", "type")
    assert mgr.get_context_for_task("t1") is ctx


def test_context_manager_replace_old_context() -> None:
    mgr = ContextManager()
    ctx1 = mgr.create_context("u1", "s1", "t1", "intent", "type")
    ctx2 = mgr.create_context("u1", "s1", "t1", "new intent", "type")
    assert ctx1.is_active is False
    assert mgr.get_context_for_task("t1") is ctx2


# ---------------------------------------------------------------------------
# RolePermissions
# ---------------------------------------------------------------------------


def test_observer_read_only() -> None:
    rp = OBSERVER_PERMISSIONS
    assert rp.can_perform("user_data", "read") is True
    assert rp.can_perform("user_data", "delete") is False
    assert rp.can_perform("credentials", "read") is False


def test_assistant_limited_access() -> None:
    rp = ASSISTANT_PERMISSIONS
    assert rp.can_perform("job_listings", "read") is True
    assert rp.can_perform("job_listings", "create") is True
    assert rp.can_perform("applications", "submit") is False  # explicitly denied


def test_executor_can_submit() -> None:
    rp = EXECUTOR_PERMISSIONS
    assert rp.can_perform("applications", "submit") is True
    assert rp.can_perform("credentials", "delete") is False


def test_wildcard_matching() -> None:
    rp = RolePermissions(role=AgentRole.ADMIN, allowed=["*.*"])
    assert rp.can_perform("anything", "read") is True
    assert rp.can_perform("foo", "bar") is True


def test_get_role_permissions() -> None:
    assert get_role_permissions(AgentRole.OBSERVER).role == AgentRole.OBSERVER


# ---------------------------------------------------------------------------
# AuditLog
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_audit_log_basic() -> None:
    log = AccessAuditLog(max_entries=100)
    entry = AuditEntry(
        context_id="c1", resource="docs", action="read",
        decision=AuditDecision.ALLOW, role="observer",
        trust_level="medium", reason="ok",
    )
    await log.log(entry)
    assert len(log.get_recent()) == 1
    assert log.get_for_context("c1") == [entry]


@pytest.mark.asyncio
async def test_audit_log_summary() -> None:
    log = AccessAuditLog()
    for _ in range(3):
        await log.log(AuditEntry(
            context_id="c1", resource="r", action="a",
            decision=AuditDecision.ALLOW, role="x", trust_level="m", reason="y",
        ))
    await log.log(AuditEntry(
        context_id="c2", resource="r", action="a",
        decision=AuditDecision.DENY, role="x", trust_level="m", reason="y",
    ))
    summary = log.get_summary()
    assert summary["total"] == 4
    assert summary["by_decision"]["allow"] == 3
    assert summary["by_decision"]["deny"] == 1


# ---------------------------------------------------------------------------
# PolicyEngine (integration)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_policy_engine_allow() -> None:
    # Reset singletons for isolation
    import aria.core.trust.rbac.policy as _pm
    import aria.core.trust.rbac.audit as _am
    import aria.core.trust.envelope as _em
    _pm._policy_engine = None
    _am._audit_log = None
    _em._trust_envelope = None

    engine = PolicyEngine()
    ctx = TaskContext(
        user_id="u1", session_id="s1", task_id="t1",
        task_intent="search jobs", task_type="job_search",
    )
    policy = await engine.evaluate(ctx, "job_listings", "read", role=AgentRole.OBSERVER)
    assert policy.decision == PolicyDecision.ALLOW


@pytest.mark.asyncio
async def test_policy_engine_deny_by_role() -> None:
    import aria.core.trust.rbac.policy as _pm
    import aria.core.trust.rbac.audit as _am
    import aria.core.trust.envelope as _em
    _pm._policy_engine = None
    _am._audit_log = None
    _em._trust_envelope = None

    engine = PolicyEngine()
    ctx = TaskContext(
        user_id="u1", session_id="s1", task_id="t2",
        task_intent="delete", task_type="admin",
    )
    policy = await engine.evaluate(ctx, "credentials", "read", role=AgentRole.OBSERVER)
    assert policy.decision == PolicyDecision.DENY


@pytest.mark.asyncio
async def test_policy_engine_deny_always_deny() -> None:
    import aria.core.trust.rbac.policy as _pm
    import aria.core.trust.rbac.audit as _am
    import aria.core.trust.envelope as _em
    _pm._policy_engine = None
    _am._audit_log = None
    _em._trust_envelope = None

    engine = PolicyEngine()
    ctx = TaskContext(
        user_id="u1", session_id="s1", task_id="t3",
        task_intent="x", task_type="admin",
    )
    policy = await engine.evaluate(ctx, "credentials", "delete", role=AgentRole.ADMIN)
    assert policy.decision == PolicyDecision.DENY


@pytest.mark.asyncio
async def test_policy_engine_revoked_context() -> None:
    import aria.core.trust.rbac.policy as _pm
    import aria.core.trust.rbac.audit as _am
    import aria.core.trust.envelope as _em
    _pm._policy_engine = None
    _am._audit_log = None
    _em._trust_envelope = None

    engine = PolicyEngine()
    ctx = TaskContext(
        user_id="u1", session_id="s1", task_id="t4",
        task_intent="x", task_type="y",
    )
    ctx.revoke("done")
    policy = await engine.evaluate(ctx, "docs", "read", role=AgentRole.OBSERVER)
    assert policy.decision == PolicyDecision.DENY
