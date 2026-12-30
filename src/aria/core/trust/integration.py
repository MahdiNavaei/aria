"""Trust integration hooks for Brain and Hand."""

from __future__ import annotations

from typing import Any

from aria.core.task_scope import active_task_scope, current_task_scope
from aria.core.trust.constraints import ActionCategory, get_learning_constraints_for_level
from aria.core.trust.envelope import get_trust_envelope
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class TrustGate:
    """Check trust constraints before execution or learning."""

    @staticmethod
    async def check_execution(
        capability: str,
        parameters: dict[str, Any],
        context: dict[str, Any],
    ) -> tuple[bool, str | None]:
        """Return ``(allowed, reason_if_blocked)``."""
        scope = current_task_scope()
        if scope is not None and active_task_scope(scope.session_id) is not scope:
            return False, "Task runtime scope is invalid"
        envelope = get_trust_envelope()
        constraints = envelope.get_constraints()

        if constraints.is_capability_blocked(capability):
            return False, f"Capability {capability} blocked at trust level {envelope.level.value}"

        # No approval (including a genuine legacy one) overrides dry-run.
        if constraints.dry_run_mode:
            read_only_prefixes = ("eye.", "web.navigate", "web.read", "memory.")
            if not any(capability.startswith(p) for p in read_only_prefixes):
                return False, f"Dry-run mode active at trust level {envelope.level.value}"

        if constraints.should_ask_human(capability):
            if scope is not None:
                # The authenticated path needs a trusted, exact, one-use
                # grant, not generic state or caller-supplied preferences.
                return False, f"Human confirmation required for {capability} at trust level {envelope.level.value}"
            scoped_approved = bool(context.get("phase2_approved", False))
            approved_capability = str(context.get("approved_capability") or "").strip()
            approved_step_id = str(context.get("approved_step_id") or "").strip()
            runtime_step_id = str(context.get("step_id") or "").strip()
            approval_nonce = str(context.get("approval_nonce") or "").strip()
            approval_scope_valid = bool(
                scoped_approved
                and (not approved_capability or approved_capability == capability)
                and (not approved_step_id or not runtime_step_id or approved_step_id == runtime_step_id)
            )
            if approval_scope_valid:
                logger.info(
                    "Trust gate bypassed by scoped HITL approval",
                    capability=capability,
                    approved_step_id=approved_step_id or None,
                    approval_nonce=approval_nonce or None,
                )
                return True, None

            prefs = context.get("user_preferences") if isinstance(context.get("user_preferences"), dict) else {}
            auto_approve = bool(prefs.get("auto_approve", False)) or bool(context.get("automation_mode", False))
            if auto_approve:
                logger.info("Auto-approving trust HITL requirement", capability=capability)
            else:
                return False, f"Human confirmation required for {capability} at trust level {envelope.level.value}"

        return True, None

    @staticmethod
    async def check_reviewed_fill(proof: Any) -> tuple[bool, str | None]:
        """Only exact, current typed review clears the trust confirmation."""
        from aria.core.hand.guards.reviewed_fill_readiness import ReviewedFillReadiness  # noqa: PLC0415

        if type(proof) is not ReviewedFillReadiness or not await proof.validate_current():
            return False, "Exact reviewed fill is not ready"
        envelope = get_trust_envelope()
        constraints = envelope.get_constraints()
        if constraints.is_capability_blocked("web.fill") or constraints.dry_run_mode:
            return False, "Reviewed fill forbidden by current trust constraints"
        if not constraints.is_allowed(ActionCategory.REVERSIBLE):
            return False, "Reviewed fill forbidden by current trust category"
        if not await proof.validate_current():
            return False, "Exact reviewed fill is no longer ready"
        return True, None

    @staticmethod
    async def check_learning(
        artifact_type: str,
        source_trace_id: str,
    ) -> tuple[bool, str | None]:
        envelope = get_trust_envelope()
        lc = get_learning_constraints_for_level(envelope.level)

        if artifact_type == "skill" and not lc.allow_skill_learning:
            return False, f"Skill learning disabled at trust level {envelope.level.value}"
        if artifact_type == "policy" and not lc.allow_policy_learning:
            return False, f"Policy learning disabled at trust level {envelope.level.value}"
        if artifact_type == "uiref" and not lc.allow_uiref_learning:
            return False, f"UIRef learning disabled at trust level {envelope.level.value}"

        return True, None

    @staticmethod
    def get_hitl_required_actions() -> list[str]:
        envelope = get_trust_envelope()
        constraints = envelope.get_constraints()
        actions: list[str] = []
        for category in constraints.require_human_for:
            if category == ActionCategory.IRREVERSIBLE:
                actions.extend(["web.submit", "job.apply", "job.submit_form"])
            elif category == ActionCategory.FINANCIAL:
                actions.extend(["payment.submit", "billing.update"])
            elif category == ActionCategory.DESTRUCTIVE:
                actions.extend(["desktop.delete", "account.delete"])
            elif category == ActionCategory.REVERSIBLE:
                actions.extend(["web.click", "web.fill", "desktop.click"])
        return actions


