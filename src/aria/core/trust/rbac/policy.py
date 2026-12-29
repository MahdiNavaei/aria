"""Permission policy engine — combines role + trust + source + rules."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from aria.core.trust.envelope import TrustLevel, get_trust_envelope
from aria.core.trust.rbac.audit import AuditDecision, AuditEntry, get_audit_log
from aria.core.trust.rbac.context import DataSourceTrust, TaskContext, get_context_manager
from aria.core.trust.rbac.roles import ActionType, AgentRole, get_role_permissions
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class PolicyDecision(str, Enum):
    ALLOW = "allow"
    DENY = "deny"
    REQUIRE_CONFIRMATION = "require_confirmation"
    ESCALATE = "escalate"


class PermissionPolicy(BaseModel):
    policy_id: str = Field(default_factory=lambda: str(uuid4()))
    context_id: str
    resource: str
    action: str
    capability: str | None = None

    role: AgentRole
    trust_level: TrustLevel
    data_source: DataSourceTrust

    decision: PolicyDecision
    reason: str
    constraints: list[str] = Field(default_factory=list)

    evaluated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    valid_until: datetime | None = None


class PolicyEngine:
    """Central RBAC policy engine."""

    def __init__(self) -> None:
        self._audit_log = get_audit_log()
        self._rules = self._load_rules()

    @staticmethod
    def _load_rules() -> dict[str, Any]:
        return {
            "trust_restrictions": {
                TrustLevel.LOW: {"blocked_actions": [ActionType.SUBMIT, ActionType.DELETE, ActionType.EXECUTE], "max_actions_per_minute": 10},
                TrustLevel.MEDIUM: {"require_confirmation": [ActionType.SUBMIT], "max_actions_per_minute": 30},
                TrustLevel.HIGH: {"require_confirmation": [], "max_actions_per_minute": 60},
            },
            "source_restrictions": {
                DataSourceTrust.UNTRUSTED: {"blocked_actions": [ActionType.SUBMIT, ActionType.DELETE], "require_confirmation": [ActionType.CREATE, ActionType.UPDATE]},
                DataSourceTrust.EXTERNAL_API: {"require_confirmation": [ActionType.SUBMIT]},
            },
            "always_confirm": ["applications.submit", "credentials.update", "*.delete"],
            "always_deny": ["credentials.delete", "system.delete"],
        }

    async def evaluate(
        self,
        context: TaskContext,
        resource: str,
        action: str,
        role: AgentRole | None = None,
        capability: str | None = None,
    ) -> PermissionPolicy:
        trust_level = get_trust_envelope().level
        if role is None:
            role = self._infer_role(context, trust_level)
        perm_key = f"{resource}.{action}"

        # 1 — context validity
        if not context.is_active:
            return await self._decide(context, resource, action, capability, role, trust_level, PolicyDecision.DENY, "TaskContext is not active")
        if context.is_expired:
            return await self._decide(context, resource, action, capability, role, trust_level, PolicyDecision.DENY, "TaskContext has expired")

        # 2 — always deny
        for pattern in self._rules["always_deny"]:
            if self._matches(perm_key, pattern):
                return await self._decide(context, resource, action, capability, role, trust_level, PolicyDecision.DENY, f"Blocked by global rule: {pattern}")

        # 3 — role base
        rp = get_role_permissions(role)
        if not rp.can_perform(resource, action):
            return await self._decide(context, resource, action, capability, role, trust_level, PolicyDecision.DENY, f"Role {role.value} cannot {action} on {resource}")

        # 4 — trust restrictions
        trust_rules = self._rules["trust_restrictions"].get(trust_level, {})
        if self._action_in_list(action, trust_rules.get("blocked_actions", [])):
            return await self._decide(context, resource, action, capability, role, trust_level, PolicyDecision.DENY, f"Action {action} blocked at trust {trust_level.value}")

        # 5 — source restrictions
        src_rules = self._rules["source_restrictions"].get(context.instruction_source, {})
        if self._action_in_list(action, src_rules.get("blocked_actions", [])):
            return await self._decide(context, resource, action, capability, role, trust_level, PolicyDecision.DENY, f"Action {action} blocked for source {context.instruction_source.value}")

        # 6 — confirmation
        reasons: list[str] = []
        for pat in self._rules["always_confirm"]:
            if self._matches(perm_key, pat):
                reasons.append(f"global:{pat}")
        if perm_key in rp.require_confirmation_for:
            reasons.append(f"role:{role.value}")
        if self._action_in_list(action, trust_rules.get("require_confirmation", [])):
            reasons.append(f"trust:{trust_level.value}")
        if self._action_in_list(action, src_rules.get("require_confirmation", [])):
            reasons.append(f"source:{context.instruction_source.value}")
        if reasons:
            return await self._decide(context, resource, action, capability, role, trust_level, PolicyDecision.REQUIRE_CONFIRMATION, f"Confirmation required: {', '.join(reasons)}", reasons)

        # 7 — allow
        if perm_key not in context.granted_permissions:
            context.granted_permissions.append(perm_key)
        return await self._decide(context, resource, action, capability, role, trust_level, PolicyDecision.ALLOW, "All checks passed")

    # -- helpers ------------------------------------------------------------

    async def _decide(
        self,
        ctx: TaskContext,
        resource: str,
        action: str,
        capability: str | None,
        role: AgentRole,
        trust: TrustLevel,
        decision: PolicyDecision,
        reason: str,
        constraints: list[str] | None = None,
    ) -> PermissionPolicy:
        policy = PermissionPolicy(
            context_id=ctx.context_id,
            resource=resource,
            action=action,
            capability=capability,
            role=role,
            trust_level=trust,
            data_source=ctx.instruction_source,
            decision=decision,
            reason=reason,
            constraints=constraints or [],
            valid_until=ctx.expires_at,
        )
        try:
            await self._audit_log.log(AuditEntry(
                context_id=ctx.context_id,
                resource=resource,
                action=action,
                capability=capability,
                decision=AuditDecision(decision.value),
                role=role.value,
                trust_level=trust.value,
                reason=reason,
            ))
        except Exception as exc:  # noqa: BLE001
            logger.warning("Audit log failed", error=str(exc))
        return policy

    @staticmethod
    def _infer_role(ctx: TaskContext, trust: TrustLevel) -> AgentRole:
        if trust == TrustLevel.LOW:
            return AgentRole.OBSERVER
        tt = ctx.task_type.lower()
        if "apply" in tt or "submit" in tt:
            return AgentRole.EXECUTOR if trust == TrustLevel.HIGH else AgentRole.ASSISTANT
        if "search" in tt or "browse" in tt or "read" in tt:
            return AgentRole.OBSERVER
        return AgentRole.ASSISTANT

    @staticmethod
    def _matches(perm: str, pattern: str) -> bool:
        if pattern == "*.*":
            return True
        if pattern.endswith(".*"):
            return perm.startswith(pattern[:-2])
        if pattern.startswith("*."):
            return perm.endswith(pattern[1:])
        return perm == pattern

    @staticmethod
    def _action_in_list(action: str, actions: list[Any]) -> bool:
        try:
            return ActionType(action) in actions
        except ValueError:
            return False


_policy_engine: PolicyEngine | None = None


def get_policy_engine() -> PolicyEngine:
    global _policy_engine  # noqa: PLW0603
    if _policy_engine is None:
        _policy_engine = PolicyEngine()
    return _policy_engine
