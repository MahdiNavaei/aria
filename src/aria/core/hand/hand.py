"""Hand service for executing capabilities."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from aria.adapters.browser import BrowserAdapter
from aria.adapters.cursor import CursorAdapter
from aria.adapters.desktop import DesktopAdapter
from aria.adapters.ml import MLAdapter
from aria.config import get_settings
from aria.core.config import is_feature_enabled
from aria.core.hand.capability import (
    Capability,
    CapabilityAdapter,
    CapabilityCategory,
    CapabilityResult,
    ExecutionContext,
)
from aria.core.hand.contracts import build_execution_result_from_capability_result
from aria.core.hand.safety_matrix import CapabilitySafetyMatrix
from aria.core.hand.sandbox import get_sandbox_enforcer
from aria.core.hand.trust_score import get_tool_trust_registry
from aria.core.policy_wall import get_action_firewall
from aria.core.policy_wall import rules as policy_rules
from aria.core.safety import SafetyDecision, get_safety_gate
from aria.core.schemas.execution import CapabilityCall, ExecutionResult
from aria.core.security.permissions import ensure_workspace_root_from_metadata
from aria.core.task_scope import active_task_scope, current_task_scope
from aria.utils.logging import get_logger

logger = get_logger(__name__)


def _feature_flag_enabled(flag: str, *, subject_id: str | None = None) -> bool:
    if subject_id:
        try:
            return bool(is_feature_enabled(flag, subject_id=subject_id))
        except TypeError:
            pass
    return bool(is_feature_enabled(flag))


def _trust_scoring_target(metadata: dict[str, Any]) -> str | None:
    raw = str(metadata.get("mcp_server") or metadata.get("mcp_id") or "").strip()
    if not raw:
        return None
    if raw.lower() in {"local", "none"}:
        return None
    return raw


class Hand:
    """ARIA Hand - execution component."""

    def __init__(self) -> None:
        """Initialize Hand service."""
        self._runtime_scope = current_task_scope()
        self._adapters: dict[CapabilityCategory, CapabilityAdapter] = {}
        self._initialized = False
        self._sandbox_enforcer = get_sandbox_enforcer()
        self._trust_registry = get_tool_trust_registry()

    def _scope_matches(self, context: dict[str, Any] | ExecutionContext | None = None) -> bool:
        scope = current_task_scope()
        if scope is not self._runtime_scope:
            return False
        if scope is None:
            return True
        if active_task_scope(scope.session_id) is not scope:
            return False
        if context is None:
            return True
        session_id = context.get("session_id") if isinstance(context, dict) else context.session_id
        return session_id == scope.session_id

    async def initialize(self) -> None:
        """Initialize configured adapters."""
        if not self._scope_matches():
            raise RuntimeError("task_scope_invalid")
        if self._initialized:
            return

        enabled = set(get_settings().hand.adapters)
        # API tasks share the host desktop and IDE/MCP runtime. Do not initialize
        # those adapters in a scoped task until a dedicated user runtime exists.
        # CLI callers without a task scope retain their configured adapters.
        if current_task_scope() is not None:
            enabled.intersection_update({"browser", "ml"})
        if "browser" in enabled:
            self._adapters[CapabilityCategory.WEB] = BrowserAdapter()
        if "desktop" in enabled:
            self._adapters[CapabilityCategory.DESKTOP] = DesktopAdapter()
        if "cursor" in enabled:
            self._adapters[CapabilityCategory.CURSOR] = CursorAdapter()
        if "ml" in enabled:
            self._adapters[CapabilityCategory.ML] = MLAdapter()

        for adapter in self._adapters.values():
            await adapter.initialize()

        self._initialized = True
        logger.info("Hand initialized", adapters=[cat.value for cat in self._adapters])

    async def cleanup(self) -> None:
        """Cleanup all adapters."""
        for adapter in self._adapters.values():
            await adapter.cleanup()
        self._adapters.clear()
        self._initialized = False

    def register_adapter(self, adapter: CapabilityAdapter) -> None:
        """Register a custom adapter."""
        self._adapters[adapter.category] = adapter

    def get_adapter(self, capability: Capability) -> CapabilityAdapter | None:
        """Get adapter for a capability."""
        return self._adapters.get(capability.category) if self._scope_matches() else None

    async def execute(
        self,
        capability: str | Capability,
        parameters: dict[str, Any],
        context: dict[str, Any] | ExecutionContext | None = None,
    ) -> CapabilityResult:
        """Execute a capability via the appropriate adapter."""
        if isinstance(capability, str):
            try:
                capability = Capability(capability)
            except ValueError:
                return CapabilityResult.fail(f"Unknown capability: {capability}")

        # Direct Hand calls must not bypass the scoped executor's action gate.
        if CapabilitySafetyMatrix.requires_scoped_web_review(capability.value):
            return CapabilityResult.fail(
                "Scoped web side effect requires verified action-bound human approval",
                data={"safety_decision": "require_human", "error_code": "HAND_SIDE_EFFECT_REQUIRES_HITL"},
            )

        if current_task_scope() is not None and capability.category in {
            CapabilityCategory.DESKTOP,
            CapabilityCategory.CURSOR,
        }:
            return CapabilityResult.fail(
                "Shared desktop or IDE execution is unavailable for API tasks; "
                "a dedicated user runtime is required.",
                data={"safety_decision": "block", "error_code": "isolated_runtime_required"},
            )

        if not self._scope_matches(context) or (self._runtime_scope is not None and context is None):
            return CapabilityResult.fail("Hand task runtime scope is invalid", data={"safety_decision": "block", "error_code": "task_scope_invalid"})
        if not self._initialized:
            await self.initialize()

        if context is None:
            context_data: dict[str, Any] = {
                "session_id": "unknown",
                "domain": "unknown",
            }
            context = ExecutionContext(session_id="unknown", domain="unknown")
        elif isinstance(context, dict):
            context_data = dict(context)
            known_fields = set(ExecutionContext.model_fields.keys())
            extras = {k: v for k, v in context_data.items() if k not in known_fields}
            normalized = {k: v for k, v in context_data.items() if k in known_fields}
            metadata = {**extras, **dict(normalized.get("metadata") or {})}
            normalized["metadata"] = metadata
            context = ExecutionContext(**normalized)
            context_data = context.model_dump()
        else:
            context_data = context.model_dump()

        if _feature_flag_enabled(
            "PHASE9_KILL_SWITCH_DISABLE_HAND_EXECUTION",
            subject_id=str(context_data.get("session_id") or ""),
        ):
            return CapabilityResult.fail(
                "Execution blocked by PHASE9_KILL_SWITCH_DISABLE_HAND_EXECUTION",
                data={
                    "safety_decision": "block",
                    "error_code": "phase9_kill_switch_disable_hand_execution",
                    "kill_switch": "PHASE9_KILL_SWITCH_DISABLE_HAND_EXECUTION",
                },
            )

        adapter = self.get_adapter(capability)
        if adapter is None:
            return CapabilityResult.fail(
                f"No adapter for capability category: {capability.category}",
            )

        metadata = ensure_workspace_root_from_metadata(
            context_data.get("metadata") if isinstance(context_data.get("metadata"), dict) else {},
        )
        context_data["metadata"] = metadata

        action_firewall = get_action_firewall()
        action_policy = action_firewall.evaluate(
            capability=capability.value,
            parameters=parameters,
            metadata=metadata,
            runtime_url=str(parameters.get("url") or parameters.get("current_url") or "").strip() or None,
            requires_confirmation=bool(
                metadata.get("phase2_approved", False)
            ),
        )
        if action_policy.policy.decision.value != "allow":
            return CapabilityResult.fail(
                f"Blocked by policy wall: {action_policy.policy.reason_code}",
                data={
                    "safety_decision": (
                        "block"
                        if action_policy.policy.decision.value in {"deny", "quarantine"}
                        else "require_human"
                    ),
                    "error_code": action_policy.policy.reason_code,
                    "policy_evaluation": action_policy.policy.model_dump(mode="json"),
                },
            )

        sandbox_decision = self._sandbox_enforcer.evaluate(
            capability=capability.value,
            parameters=parameters,
            metadata=metadata,
        )
        if not sandbox_decision.allowed:
            return CapabilityResult.fail(
                f"Blocked by sandbox policy: {sandbox_decision.reason_code}",
                data={
                    "safety_decision": "block",
                    "error_code": sandbox_decision.reason_code,
                    "sandbox_decision": {
                        "allowed": sandbox_decision.allowed,
                        "reason_code": sandbox_decision.reason_code,
                        "details": sandbox_decision.details,
                    },
                },
            )

        safety_gate = get_safety_gate()
        # Policy and permission checks already consume request metadata.  Keep
        # the risk path on the same contract: otherwise caller-provided
        # observation and preference context is silently lost before risk
        # assessment and safe autonomous reads become false HITL requests.
        safety_context = dict(context_data)
        safety_context.update(metadata)
        safety_result = await safety_gate.pre_check(
            capability.value,
            parameters,
            safety_context,
        )

        if safety_result.decision == SafetyDecision.BLOCK:
            logger.warning(
                "Capability blocked by safety",
                capability=capability.value,
                reason=safety_result.reason,
            )
            return CapabilityResult.fail(
                f"Blocked: {safety_result.reason}",
                data={"safety_decision": safety_result.decision.value},
            )

        if safety_result.decision == SafetyDecision.RATE_LIMITED:
            return CapabilityResult.fail(
                f"Rate limited: {safety_result.reason}",
                data={
                    "safety_decision": safety_result.decision.value,
                    "retry_after": safety_result.rate_limit.retry_after
                    if safety_result.rate_limit
                    else None,
                },
            )

        if safety_result.decision == SafetyDecision.REQUIRE_HUMAN:
            return CapabilityResult.fail(
                "Human confirmation required",
                data={
                    "safety_decision": safety_result.decision.value,
                    "hitl_request": safety_result.hitl_request,
                },
            )

        metadata = context_data.get("metadata") if isinstance(context_data.get("metadata"), dict) else {}
        trust_target = _trust_scoring_target(metadata)
        if get_settings().tooling_execution.trust.enabled and trust_target is not None:
            high_risk = policy_rules.is_high_impact_capability(capability.value)
            trust_resolution = self._trust_registry.resolve(
                tool_id=capability.value,
                mcp_server=trust_target,
                high_risk=high_risk,
                metadata=metadata,
            )
            phase2_approved = bool(metadata.get("phase2_approved", False))
            if (trust_resolution.requires_confirmation or trust_resolution.requires_judge) and not phase2_approved:
                return CapabilityResult.fail(
                    "Tool trust score requires explicit confirmation",
                    data={
                        "safety_decision": "require_human",
                        "error_code": trust_resolution.reason_code,
                        "trust_resolution": {
                            "score": trust_resolution.trust_score,
                            "tier": trust_resolution.tier,
                            "requires_confirmation": trust_resolution.requires_confirmation,
                            "requires_judge": trust_resolution.requires_judge,
                        },
                    },
                )

        logger.debug(
            "Executing capability",
            capability=capability.value,
            adapter=adapter.__class__.__name__,
        )

        if not self._scope_matches(context):
            return CapabilityResult.fail("Hand task runtime scope is invalid", data={"safety_decision": "block", "error_code": "task_scope_invalid"})
        result = await adapter.execute(capability, parameters, context)
        post_result = await safety_gate.post_check(
            capability.value,
            result.data or {},
            safety_context,
        )
        if post_result.get("warnings"):
            result.metadata["safety_warnings"] = post_result["warnings"]

        return result

    async def execute_call(self, call: CapabilityCall) -> ExecutionResult:
        """Execute canonical CapabilityCall and return normalized ExecutionResult."""
        started_at = datetime.now(UTC)
        cap_result = await self.execute(
            call.capability,
            call.parameters,
            call.context,
        )
        return build_execution_result_from_capability_result(
            call=call,
            capability_result=cap_result,
            started_at=started_at,
        )

    async def execute_with_retry(
        self,
        capability: str | Capability,
        parameters: dict[str, Any],
        context: dict[str, Any] | ExecutionContext | None = None,
        max_retries: int = 3,
        retry_delay: float = 1.0,
    ) -> CapabilityResult:
        """Compatibility wrapper.

        Retry ownership moved to HandExecutor. This method now performs one attempt
        to avoid hidden adapter-level retries and duplicate side effects.
        """
        if max_retries > 1:
            logger.warning(
                "execute_with_retry is deprecated; retries are owned by HandExecutor",
                requested_retries=max_retries,
                retry_delay=retry_delay,
            )
        return await self.execute(capability, parameters, context)

    @property
    def browser_adapter(self) -> BrowserAdapter | None:
        """Return browser adapter if available."""
        adapter = self._adapters.get(CapabilityCategory.WEB) if self._scope_matches() else None
        return adapter if isinstance(adapter, BrowserAdapter) else None

    async def get_web_current_url(self) -> str | None:
        """Return current browser URL from adapter state when available."""
        adapter = self.browser_adapter
        if adapter is None:
            return None
        if not hasattr(adapter, "get_current_url"):
            return None
        try:
            return await adapter.get_current_url()
        except Exception:  # noqa: BLE001
            return None


_hand: Hand | None = None


async def get_hand() -> Hand:
    """Return singleton Hand instance."""
    scope = current_task_scope()
    if scope is not None:
        async with scope.hand_lock:
            hand = scope.service("hand", Hand)
            try:
                await hand.initialize()
            except BaseException:
                # Failed/cancelled initialization must not leave a partially
                # initialized adapter reachable or overwrite it on retry.
                try:
                    await hand.cleanup()
                finally:
                    scope.services.pop("hand", None)
                raise
            return hand
    global _hand  # noqa: PLW0603
    if _hand is None:
        _hand = Hand()
        await _hand.initialize()
    return _hand