class TrustAwareExecution:
    """Async context manager that checks trust before execution.

    Usage::

        async with TrustAwareExecution("web.click", params) as gate:
            if gate.allowed:
                ...
    """

    def __init__(
        self,
        capability: str,
        parameters: dict[str, Any],
        context: dict[str, Any] | None = None,
    ) -> None:
        self.capability = capability
        self.parameters = parameters
        self.context = context or {}
        self.allowed = False
        self.block_reason: str | None = None

    async def __aenter__(self) -> TrustAwareExecution:
        self.allowed, self.block_reason = await TrustGate.check_execution(
            self.capability, self.parameters, self.context,
        )
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: Any,
    ) -> None:
        envelope = get_trust_envelope()
        if exc_type is not None:
            await envelope.record_failure("medium")
        elif self.allowed:
            await envelope.record_success()


class RBACGate:
    """Combined Trust + RBAC gate for comprehensive access control.

    Integrates TrustGate (trust level constraints) with PolicyEngine (role-based
    permissions) to provide a single check point.
    Inspired by D2 SDK's @d2_guard decorator pattern and Eunomia auth layer.
    """

    @staticmethod
    async def check_permission(
        task_id: str,
        resource: str,
        action: str,
        capability: str | None = None,
        context: dict[str, Any] | None = None,
    ) -> tuple[bool, str | None]:
        """Check both trust constraints AND RBAC permissions.

        Returns (allowed, reason_if_blocked).
        """
        ctx = context or {}

        # Step 1: Trust check
        trust_ok, trust_reason = await TrustGate.check_execution(
            capability or action, {}, ctx,
        )
        if not trust_ok:
            return False, f"Trust: {trust_reason}"

        # Step 2: RBAC check
        try:
            from aria.core.trust.rbac.audit import get_audit_log  # noqa: PLC0415
            from aria.core.trust.rbac.context import get_context_manager  # noqa: PLC0415
            from aria.core.trust.rbac.policy import get_policy_engine  # noqa: PLC0415

            cm = get_context_manager()
            task_ctx = cm.get_context(task_id)
            if task_ctx:
                engine = get_policy_engine()
                rbac_result = engine.evaluate(task_ctx, resource, action)
                audit = get_audit_log()
                audit.log(task_id, resource, action, rbac_result.get("allowed", False))
                if not rbac_result.get("allowed", True):
                    return False, f"RBAC: {rbac_result.get('reason', 'Permission denied')}"
        except Exception as exc:
            logger.debug("RBAC check skipped", error=str(exc))

        return True, None

    @staticmethod
    def create_task_context(
        task_id: str,
        role: str = "executor",
        domain: str = "job_apply",
        permissions: list[str] | None = None,
    ) -> Any:
        """Create a new task context for RBAC."""
        try:
            from aria.core.trust.rbac.context import get_context_manager  # noqa: PLC0415

            cm = get_context_manager()
            return cm.create_context(
                task_id=task_id,
                role=role,
                domain=domain,
                permissions=permissions or ["read", "write", "execute"],
            )
        except Exception as exc:
            logger.debug("Task context creation failed", error=str(exc))
            return None

    @staticmethod
    def revoke_task_context(task_id: str) -> None:
        """Revoke a task context (auto-revocation on completion)."""
        try:
            from aria.core.trust.rbac.context import get_context_manager  # noqa: PLC0415

            cm = get_context_manager()
            ctx = cm.get_context(task_id)
            if ctx:
                ctx.revoke()
                logger.info("Task context revoked", task_id=task_id)
        except Exception as exc:
            logger.debug("Task context revocation failed", error=str(exc))


def get_trust_gate() -> type[TrustGate]:
    """Return the TrustGate class (static methods)."""
    return TrustGate


def get_rbac_gate() -> type[RBACGate]:
    """Return the RBACGate class (static methods)."""
    return RBACGate
