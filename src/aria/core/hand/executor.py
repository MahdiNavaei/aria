"""Hand executor for Brain <-> Hand contract with deterministic safety wrappers."""

from __future__ import annotations

import asyncio
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from aria.config import get_settings
from aria.core.config import is_feature_enabled
from aria.core.events.baggage_policy import apply_boundary_policy_to_payload
from aria.core.hand import CapabilityResult, get_hand
from aria.core.hand.adapter_contract import AdapterContractViolation, ensure_adapter_result_contract
from aria.core.hand.contracts import categorize_error
from aria.core.hand.evidence_pack import build_execution_evidence_pack
from aria.core.hand.guards import DesktopGuard, RuntimeDomainGuard
from aria.core.hand.idempotency import redis_store as hand_idempotency_redis_store
from aria.core.hand.idempotency_store import IdempotencyReservation, SharedIdempotencyStore
from aria.core.hand.observation_sanitizer import ObservationSanitizer
from aria.core.hand.remote_runner import get_remote_runner_gateway
from aria.core.hand.safety_matrix import CapabilitySafetyMatrix
from aria.core.hand.sandbox import SandboxViolation, get_sandbox_enforcer
from aria.core.hand.telemetry import HandSecurityCode, HandTelemetry
from aria.core.hand.trust_score import get_tool_trust_registry
from aria.core.hand.windows import WindowsReliabilityAmbiguityError, get_reliability_guard
from aria.core.learning.action_outcome_ledger import emit_hand_execution_shadow
from aria.core.learning.producer_instrumentation import annotate_hand_execution_result
from aria.core.policy_wall import get_action_firewall
from aria.core.policy_wall import rules as policy_rules
from aria.core.reliability.effect_ledger import (
    ActionSafetyClass,
    EffectLedger,
    classify_action,
    compute_effect_fingerprint,
    infer_target_resource_id,
)
from aria.core.schemas.execution import (
    CapabilityCall,
    ErrorCategory,
    ExecutionError,
    ExecutionResult,
    Observation,
)
from aria.core.security.permissions import (
    ensure_workspace_root_from_metadata,
    get_permission_preflight_checker,
    get_rollback_manager,
    profile_from_metadata,
)
from aria.core.task_scope import active_task_scope, current_task_scope
from aria.core.trust.integration import get_trust_gate
from aria.failures import get_analyzer
from aria.inspector import get_inspector
from aria.models.events import EventType
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class HandExecutor:
    """Execute capabilities through Hand with trust/idempotency/reliability wrappers."""

    def __init__(self) -> None:
        self._runtime_scope = current_task_scope()
        self._trust_gate = get_trust_gate()
        self._failure_analyzer = get_analyzer()
        self._inspector = get_inspector()
        self._reliability_guard = get_reliability_guard()
        self._permission_checker = get_permission_preflight_checker()
        self._rollback_manager = get_rollback_manager()
        self._domain_guard = RuntimeDomainGuard()
        self._desktop_guard = DesktopGuard()
        self._safety_matrix = CapabilitySafetyMatrix()
        self._idempotency_store = SharedIdempotencyStore()
        self._idempotency_cache: dict[str, ExecutionResult] = {}
        self._effect_ledger = EffectLedger(state_store_factory=hand_idempotency_redis_store.get_state_store)
        self._action_firewall = get_action_firewall()
        self._sandbox_enforcer = get_sandbox_enforcer()
        self._trust_registry = get_tool_trust_registry()
        self._remote_runner_gateway = get_remote_runner_gateway()

    async def execute_reviewed_fill(self, proof: Any) -> ExecutionResult:
        """Internal default-off fixture experiment. Generic writes stay closed."""
        from aria.core.hand.reviewed_fill_dispatch import dispatch_reviewed_fill  # noqa: PLC0415

        return await dispatch_reviewed_fill(self, proof)

    async def execute(self, call: CapabilityCall) -> ExecutionResult:
        """Execute one CapabilityCall and return normalized ExecutionResult."""
        if not self._scope_matches(call):
            return self._invalid_scope_result(call)
        if self._runtime_scope is not None:
            # Bind the cache key and execution to the same immutable input snapshot.
            call = call.model_copy(deep=True)

        if self._feature_flag_enabled(
            "PHASE9_KILL_SWITCH_DISABLE_HAND_EXECUTION",
            subject_id=str(call.context.session_id or ""),
        ):
            await HandTelemetry.emit_security(
                call=call,
                code=HandSecurityCode.HAND_SANDBOX_BLOCKED,
                reason_code="phase9_kill_switch_disable_hand_execution",
                rationale="Kill switch disabled hand execution.",
                message="Execution blocked by PHASE9_KILL_SWITCH_DISABLE_HAND_EXECUTION",
            )
            blocked = await self._build_blocked_result(
                call=call,
                code="PHASE9_KILL_SWITCH_DISABLE_HAND_EXECUTION",
                message="Hand execution disabled by kill switch",
                category=ErrorCategory.PERMISSION,
                details={
                    "safety_decision": "block",
                    "error_code": "phase9_kill_switch_disable_hand_execution",
                },
                result_payload={"kill_switch": "PHASE9_KILL_SWITCH_DISABLE_HAND_EXECUTION"},
            )
            return self._attach_producer_instrumentation(call, blocked)

        idempotency_key = self._execution_idempotency_key(call)
        cached = self._idempotency_cache.get(idempotency_key)
        if cached is not None:
            if not self._is_idempotency_cacheable(cached):
                logger.debug(
                    "Ignoring non-cacheable local idempotency entry",
                    idempotency_key=idempotency_key,
                )
                self._idempotency_cache.pop(idempotency_key, None)
            else:
                logger.info("Idempotency cache hit", source="local", idempotency_key=idempotency_key)
                await HandTelemetry.emit_security(
                    call=call,
                    code=HandSecurityCode.HAND_IDEMPOTENCY_HIT,
                    reason_code="idempotency_cache_hit_local",
                    rationale="Duplicate key resolved from local executor cache",
                    message="Idempotency cache hit (local)",
                    extra_context={"idempotency_key": idempotency_key, "source": "local"},
                )
                cached_copy = cached.model_copy(deep=True)
                cached_copy.call_id = call.call_id
                if isinstance(cached_copy.result, dict):
                    cached_copy.result.setdefault("idempotency_cache_hit", True)
                return self._attach_producer_instrumentation(call, cached_copy)

        ttl_seconds = max(30, int(call.execution_config.idempotency_ttl_seconds or 3600))
        wait_timeout_ms = max(100, int(call.execution_config.idempotency_wait_timeout_ms or 2500))
        self._idempotency_store = SharedIdempotencyStore(
            ttl_seconds=ttl_seconds,
            wait_timeout_ms=wait_timeout_ms,
        )
        reservation = await self._idempotency_store.reserve(idempotency_key)
        if not self._scope_matches(call):
            if reservation.owner_token:
                await self._idempotency_store.release(idempotency_key, owner_token=reservation.owner_token)
            return self._invalid_scope_result(call)
        if reservation.status == "cached" and reservation.cached_result is not None:
            cached_copy = reservation.cached_result.model_copy(deep=True)
            if self._is_idempotency_cacheable(cached_copy):
                logger.info("Idempotency cache hit", source="shared", idempotency_key=idempotency_key)
                await HandTelemetry.emit_security(
                    call=call,
                    code=HandSecurityCode.HAND_IDEMPOTENCY_HIT,
                    reason_code="idempotency_cache_hit_shared",
                    rationale="Duplicate key resolved from distributed idempotency store",
                    message="Idempotency cache hit (shared)",
                    extra_context={"idempotency_key": idempotency_key, "source": "shared"},
                )
                cached_copy.call_id = call.call_id
                if isinstance(cached_copy.result, dict):
                    cached_copy.result.setdefault("idempotency_cache_hit", True)
                self._remember(idempotency_key, cached_copy)
                return self._attach_producer_instrumentation(call, cached_copy)
            logger.warning(
                "Skipping non-cacheable shared idempotency record",
                idempotency_key=idempotency_key,
            )
            reservation = IdempotencyReservation(status="proceed", owner_token=None, cached_result=None)
        if reservation.status == "duplicate_in_flight":
            logger.warning("Idempotency duplicate prevented", idempotency_key=idempotency_key)
            duplicate = ExecutionResult(
                call_id=call.call_id,
                success=False,
                status="duplicate_prevented",
                error=ExecutionError(
                    code="DUPLICATE_PREVENTED",
                    message="Duplicate side-effect prevented while original execution is in progress",
                    recoverable=True,
                    category=ErrorCategory.VALIDATION,
                    details={"idempotency_key": idempotency_key},
                ),
                result={"duplicate_prevented": True, "idempotency_key": idempotency_key},
            )
            duplicate.mark_completed(success=False)
            return self._attach_producer_instrumentation(call, duplicate)
        owner_token = reservation.owner_token

        result = await self._execute_with_retries(call, idempotency_key=idempotency_key)
        if not self._scope_matches(call):
            if owner_token:
                await self._idempotency_store.release(idempotency_key, owner_token=owner_token)
            return self._invalid_scope_result(call)
        result = self._attach_producer_instrumentation(call, result)
        emit_hand_execution_shadow(call=call, result=result)
        cacheable_result = self._is_idempotency_cacheable(result)
        if cacheable_result:
            self._remember(idempotency_key, result)
        else:
            self._idempotency_cache.pop(idempotency_key, None)
            logger.info(
                "Skipping idempotency cache for human-gated result",
                idempotency_key=idempotency_key,
                status=result.status,
            )
        try:
            await self._emit_completed(call, result)
        finally:
            if owner_token:
                if cacheable_result and result.completed_at is not None:
                    try:
                        await self._idempotency_store.complete(
                            idempotency_key,
                            owner_token=owner_token,
                            result=result,
                        )
                    except Exception as exc:  # noqa: BLE001
                        logger.warning(
                            "Failed to finalize distributed idempotency record",
                            error=str(exc),
                            idempotency_key=idempotency_key,
                        )
                elif not cacheable_result:
                    try:
                        await self._idempotency_store.release(
                            idempotency_key,
                            owner_token=owner_token,
                        )
                    except Exception as exc:  # noqa: BLE001
                        logger.warning(
                            "Failed to release distributed idempotency reservation",
                            error=str(exc),
                            idempotency_key=idempotency_key,
                        )
        return result

    def _scope_matches(self, call: CapabilityCall) -> bool:
        scope = current_task_scope()
        if scope is not self._runtime_scope:
            return False
        return scope is None or (
            active_task_scope(scope.session_id) is scope and call.context.session_id == scope.session_id
        )

    @staticmethod
    def _invalid_scope_result(call: CapabilityCall) -> ExecutionResult:
        result = ExecutionResult(
            call_id=call.call_id, success=False, status="blocked",
            error=ExecutionError(code="TASK_SCOPE_INVALID", message="Task runtime scope is invalid",
                                 recoverable=False, category=ErrorCategory.PERMISSION),
            result={"safety_decision": "block", "error_code": "task_scope_invalid"},
        )
        result.mark_completed(success=False)
        return result

    def _execution_idempotency_key(self, call: CapabilityCall) -> str:
        """Never allow caller-selected keys to address another task's result."""
        raw = call.ensure_idempotency_key()
        scope = current_task_scope()
        if scope is None:
            # Preserve established CLI keys except the reserved authenticated namespace.
            if raw.startswith(("scope-v1:", "cli-v1:")):
                return "cli-v1:" + hashlib.sha256(raw.encode()).hexdigest()
            return raw
        material = json.dumps(
            [scope.user_id, scope.session_id, call.context.step_id, call.capability,
             self._sanitize_execution_parameters(call.parameters), raw],
            ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str,
        )
        return "scope-v1:" + hashlib.sha256(material.encode()).hexdigest()

    @staticmethod
    def _attach_producer_instrumentation(call: CapabilityCall, result: ExecutionResult) -> ExecutionResult:
        """Best-effort producer-side learning-plane instrumentation (Phase C)."""
        try:
            return annotate_hand_execution_result(call=call, result=result)
        except Exception as exc:  # noqa: BLE001
            logger.debug(
                "Producer instrumentation annotation failed",
                capability=call.capability,
                call_id=call.call_id,
                error=str(exc),
            )
            return result

    async def _execute_with_retries(self, call: CapabilityCall, *, idempotency_key: str) -> ExecutionResult:
        max_attempts = self._resolve_retry_attempts(call)
        attempt = 0
        last_result: ExecutionResult | None = None
        while attempt < max_attempts:
            attempt += 1
            last_result = await self._execute_once(call, idempotency_key=idempotency_key, attempt=attempt)
            if last_result.success:
                return last_result
            if attempt >= max_attempts:
                break
            if not self._is_retryable(last_result):
                break
            await asyncio.sleep(min(0.25 * (2 ** (attempt - 1)), 1.5))
        return last_result or self._system_error_result(call, "Execution failed without result")

    def _resolve_retry_attempts(self, call: CapabilityCall) -> int:
        requested = max(0, int(call.execution_config.retry_count))
        if requested <= 0:
            return 1
        rule = self._safety_matrix.rule_for(call.capability)
        is_side_effect = rule.side_effect_level in {"write", "submit"}
        if current_task_scope() is not None and is_side_effect:
            return 1
        allow_side_effect_retry = bool((call.context.metadata or {}).get("allow_side_effect_retry", False))
        if is_side_effect and not allow_side_effect_retry:
            return 1
        return requested + 1

    @staticmethod
    def _is_retryable(result: ExecutionResult) -> bool:
        if result.success or result.error is None:
            return False
        return result.error.category in {ErrorCategory.NETWORK, ErrorCategory.TIMEOUT}

    async def _execute_once(
        self,
        call: CapabilityCall,
        *,
        idempotency_key: str,
        attempt: int,
    ) -> ExecutionResult:
        if not self._scope_matches(call):
            return self._invalid_scope_result(call)
        started_at = datetime.now(UTC)
        result = ExecutionResult(call_id=call.call_id, success=False, started_at=started_at)
        rollback_token = None
        metadata = dict(call.context.metadata or {})
        execution_parameters = self._sanitize_execution_parameters(call.parameters)
        hand: Any | None = None  # noqa: ANN401
        pre_evidence: dict[str, Any] = {}
        policy_evaluation_payload: dict[str, Any] = {}
        sandbox_decision_payload: dict[str, Any] = {}
        trust_resolution_payload: dict[str, Any] = {}
        effect_reservation = None
        capability_invoked = False
        effect_finalized = False
        try:
            await self._emit_started(call)
            permission_profile = profile_from_metadata(call.context.metadata)
            metadata = ensure_workspace_root_from_metadata(
                call.context.metadata,
                permission_profile=permission_profile,
            )
            preflight = self._permission_checker.check(call, permission_profile)
            if preflight.preview:
                logger.info(
                    "Preflight action preview",
                    call_id=call.call_id,
                    capability=call.capability,
                    preview=preflight.preview.as_dict(),
                )
            if not preflight.allowed:
                return await self._build_blocked_result(
                    call=call,
                    code=str(preflight.code or "permission_denied").upper(),
                    message=preflight.reason or "Execution blocked by permission policy",
                    category=ErrorCategory.PERMISSION,
                    details={
                        "error_code": preflight.code,
                        "requires_confirmation": preflight.requires_confirmation,
                        "action_preview": preflight.preview.as_dict() if preflight.preview is not None else None,
                    },
                )

            desktop_decision = self._desktop_guard.evaluate(call.capability, execution_parameters)
            if not desktop_decision.allowed:
                code = str(desktop_decision.error_code or "desktop_requires_human").upper()
                if desktop_decision.require_human:
                    await HandTelemetry.emit_security(
                        call=call,
                        code=desktop_decision.error_code or HandSecurityCode.HAND_SIDE_EFFECT_REQUIRES_HITL,
                        reason_code=desktop_decision.error_code,
                        rationale=desktop_decision.reason,
                        message=desktop_decision.reason,
                    )
                    return await self._build_blocked_result(
                        call=call,
                        code=code,
                        message=desktop_decision.reason,
                        category=ErrorCategory.PERMISSION,
                        details={
                            "safety_decision": "require_human",
                            "error_code": desktop_decision.error_code,
                            "capability": call.capability,
                            "hitl_request": self._build_hitl_request(call, desktop_decision.reason, desktop_decision.error_code),
                        },
                    )
                return await self._build_blocked_result(
                    call=call,
                    code=code,
                    message=desktop_decision.reason,
                    category=ErrorCategory.TRUST_BLOCKED,
                )

            # Emergency confirmation is an additional deny-by-default precondition.
            # Enforce it before initializing Hand (which can launch a browser or
            # desktop adapter). Approval only clears this gate; the normal
            # runtime-aware firewall, sandbox and trust checks still follow.
            if (
                self._feature_flag_enabled(
                    "PHASE9_KILL_SWITCH_FORCE_SAFE_MODE_CONFIRM",
                    subject_id=str(call.context.session_id or ""),
                )
                and (
                    policy_rules.is_high_impact_capability(call.capability)
                    or self._safety_matrix.rule_for(call.capability).side_effect_level in {"write", "submit"}
                )
                and not self._has_confirmation_signal(call, metadata)
            ):
                await HandTelemetry.emit_security(
                    call=call,
                    code=HandSecurityCode.HAND_SIDE_EFFECT_REQUIRES_HITL,
                    reason_code="phase9_kill_switch_force_safe_mode_confirm",
                    rationale="Kill switch forced explicit confirmation for high-impact action.",
                    message="High-impact action requires confirmation (phase9 safe mode kill-switch).",
                )
                evidence_pack = self._build_evidence_pack(
                    call=call,
                    execution_parameters=execution_parameters,
                    pre_evidence=pre_evidence,
                    payload={"blocked_reason": "phase9_kill_switch_force_safe_mode_confirm"},
                    runtime_current_url=None,
                    success=False,
                    status="blocked",
                    policy_evaluation=policy_evaluation_payload,
                    sandbox_decision=sandbox_decision_payload,
                    trust_resolution=trust_resolution_payload,
                )
                return await self._build_blocked_result(
                    call=call,
                    code="PHASE9_FORCE_SAFE_MODE_CONFIRM",
                    message="Kill-switch forced confirmation for high-impact action",
                    category=ErrorCategory.PERMISSION,
                    details={
                        "safety_decision": "require_human",
                        "error_code": "phase9_kill_switch_force_safe_mode_confirm",
                        "hitl_request": self._build_hitl_request(
                            call,
                            "Phase9 safe mode requires explicit confirmation for this action",
                            "phase9_kill_switch_force_safe_mode_confirm",
                        ),
                    },
                    result_payload={
                        "kill_switch": "PHASE9_KILL_SWITCH_FORCE_SAFE_MODE_CONFIRM",
                        "evidence_pack": evidence_pack,
                    },
                )

            hand = await get_hand()
            pre_evidence = await self._collect_pre_evidence(hand=hand, call=call, execution_parameters=execution_parameters)
            matrix_decision = self._safety_matrix.evaluate(
                capability=call.capability,
                parameters=execution_parameters,
                metadata=metadata,
                runtime_url=pre_evidence.get("before_url"),
            )
            action_policy = self._action_firewall.evaluate(
                capability=call.capability,
                parameters=execution_parameters,
                metadata=metadata,
                runtime_url=pre_evidence.get("before_url"),
                requires_confirmation=self._has_confirmation_signal(call, metadata),
            )
            policy_evaluation_payload = {
                "decision": action_policy.policy.decision.value,
                "reason_code": action_policy.policy.reason_code,
                "remediation_hint": action_policy.policy.remediation_hint,
                "evidence_refs": list(action_policy.policy.evidence_refs),
                "details": dict(action_policy.policy.details),
            }

            if action_policy.policy.decision.value != "allow":
                await HandTelemetry.emit_security(
                    call=call,
                    code=HandSecurityCode.HAND_SIDE_EFFECT_REQUIRES_HITL,
                    reason_code=action_policy.policy.reason_code,
                    rationale=action_policy.policy.remediation_hint,
                    message=f"Action firewall blocked execution: {action_policy.policy.reason_code}",
                    evidence_ref=self._evidence_ref(policy_evaluation_payload),
                    extra_context={"policy_evaluation": policy_evaluation_payload},
                )
                blocked_details = {
                    "safety_decision": (
                        "block"
                        if action_policy.policy.decision.value in {"deny", "quarantine"}
                        else "require_human"
                    ),
                    "error_code": action_policy.policy.reason_code,
                    "policy_evaluation": policy_evaluation_payload,
                }
                if action_policy.policy.decision.value in {
                    "ask_user",
                    "require_confirmation",
                    "require_judge",
                    "quarantine",
                }:
                    blocked_details["hitl_request"] = self._build_hitl_request(
                        call,
                        f"Action firewall requires approval: {action_policy.policy.reason_code}",
                        action_policy.policy.reason_code,
                        policy_evaluation=policy_evaluation_payload,
                    )
                return await self._build_blocked_result(
                    call=call,
                    code=str(action_policy.policy.reason_code).upper(),
                    message=f"Blocked by policy wall: {action_policy.policy.reason_code}",
                    category=ErrorCategory.PERMISSION,
                    details=blocked_details,
                )

            sandbox_decision = self._sandbox_enforcer.evaluate(
                capability=call.capability,
                parameters=execution_parameters,
                metadata=metadata,
            )
            sandbox_decision_payload = {
                "allowed": bool(sandbox_decision.allowed),
                "reason_code": sandbox_decision.reason_code,
                "remediation_hint": sandbox_decision.remediation_hint,
                "details": dict(sandbox_decision.details),
            }
            if not sandbox_decision.allowed:
                await HandTelemetry.emit_security(
                    call=call,
                    code=HandSecurityCode.HAND_SANDBOX_BLOCKED,
                    reason_code=sandbox_decision.reason_code,
                    rationale=sandbox_decision.remediation_hint,
                    message=f"Sandbox blocked execution: {sandbox_decision.reason_code}",
                    extra_context={"sandbox_decision": sandbox_decision_payload},
                )
                blocked_details = {
                    "safety_decision": "block",
                    "error_code": sandbox_decision.reason_code,
                    "sandbox_decision": sandbox_decision_payload,
                }
                evidence_pack = self._build_evidence_pack(
                    call=call,
                    execution_parameters=execution_parameters,
                    pre_evidence=pre_evidence,
                    payload={"blocked_reason": sandbox_decision.reason_code},
                    runtime_current_url=None,
                    success=False,
                    status="blocked",
                    policy_evaluation=policy_evaluation_payload,
                    sandbox_decision=sandbox_decision_payload,
                    trust_resolution=trust_resolution_payload,
                )
                return await self._build_blocked_result(
                    call=call,
                    code=str(sandbox_decision.reason_code).upper(),
                    message=f"Blocked by sandbox policy: {sandbox_decision.reason_code}",
                    category=ErrorCategory.PERMISSION,
                    details=blocked_details,
                    result_payload={
                        "sandbox_decision": sandbox_decision_payload,
                        "evidence_pack": evidence_pack,
                    },
                )

            if not matrix_decision.allowed and matrix_decision.require_human:
                await HandTelemetry.emit_security(
                    call=call,
                    code=matrix_decision.reason_code or HandSecurityCode.HAND_SIDE_EFFECT_REQUIRES_HITL,
                    reason_code=matrix_decision.reason_code,
                    rationale=matrix_decision.reason,
                    message=matrix_decision.reason or "Side-effect action requires human confirmation",
                    evidence_ref=self._evidence_ref(pre_evidence),
                    extra_context={"side_effect_level": matrix_decision.side_effect_level},
                )
                return await self._build_blocked_result(
                    call=call,
                    code=str(matrix_decision.reason_code or HandSecurityCode.HAND_SIDE_EFFECT_REQUIRES_HITL).upper(),
                    message=matrix_decision.reason or "Side-effect action requires human confirmation",
                    category=ErrorCategory.PERMISSION,
                    details={
                        "safety_decision": "require_human",
                        "error_code": matrix_decision.reason_code or HandSecurityCode.HAND_SIDE_EFFECT_REQUIRES_HITL,
                        "side_effect_level": matrix_decision.side_effect_level,
                        "hitl_request": self._build_hitl_request(
                            call,
                            matrix_decision.reason or "Side-effect action requires human confirmation",
                            matrix_decision.reason_code or HandSecurityCode.HAND_SIDE_EFFECT_REQUIRES_HITL,
                        ),
                    },
                )

            if matrix_decision.two_phase_required and not self._is_phase2_approved(call):
                message = "Submit-like action requires phase-2 approval token"
                await HandTelemetry.emit_security(
                    call=call,
                    code=HandSecurityCode.HAND_SIDE_EFFECT_REQUIRES_HITL,
                    reason_code="two_phase_commit_required",
                    rationale=message,
                    message=message,
                    evidence_ref=self._evidence_ref(pre_evidence),
                )
                return await self._build_blocked_result(
                    call=call,
                    code="HAND_SIDE_EFFECT_REQUIRES_HITL",
                    message=message,
                    category=ErrorCategory.PERMISSION,
                    details={
                        "safety_decision": "require_human",
                        "error_code": "two_phase_commit_required",
                        "phase": "preview",
                        "side_effect_level": matrix_decision.side_effect_level,
                        "hitl_request": self._build_hitl_request(call, message, "two_phase_commit_required"),
                    },
                )

            trust_target = self._trust_scoring_target(metadata)
            trust_enabled = bool(get_settings().tooling_execution.trust.enabled)
            if trust_target is None:
                trust_resolution_payload = {"enabled": False, "reason_code": "trust_scoring_skipped_local"}
            elif trust_enabled:
                # Use the evaluated side-effect level as well as explicit high-impact
                # capability names; unknown/external tools must not bypass scoring.
                high_impact = (
                    policy_rules.is_high_impact_capability(call.capability)
                    or matrix_decision.side_effect_level in {"write", "submit"}
                )
                trust_resolution = self._trust_registry.resolve(
                    tool_id=call.capability,
                    mcp_server=trust_target,
                    high_risk=high_impact,
                    metadata={
                        "signed_artifacts": bool(metadata.get("signed_artifacts", False)),
                        "sbom_verified": bool(metadata.get("sbom_verified", False)),
                        "evidence_quality": float(metadata.get("evidence_quality", 1.0)),
                        "runtime_error_rate": float(metadata.get("runtime_error_rate", 0.0)),
                    },
                )
                trust_resolution_payload = {
                    "enabled": True,
                    "score": trust_resolution.trust_score,
                    "tier": trust_resolution.tier,
                    "requires_confirmation": trust_resolution.requires_confirmation,
                    "requires_judge": trust_resolution.requires_judge,
                    "reason_code": trust_resolution.reason_code,
                }
                if trust_resolution.requires_judge and not bool(metadata.get("judge_approved", False)):
                    await HandTelemetry.emit_security(
                        call=call,
                        code=HandSecurityCode.HAND_TRUST_SCORE_BLOCKED,
                        reason_code=trust_resolution.reason_code,
                        rationale="Low-trust high-risk action requires judge approval.",
                        message="Trust score policy requires judge approval.",
                        extra_context={"trust_resolution": trust_resolution_payload},
                    )
                    evidence_pack = self._build_evidence_pack(
                        call=call,
                        execution_parameters=execution_parameters,
                        pre_evidence=pre_evidence,
                        payload={"blocked_reason": trust_resolution.reason_code},
                        runtime_current_url=None,
                        success=False,
                        status="blocked",
                        policy_evaluation=policy_evaluation_payload,
                        sandbox_decision=sandbox_decision_payload,
                        trust_resolution=trust_resolution_payload,
                    )
                    return await self._build_blocked_result(
                        call=call,
                        code="TRUST_REQUIRES_JUDGE",
                        message="Low-trust high-risk action requires judge approval",
                        category=ErrorCategory.PERMISSION,
                        details={
                            "safety_decision": "require_human",
                            "error_code": trust_resolution.reason_code,
                            "trust_resolution": trust_resolution_payload,
                            "hitl_request": self._build_hitl_request(
                                call,
                                "Tool trust score requires judge approval for high-risk action",
                                trust_resolution.reason_code,
                            ),
                        },
                        result_payload={"trust_resolution": trust_resolution_payload, "evidence_pack": evidence_pack},
                    )
                if trust_resolution.requires_confirmation and not self._is_phase2_approved(call):
                    await HandTelemetry.emit_security(
                        call=call,
                        code=HandSecurityCode.HAND_TRUST_SCORE_BLOCKED,
                        reason_code=trust_resolution.reason_code,
                        rationale="Tool trust score requires explicit confirmation.",
                        message="Trust score policy requires confirmation token.",
                        extra_context={"trust_resolution": trust_resolution_payload},
                    )
                    evidence_pack = self._build_evidence_pack(
                        call=call,
                        execution_parameters=execution_parameters,
                        pre_evidence=pre_evidence,
                        payload={"blocked_reason": trust_resolution.reason_code},
                        runtime_current_url=None,
                        success=False,
                        status="blocked",
                        policy_evaluation=policy_evaluation_payload,
                        sandbox_decision=sandbox_decision_payload,
                        trust_resolution=trust_resolution_payload,
                    )
                    return await self._build_blocked_result(
                        call=call,
                        code="TRUST_REQUIRES_CONFIRMATION",
                        message="Tool trust score requires explicit confirmation",
                        category=ErrorCategory.PERMISSION,
                        details={
                            "safety_decision": "require_human",
                            "error_code": trust_resolution.reason_code,
                            "trust_resolution": trust_resolution_payload,
                            "hitl_request": self._build_hitl_request(
                                call,
                                "Tool trust score requires explicit confirmation",
                                trust_resolution.reason_code,
                            ),
                        },
                        result_payload={"trust_resolution": trust_resolution_payload, "evidence_pack": evidence_pack},
                    )
            else:
                trust_resolution_payload = {"enabled": False, "reason_code": "trust_scoring_disabled"}

            effect_action_class = classify_action(matrix_decision.side_effect_level)
            effect_reservation = await self._effect_ledger.prepare(
                tenant_id=self._tenant_id(call, execution_parameters),
                idempotency_key=idempotency_key,
                adapter_id=self._adapter_id(call),
                action_type=call.capability,
                action_class=effect_action_class,
                parameters=execution_parameters,
            )
            if not effect_reservation.allowed:
                error_code = "IRREVERSIBLE_ACTION_REQUIRES_IDEMPOTENCY"
                if effect_reservation.reason == "effect_in_progress":
                    error_code = "EFFECT_ALREADY_IN_PROGRESS"
                return await self._build_blocked_result(
                    call=call,
                    code=error_code,
                    message="Side-effect guard blocked unsafe duplicate or missing idempotency propagation",
                    category=ErrorCategory.VALIDATION,
                    details={
                        "action_class": effect_action_class.value,
                        "reason": effect_reservation.reason,
                        "planned_effect_fingerprint": effect_reservation.planned_effect_fingerprint,
                    },
                )
            if effect_reservation.already_applied and effect_action_class == ActionSafetyClass.IRREVERSIBLE_WRITE:
                replay_result = ExecutionResult(
                    call_id=call.call_id,
                    success=True,
                    status="already_applied",
                    result={
                        "already_applied": True,
                        "idempotency_key": idempotency_key,
                        "effect_fingerprint": effect_reservation.observed_effect_fingerprint
                        or effect_reservation.planned_effect_fingerprint,
                        "result_digest": effect_reservation.result_digest,
                    },
                )
                replay_result.mark_completed(success=True)
                return replay_result

            trust_ok, trust_reason = await self._trust_gate.check_execution(
                call.capability,
                execution_parameters,
                {
                    "session_id": call.context.session_id,
                    "trace_id": call.context.trace_id,
                    "step_id": call.context.step_id,
                    "domain": "desktop" if call.capability.startswith("desktop.") else "web",
                    "user_preferences": metadata.get("user_preferences", {}),
                    "automation_mode": bool(metadata.get("automation_mode", False)),
                    "side_effect_level": matrix_decision.side_effect_level,
                },
            )
            if not trust_ok:
                await self._release_effect_reservation(effect_reservation, reason="trust_gate_blocked")
                return await self._build_blocked_result(
                    call=call,
                    code="TRUST_BLOCKED",
                    message=trust_reason or "Execution blocked by trust policy",
                    category=ErrorCategory.TRUST_BLOCKED,
                )

            rollback_token = self._rollback_manager.prepare(call.capability, execution_parameters)
            context_payload = self._build_execution_context_payload(
                call=call,
                attempt=attempt,
                execution_parameters=execution_parameters,
                idempotency_key=idempotency_key,
                planned_effect_fingerprint=(
                    effect_reservation.planned_effect_fingerprint if effect_reservation is not None else None
                ),
            )
            capability_invoked = True
            cap_result = await self._execute_capability(
                hand=hand,
                call=call,
                execution_parameters=execution_parameters,
                context_payload=context_payload,
            )

            runtime_current_url = await self._runtime_current_url(hand, call, cap_result)
            cap_result = self._normalize_capability_result(
                cap_result,
                runtime_current_url=runtime_current_url,
            )
            cap_result = await self._apply_runtime_guards(
                call=call,
                cap_result=cap_result,
                runtime_current_url=runtime_current_url,
                idempotency_key=idempotency_key,
                effect_may_have_happened=(
                    effect_reservation is not None
                    and effect_reservation.action_class != ActionSafetyClass.SAFE_READ
                ),
            )
            runtime_violation = self._runtime_output_violation(
                call=call,
                payload=cap_result.data,
            )
            if runtime_violation is not None:
                rollback_applied = False
                if rollback_token is not None:
                    rollback_applied = self._rollback_manager.rollback(rollback_token)
                why_not_id = await self._why_not_id(call)
                evidence_pack = self._build_evidence_pack(
                    call=call,
                    execution_parameters=execution_parameters,
                    pre_evidence=pre_evidence,
                    payload=cap_result.data,
                    runtime_current_url=runtime_current_url,
                    success=False,
                    status="failed",
                    policy_evaluation=policy_evaluation_payload,
                    sandbox_decision=sandbox_decision_payload,
                    trust_resolution=trust_resolution_payload,
                )
                result.status = "failed"
                result.error = ExecutionError(
                    code="UNEXPECTED_TOOL_OUTPUT",
                    message=runtime_violation["message"],
                    recoverable=False,
                    category=ErrorCategory.VALIDATION,
                    details={**runtime_violation["details"], "rollback_applied": rollback_applied},
                    why_not_response_id=why_not_id,
                )
                result.result = dict(cap_result.data or {})
                if isinstance(result.result, dict):
                    result.result["evidence_pack"] = evidence_pack
                    result.result["policy_evaluation"] = policy_evaluation_payload
                    result.result["sandbox_decision"] = sandbox_decision_payload
                    result.result["trust_resolution"] = trust_resolution_payload
                result.observation = self._build_observation(cap_result.data)
                result.mark_completed(success=False)
                ensure_adapter_result_contract(capability=call.capability, result=result)
                self._register_trust_execution(
                    call=call,
                    success=False,
                    evidence_pack=evidence_pack,
                    trust_resolution=trust_resolution_payload,
                    result_payload=dict(cap_result.data or {}),
                )
                return result

            evidence_pack = self._build_evidence_pack(
                call=call,
                execution_parameters=execution_parameters,
                pre_evidence=pre_evidence,
                payload=cap_result.data,
                runtime_current_url=runtime_current_url,
                success=bool(cap_result.success),
                status="completed" if cap_result.success else "failed",
                policy_evaluation=policy_evaluation_payload,
                sandbox_decision=sandbox_decision_payload,
                trust_resolution=trust_resolution_payload,
            )
            if cap_result.success:
                if (
                    effect_reservation is not None
                    and classify_action(matrix_decision.side_effect_level) != ActionSafetyClass.SAFE_READ
                ):
                    observed_effect = compute_effect_fingerprint(
                        adapter_id=self._adapter_id(call),
                        action_type=call.capability,
                        target_resource_id=infer_target_resource_id(execution_parameters),
                        normalized_payload_digest=self._hash_json(dict(cap_result.data or {})),
                    )
                    effect_finalized = await self._effect_ledger.finalize(
                        ledger_key=effect_reservation.key,
                        owner=effect_reservation.owner,
                        observed_effect_fingerprint=observed_effect,
                        result_payload=dict(cap_result.data or {}),
                    )
                result.status = "completed"
                result.result = dict(cap_result.data or {})
                if isinstance(result.result, dict):
                    result.result["evidence_pack"] = evidence_pack
                    result.result["policy_evaluation"] = policy_evaluation_payload
                    result.result["sandbox_decision"] = sandbox_decision_payload
                    result.result["trust_resolution"] = trust_resolution_payload
                    result.result["effect_fingerprint"] = (
                        compute_effect_fingerprint(
                            adapter_id=self._adapter_id(call),
                            action_type=call.capability,
                            target_resource_id=infer_target_resource_id(execution_parameters),
                            normalized_payload_digest=self._hash_json(dict(cap_result.data or {})),
                        )
                        if classify_action(matrix_decision.side_effect_level) != ActionSafetyClass.SAFE_READ
                        else None
                    )
                result.observation = self._build_observation(cap_result.data)
                result.mark_completed(success=True)
                ensure_adapter_result_contract(capability=call.capability, result=result)
                self._register_trust_execution(
                    call=call,
                    success=True,
                    evidence_pack=evidence_pack,
                    trust_resolution=trust_resolution_payload,
                    result_payload=dict(cap_result.data or {}),
                )
                if rollback_token is not None:
                    self._rollback_manager.finalize(rollback_token)
                return result

            rollback_applied = False
            if rollback_token is not None:
                rollback_applied = self._rollback_manager.rollback(rollback_token)
            why_not_id = await self._why_not_id(call)
            result.status = "failed"
            capability_payload = dict(cap_result.data or {})
            safety_decision = str(capability_payload.get("safety_decision") or "").strip().lower()
            outcome_unknown = capability_payload.get("effect_unknown") is True
            if outcome_unknown:
                # The adapter may already have applied a side effect. Do not
                # release the PLANNED reservation, retry or train from it.
                capability_payload["safety_decision"] = "block"
                safety_decision = "block"
                result.learning_eligible = False
            if effect_reservation is not None and not effect_finalized and not outcome_unknown and safety_decision in {"require_human", "block"}:
                await self._release_effect_reservation(effect_reservation, reason=f"capability_{safety_decision}")
            result.error = ExecutionError(
                code="EFFECT_OUTCOME_UNKNOWN" if outcome_unknown else "EXECUTION_FAILED",
                message="Action outcome unknown; manual verification required before any repeat." if outcome_unknown else (cap_result.error or "Capability execution failed"),
                recoverable=not outcome_unknown,
                category=ErrorCategory.PERMISSION if outcome_unknown else categorize_error(cap_result.error),
                details={
                    "capability_result": capability_payload,
                    # Mirror key guard fields at top-level for compatibility with
                    # older consumers that do not unpack capability_result.
                    "safety_decision": capability_payload.get("safety_decision"),
                    "hitl_request": capability_payload.get("hitl_request"),
                    "error_code": capability_payload.get("error_code"),
                    "effect_unknown": outcome_unknown,
                    "rollback_applied": rollback_applied,
                },
                why_not_response_id=why_not_id,
            )
            result.result = capability_payload
            if isinstance(result.result, dict):
                result.result.setdefault("rollback_applied", rollback_applied)
                result.result["evidence_pack"] = evidence_pack
                result.result["policy_evaluation"] = policy_evaluation_payload
                result.result["sandbox_decision"] = sandbox_decision_payload
                result.result["trust_resolution"] = trust_resolution_payload
            result.observation = self._build_observation(cap_result.data)
            result.mark_completed(success=False)
            ensure_adapter_result_contract(capability=call.capability, result=result)
            self._register_trust_execution(
                call=call,
                success=False,
                evidence_pack=evidence_pack,
                trust_resolution=trust_resolution_payload,
                result_payload=dict(cap_result.data or {}),
            )
            return result
        except AdapterContractViolation as exc:
            logger.warning("Adapter contract violation", capability=call.capability, error=str(exc))
            blocked = await self._build_blocked_result(
                call=call,
                code="ADAPTER_CONTRACT_VIOLATION",
                message=f"Adapter contract violation: {exc}",
                category=ErrorCategory.VALIDATION,
                details={"error_code": "adapter_contract_violation"},
            )
            return blocked
        except SandboxViolation as exc:
            logger.warning("Sandbox violation", capability=call.capability, error=str(exc))
            blocked = await self._build_blocked_result(
                call=call,
                code="SANDBOX_VIOLATION",
                message=f"Sandbox policy violation: {exc}",
                category=ErrorCategory.PERMISSION,
                details={"error_code": "sandbox_violation"},
            )
            return blocked
        except Exception as exc:  # noqa: BLE001
            logger.exception("HandExecutor execution failed", capability=call.capability)
            if effect_reservation is not None and not capability_invoked:
                await self._release_effect_reservation(effect_reservation, reason="pre_invoke_exception")
            if rollback_token is not None:
                try:
                    self._rollback_manager.rollback(rollback_token)
                except Exception as rollback_exc:  # noqa: BLE001
                    logger.debug("Rollback after exception failed", error=str(rollback_exc))
            await self._failure_analyzer.record_failure(
                error_message=str(exc),
                component="hand.executor",
                context={
                    "call_id": call.call_id,
                    "capability": call.capability,
                    "trace_id": call.context.trace_id,
                    "step_id": call.context.step_id,
                },
            )
            return self._system_error_result(call, str(exc))

    async def _execute_capability(
        self,
        *,
        hand: Any,  # noqa: ANN401
        call: CapabilityCall,
        execution_parameters: dict[str, Any],
        context_payload: dict[str, Any],
    ) -> CapabilityResult:
        try:
            if not self._scope_matches(call):
                return CapabilityResult.fail("Task runtime scope is invalid", data={"safety_decision": "block", "error_code": "task_scope_invalid"})
            if self._remote_runner_gateway.should_delegate(call):
                remote_response = await self._remote_runner_gateway.execute(
                    call=call,
                    execute_fn=hand.execute,
                )
                await HandTelemetry.emit_security(
                    call=call,
                    code=HandSecurityCode.HAND_REMOTE_RUNNER_DELEGATED,
                    reason_code="remote_runner_delegated",
                    rationale="Capability delegated to isolated remote runner path.",
                    message="Remote runner delegation applied.",
                    extra_context={
                        "remote_run_id": remote_response.remote_run_id,
                        "runner_identity": remote_response.runner_identity,
                    },
                )
                delegated = remote_response.result
                delegated.metadata = dict(delegated.metadata or {})
                delegated.data = dict(delegated.data or {})
                delegated.metadata["remote_runner"] = {
                    "delegated": True,
                    "remote_run_id": remote_response.remote_run_id,
                    "runner_identity": remote_response.runner_identity,
                    "endpoint": get_settings().tooling_execution.remote_runner.endpoint,
                }
                delegated.data["remote_runner"] = dict(delegated.metadata["remote_runner"])
                return delegated
            if self._should_use_windows_reliability(call):
                guard_ready = await self._reliability_guard.initialize()
                if guard_ready:
                    scope = self._desktop_scope(execution_parameters)
                    async with self._reliability_guard.reliable_action(
                        call.capability,
                        capability=call.capability,
                        parameters=execution_parameters,
                        uiref=execution_parameters.get("uiref") if isinstance(execution_parameters.get("uiref"), dict) else None,
                        scope=scope,
                        trace_id=call.context.trace_id,
                        session_id=call.context.session_id,
                    ):
                        return await hand.execute(call.capability, execution_parameters, context_payload)
            return await hand.execute(call.capability, execution_parameters, context_payload)
        except WindowsReliabilityAmbiguityError as exc:
            return CapabilityResult.fail(
                "Desktop UIRef ambiguity requires human selection",
                data={
                    "safety_decision": "require_human",
                    "error_code": HandSecurityCode.HAND_DESKTOP_AMBIGUOUS_UIREF,
                    "reason": str(exc),
                    "candidates": getattr(exc, "candidates", []),
                },
            )

    @staticmethod
    def _desktop_scope(parameters: dict[str, Any]) -> dict[str, Any] | None:
        scope = {
            "window_handle": parameters.get("window_handle"),
            "window_pid": parameters.get("window_pid"),
            "window_title": parameters.get("window_title"),
            "process_name": parameters.get("process_name"),
        }
        scope = {k: v for k, v in scope.items() if v is not None}
        return scope or None

    @staticmethod
    def _has_confirmation_signal(call: CapabilityCall, metadata: dict[str, Any]) -> bool:
        return current_task_scope() is None and bool(call.confirmation_token or metadata.get("phase2_approved", False))

    @staticmethod
    def _is_phase2_approved(call: CapabilityCall) -> bool:
        if current_task_scope() is not None:
            return False
        metadata = dict(call.context.metadata or {})
        if bool(metadata.get("allow_single_phase_submit", False)):
            return True
        if bool(metadata.get("phase2_approved", False)):
            return True
        return bool(call.confirmation_token)

    @staticmethod
    def _build_hitl_request(
        call: CapabilityCall,
        reason: str,
        reason_code: str | None,
        *,
        policy_evaluation: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        base = {
            "request_id": f"hand_{call.context.session_id}_{call.context.step_id}_{call.call_id}",
            "reason": reason_code or "hand_policy_requires_human",
            "context": {
                "capability": call.capability,
                "reason": reason,
                "trace_id": call.context.trace_id,
                "step_id": call.context.step_id,
            },
            "timeout_seconds": 300,
        }
        if str(reason_code or "") == "action_domain_not_allowlisted":
            policy_details = (
                dict(policy_evaluation.get("details") or {})
                if isinstance(policy_evaluation, dict) and isinstance(policy_evaluation.get("details"), dict)
                else {}
            )
            runtime_url = str(policy_details.get("runtime_url") or "").strip()
            domain = str(policy_details.get("domain") or "").strip()
            options = list(policy_details.get("options") or ["add_to_allowlist", "block", "cancel"])
            base["reason"] = "policy_wall_domain_not_allowlisted"
            base["options"] = options
            base["context"].update(
                {
                    "policy_wall_decision_kind": str(policy_details.get("hitl_decision_kind") or "domain_allowlist_review"),
                    "policy_reason_code": str(reason_code or ""),
                    "runtime_url": runtime_url,
                    "domain": domain,
                    "options": options,
                    "question": (
                        f"Domain '{domain or runtime_url}' is not in policy allowlist. "
                        "Do you want to add it to allowlist, block it, or cancel?"
                    ),
                },
            )
            base["user_explanation"] = (
                f"دامنه {domain or runtime_url} در allowlist نیست. لطفاً مشخص کنید این دامنه "
                "به allowlist اضافه شود، بلاک شود، یا فرآیند بدون تغییر لغو شود."
            )
            base["action_summary"] = f"{call.capability} -> {runtime_url or domain or 'unknown domain'}"
            base["risk_description"] = "Navigating to a domain outside the policy allowlist requires explicit user decision."
            base["if_approved"] = "The domain will be added to the runtime policy allowlist and the action can be retried."
            base["if_rejected"] = "You can block the domain permanently (runtime override) or cancel without changing policy."
        return base

    async def _collect_pre_evidence(
        self,
        *,
        hand: Any,  # noqa: ANN401
        call: CapabilityCall,
        execution_parameters: dict[str, Any],
    ) -> dict[str, Any]:
        evidence: dict[str, Any] = {
            "captured_at": datetime.now(UTC).isoformat(),
            "capability": call.capability,
            "step_id": call.context.step_id,
        }
        if call.capability.startswith("web.") and hasattr(hand, "get_web_current_url"):
            try:
                before_url = await hand.get_web_current_url()
            except Exception:  # noqa: BLE001
                before_url = None
            if isinstance(before_url, str) and before_url.strip():
                evidence["before_url"] = before_url.strip()

        if call.capability.startswith("desktop."):
            evidence["before_window_signature"] = self._window_signature(execution_parameters)
        return evidence

    @staticmethod
    def _window_signature(parameters: dict[str, Any]) -> dict[str, Any]:
        return {
            "window_handle": parameters.get("window_handle"),
            "window_pid": parameters.get("window_pid"),
            "window_title": parameters.get("window_title"),
            "process_name": parameters.get("process_name"),
        }

    def _build_evidence_pack(
        self,
        *,
        call: CapabilityCall,
        execution_parameters: dict[str, Any],
        pre_evidence: dict[str, Any],
        payload: dict[str, Any] | None,
        runtime_current_url: str | None,
        success: bool,
        status: str,
        policy_evaluation: dict[str, Any],
        sandbox_decision: dict[str, Any],
        trust_resolution: dict[str, Any],
    ) -> dict[str, Any]:
        data = dict(payload or {})
        before_url = pre_evidence.get("before_url")
        after_url = runtime_current_url or data.get("current_url") or data.get("page_url") or data.get("url")
        redirect_chain = data.get("redirect_chain") if isinstance(data.get("redirect_chain"), list) else []
        before_sig = pre_evidence.get("before_window_signature")
        after_sig = self._window_signature(data) if call.capability.startswith("desktop.") else None

        screenshot_before = str(pre_evidence.get("screenshot_ref") or "")
        screenshot_after = str(data.get("screenshot_ref") or "")
        evidence_material = {
            "capability": call.capability,
            "before_url": before_url,
            "after_url": after_url,
            "redirect_chain": redirect_chain,
            "before_window_signature": before_sig,
            "after_window_signature": after_sig,
            "locator": execution_parameters.get("selector")
            or execution_parameters.get("text")
            or execution_parameters.get("uiref")
            or execution_parameters.get("uiref_id"),
            "screenshot_before_hash": self._hash_text(screenshot_before),
            "screenshot_after_hash": self._hash_text(screenshot_after),
        }
        temp_result = ExecutionResult(
            call_id=call.call_id,
            success=bool(success),
            status=str(status),
            result=dict(data),
        )
        temp_result.mark_completed(success=bool(success))
        artifact_refs: list[dict[str, Any]] = []
        if isinstance(data.get("screenshot_ref"), str) and data.get("screenshot_ref"):
            artifact_refs.append(
                {
                    "ref": str(data.get("screenshot_ref")),
                    "ref_type": "screenshot",
                    "metadata": {"phase": "after"},
                },
            )
        if isinstance(pre_evidence.get("screenshot_ref"), str) and pre_evidence.get("screenshot_ref"):
            artifact_refs.append(
                {
                    "ref": str(pre_evidence.get("screenshot_ref")),
                    "ref_type": "screenshot",
                    "metadata": {"phase": "before"},
                },
            )
        remote_meta = data.get("remote_runner")
        if isinstance(remote_meta, dict) and isinstance(remote_meta.get("remote_run_id"), str):
            artifact_refs.append(
                {
                    "ref": str(remote_meta.get("remote_run_id")),
                    "ref_type": "remote_run",
                    "metadata": {"endpoint": remote_meta.get("endpoint")},
                },
            )
        typed_pack = build_execution_evidence_pack(
            call=call,
            execution_result=temp_result,
            before_state=evidence_material,
            parameters=execution_parameters,
            policy_evaluation=policy_evaluation,
            sandbox=sandbox_decision,
            trust=trust_resolution,
            artifact_refs=artifact_refs,
        )
        merged = typed_pack.model_dump(mode="json")
        # Backward-compatible legacy fields for existing dashboards/tests.
        merged.update(evidence_material)
        return merged

    @staticmethod
    def _hash_text(text: str) -> str | None:
        value = str(text or "").strip()
        if not value:
            return None
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    @staticmethod
    def _hash_json(payload: dict[str, Any]) -> str:
        blob = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()

    @staticmethod
    def _evidence_ref(payload: dict[str, Any]) -> str:
        blob = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()

    @staticmethod
    def _build_execution_context_payload(
        *,
        call: CapabilityCall,
        attempt: int,
        execution_parameters: dict[str, Any],
        idempotency_key: str,
        planned_effect_fingerprint: str | None,
    ) -> dict[str, Any]:
        metadata = dict(call.context.metadata or {})
        metadata.update(
            {
                "trace_id": call.context.trace_id,
                "routing_decision_id": call.context.routing_decision_id,
                "trust_level": call.context.trust_level,
                "intent_id": call.intent_id,
                "goal_domain": metadata.get("goal_domain"),
                "approved_domains": metadata.get("approved_domains", []),
                "automation_mode": bool(metadata.get("automation_mode", False)),
                "user_preferences": metadata.get("user_preferences", {}),
                "attempt": attempt,
                "parameters_fingerprint": hashlib.sha256(
                    json.dumps(execution_parameters, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8"),
                ).hexdigest()[:16],
            },
        )
        metadata, _ = apply_boundary_policy_to_payload(
            metadata,
            boundary_name="hand_external_tool",
        )
        return {
            "session_id": call.context.session_id,
            "step_id": call.context.step_id,
            "domain": metadata.get("goal_domain") or ("desktop" if call.capability.startswith("desktop.") else "web"),
            "timeout": max(1, call.execution_config.timeout_ms // 1000),
            "retry_count": max(0, call.execution_config.retry_count),
            "attempt": attempt,
            "idempotency_key": idempotency_key,
            "planned_effect_fingerprint": planned_effect_fingerprint,
            "metadata": metadata,
        }

    @staticmethod
    def _tenant_id(call: CapabilityCall, execution_parameters: dict[str, Any]) -> str:
        scope = current_task_scope()
        if scope is not None:
            return "scope-v1:" + hashlib.sha256(scope.user_id.encode()).hexdigest()
        metadata = call.context.metadata if isinstance(call.context.metadata, dict) else {}
        raw = str(
            metadata.get("tenant_id")
            or execution_parameters.get("tenant_id")
            or execution_parameters.get("user_id")
            or call.context.session_id,
        )
        if raw.startswith(("scope-v1:", "cli-v1:")):
            return "cli-v1:" + hashlib.sha256(raw.encode()).hexdigest()
        return raw

    def _register_trust_execution(
        self,
        *,
        call: CapabilityCall,
        success: bool,
        evidence_pack: dict[str, Any],
        trust_resolution: dict[str, Any],
        result_payload: dict[str, Any] | None = None,
    ) -> None:
        if not bool(trust_resolution.get("enabled", False)):
            return
        evidence_quality = 1.0
        if isinstance(evidence_pack, dict):
            artifacts = evidence_pack.get("artifacts")
            if isinstance(artifacts, list) and len(artifacts) == 0:
                evidence_quality = 0.85
        metadata = call.context.metadata if isinstance(call.context.metadata, dict) else {}
        payload = dict(result_payload or {})
        mcp_server = str(
            payload.get("mcp_server_used")
            or metadata.get("mcp_server")
            or metadata.get("mcp_id")
            or "local",
        )
        self._trust_registry.record_execution(
            tool_id=call.capability,
            mcp_server=mcp_server,
            success=bool(success),
            evidence_quality=evidence_quality,
            run_id=call.context.session_id,
            step_id=call.context.step_id,
        )

    @staticmethod
    def _feature_flag_enabled(flag: str, *, subject_id: str | None = None) -> bool:
        if subject_id:
            try:
                return bool(is_feature_enabled(flag, subject_id=subject_id))
            except TypeError:
                pass
        return bool(is_feature_enabled(flag))

    @staticmethod
    def _trust_scoring_target(metadata: dict[str, Any]) -> str | None:
        raw = str(metadata.get("mcp_server") or metadata.get("mcp_id") or "").strip()
        if not raw:
            return None
        if raw.lower() in {"local", "none"}:
            return None
        return raw

    @staticmethod
    def _adapter_id(call: CapabilityCall) -> str:
        capability = str(call.capability or "")
        prefix = capability.split(".", maxsplit=1)[0] if capability else "unknown"
        return f"hand.{prefix}"

    async def _apply_runtime_guards(
        self,
        *,
        call: CapabilityCall,
        cap_result: CapabilityResult,
        runtime_current_url: str | None,
        idempotency_key: str,
        effect_may_have_happened: bool = False,
    ) -> CapabilityResult:
        payload = dict(cap_result.data) if isinstance(cap_result.data, dict) else {}
        sanitization = ObservationSanitizer.sanitize(payload=payload, source=call.capability)
        payload = sanitization.payload

        if sanitization.risk_flags:
            await HandTelemetry.emit_security(
                call=call,
                code=HandSecurityCode.HAND_SIDE_EFFECT_REQUIRES_HITL,
                message="Untrusted observation contains instruction-like content",
                reason_code="prompt_injection_suspected",
                rationale="Observation includes prompt-injection cues",
                extra_context={
                    "risk_flags": sanitization.risk_flags,
                    "trust_boundary": sanitization.trust_boundary,
                    "idempotency_key": idempotency_key,
                },
            )

        approved_domains = []
        metadata = dict(call.context.metadata or {})
        if sanitization.risk_flags:
            merged_flags = metadata.get("risk_flags") if isinstance(metadata.get("risk_flags"), list) else []
            metadata["risk_flags"] = sorted(set([*(str(item) for item in merged_flags), *sanitization.risk_flags]))
        if isinstance(metadata.get("approved_domains"), list):
            approved_domains = metadata.get("approved_domains", [])

        # Adapters commonly report a workspace-relative result path.  Evaluate
        # that path in the same workspace scope as the input call; otherwise a
        # valid local write can be performed and then falsely rejected by the
        # post-execution policy as a repository-root path.
        policy_payload = dict(payload)
        workspace_root = str(metadata.get("workspace_root") or "").strip()
        if workspace_root:
            for key in ("path", "target_path", "file_path"):
                value = policy_payload.get(key)
                if isinstance(value, str) and value.strip() and not Path(value).is_absolute():
                    policy_payload[key] = str(Path(workspace_root) / value)
        runtime_policy = self._action_firewall.evaluate(
            capability=call.capability,
            parameters=policy_payload,
            metadata=metadata,
            runtime_url=runtime_current_url,
            requires_confirmation=self._has_confirmation_signal(call, metadata),
        )
        if runtime_policy.policy.decision.value != "allow":
            violation_payload = {
                **({} if current_task_scope() is not None and call.capability.startswith("web.") else payload),
                "safety_decision": (
                    "block"
                    if runtime_policy.policy.decision.value in {"deny", "quarantine"}
                    else "require_human"
                ),
                "error_code": runtime_policy.policy.reason_code,
                "reason": runtime_policy.policy.remediation_hint,
                "current_url": runtime_current_url,
                "policy_evaluation": runtime_policy.policy.model_dump(mode="json"),
                "status": "failed",
                "effect_unknown": (effect_may_have_happened and cap_result.success) or payload.get("effect_unknown") is True,
            }
            await HandTelemetry.emit_security(
                call=call,
                code=HandSecurityCode.HAND_SIDE_EFFECT_REQUIRES_HITL,
                message=runtime_policy.policy.remediation_hint,
                reason_code=runtime_policy.policy.reason_code,
                rationale=runtime_policy.policy.remediation_hint,
                evidence_ref=self._evidence_ref(violation_payload),
                extra_context={"idempotency_key": idempotency_key, "source": "policy_wall_runtime"},
            )
            return CapabilityResult.fail(
                runtime_policy.policy.remediation_hint,
                data=violation_payload,
            )

        decision = self._domain_guard.evaluate(
            url=runtime_current_url,
            capability=call.capability,
            domain_context=str(metadata.get("goal_domain") or call.context.domain or "job_apply"),
            approved_domains=approved_domains,
            session_id=call.context.session_id,
            step_id=call.context.step_id,
        )
        if not decision.allowed:
            reason_code = str(decision.error_code or "runtime_domain_violation")
            event_code = (
                HandSecurityCode.HAND_SSRF_BLOCKED
                if reason_code == "runtime_destination_blocked"
                else HandSecurityCode.HAND_DOMAIN_VIOLATION
            )
            violation_payload = {
                **({} if current_task_scope() is not None and call.capability.startswith("web.") else payload),
                "safety_decision": "require_human" if decision.require_human else "block",
                "error_code": reason_code,
                "reason": decision.reason,
                "current_url": runtime_current_url,
                "hitl_request": decision.hitl_request,
                "canonical_url": decision.canonical_url,
                "canonical_host": decision.canonical_host,
                "status": "failed",
                "effect_unknown": (effect_may_have_happened and cap_result.success) or payload.get("effect_unknown") is True,
            }
            await HandTelemetry.emit_security(
                call=call,
                code=event_code,
                message=decision.reason,
                reason_code=reason_code,
                rationale=decision.reason,
                evidence_ref=self._evidence_ref(violation_payload),
                extra_context={
                    "url": runtime_current_url,
                    "canonical_url": decision.canonical_url,
                    "canonical_host": decision.canonical_host,
                    "idempotency_key": idempotency_key,
                    "source": "hand_runtime_domain_guard",
                },
            )
            return CapabilityResult.fail(decision.reason or "runtime_domain_violation", data=violation_payload)

        cap_result.data = payload
        return cap_result

    def _remember(self, idempotency_key: str, result: ExecutionResult) -> None:
        self._idempotency_cache[idempotency_key] = result.model_copy(deep=True)

    async def _release_effect_reservation(
        self,
        reservation: Any,  # noqa: ANN401
        *,
        reason: str,
    ) -> None:
        if reservation is None:
            return
        try:
            if reservation.action_class == ActionSafetyClass.SAFE_READ:
                return
            released = await self._effect_ledger.release(
                ledger_key=reservation.key,
                owner=reservation.owner,
            )
            if not released:
                logger.debug(
                    "Effect reservation release skipped",
                    key=reservation.key,
                    reason=reason,
                )
        except Exception as exc:  # noqa: BLE001
            logger.debug(
                "Failed to release effect reservation",
                error=str(exc),
                reason=reason,
            )

    @staticmethod
    def _is_idempotency_cacheable(result: ExecutionResult) -> bool:
        if not bool(getattr(result, "success", False)):
            return False
        if getattr(result, "error", None) is not None:
            return False
        details = (
            dict(result.error.details)
            if result.error is not None and isinstance(result.error.details, dict)
            else {}
        )
        nested_capability_result = (
            dict(details.get("capability_result"))
            if isinstance(details.get("capability_result"), dict)
            else {}
        )
        payload = dict(result.result) if isinstance(result.result, dict) else {}
        safety_decision = str(
            details.get("safety_decision")
            or nested_capability_result.get("safety_decision")
            or payload.get("safety_decision")
            or "",
        ).strip().lower()
        if safety_decision in {"require_human", "block"}:
            return False
        if isinstance(details.get("hitl_request"), dict):
            return False
        if isinstance(nested_capability_result.get("hitl_request"), dict):
            return False
        if isinstance(payload.get("hitl_request"), dict):
            return False
        return True

    @staticmethod
    def _build_observation(payload: dict[str, Any] | None) -> Observation | None:
        if not payload or not isinstance(payload, dict):
            return None
        metadata = payload.get("metadata") if isinstance(payload.get("metadata"), dict) else {}
        return Observation(
            screenshot_ref=payload.get("screenshot_ref"),
            current_url=payload.get("current_url") or payload.get("page_url") or payload.get("url"),
            blockers=payload.get("blockers") or [],
            visible_ui_refs=payload.get("visible_ui_refs") or [],
            window_title=payload.get("window_title"),
            process_name=payload.get("process_name"),
            observation_ref=metadata.get("observation_ref"),
        )

    @staticmethod
    def _sanitize_execution_parameters(parameters: dict[str, Any]) -> dict[str, Any]:
        """Strip runtime tuning keys to enforce ExecutionConfig source-of-truth."""
        sanitized = dict(parameters or {})
        for key in ("timeout", "timeout_ms", "retry_count", "retry", "backoff", "backoff_ms"):
            sanitized.pop(key, None)
        return sanitized

    async def _runtime_current_url(
        self,
        hand: Any,  # noqa: ANN401
        call: CapabilityCall,
        cap_result: CapabilityResult,
    ) -> str | None:
        if not call.capability.startswith("web."):
            return None
        source_url: str | None = None
        if hasattr(hand, "get_web_current_url"):
            try:
                observed = await hand.get_web_current_url()
                if isinstance(observed, str) and observed.strip():
                    source_url = observed.strip()
            except Exception as exc:  # noqa: BLE001
                logger.debug("Failed to read runtime browser URL from source-of-truth", error=str(exc))
        payload = cap_result.data if isinstance(cap_result.data, dict) else {}
        normalized = policy_rules.normalize_runtime_destination(payload, source_url)
        if normalized:
            return normalized.strip()
        if source_url:
            return source_url
        for key in ("current_url", "page_url", "url"):
            value = payload.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        return None

    @staticmethod
    def _normalize_capability_result(
        cap_result: CapabilityResult,
        *,
        runtime_current_url: str | None,
    ) -> CapabilityResult:
        payload = dict(cap_result.data) if isinstance(cap_result.data, dict) else {}
        payload.setdefault("status", "ok" if cap_result.success else "failed")
        if runtime_current_url:
            payload["current_url"] = runtime_current_url
        cap_result.data = payload
        return cap_result

    @staticmethod
    def _runtime_output_violation(
        *,
        call: CapabilityCall,
        payload: dict[str, Any] | None,
    ) -> dict[str, Any] | None:
        metadata = call.context.metadata if isinstance(call.context.metadata, dict) else {}
        expected_raw = metadata.get("expected_output_keys")
        if not isinstance(expected_raw, list) or not expected_raw:
            return None

        expected_keys = [str(item).strip() for item in expected_raw if str(item).strip()]
        if not expected_keys:
            return None

        data = payload if isinstance(payload, dict) else {}
        missing = [key for key in expected_keys if key not in data]
        if not missing:
            return None

        return {
            "message": "Runtime guardrail blocked unexpected tool output",
            "details": {
                "expected_output_keys": expected_keys,
                "missing_output_keys": missing,
            },
        }

    async def _build_blocked_result(
        self,
        *,
        call: CapabilityCall,
        code: str,
        message: str,
        category: ErrorCategory,
        details: dict[str, Any] | None = None,
        result_payload: dict[str, Any] | None = None,
    ) -> ExecutionResult:
        why_not_id = await self._why_not_id(call)
        result = ExecutionResult(
            call_id=call.call_id,
            success=False,
            status="blocked",
            error=ExecutionError(
                code=code,
                message=message,
                recoverable=False,
                category=category,
                details=details,
                why_not_response_id=why_not_id,
            ),
            result=dict(result_payload or {}),
        )
        result.mark_completed(success=False)
        return result

    def _system_error_result(self, call: CapabilityCall, error: str) -> ExecutionResult:
        result = ExecutionResult(
            call_id=call.call_id,
            success=False,
            status="failed",
            error=ExecutionError(
                code="SYSTEM_ERROR",
                message=str(error),
                recoverable=False,
                category=ErrorCategory.SYSTEM,
            ),
        )
        result.mark_completed(success=False)
        return result

    async def _why_not_id(self, call: CapabilityCall) -> str | None:
        try:
            response = await self._inspector.inspect(
                action=call.capability,
                trace_id=call.context.trace_id,
                step_id=call.context.step_id,
                intent_id=call.intent_id,
            )
            return response.response_id
        except Exception:  # noqa: BLE001
            return None

    @staticmethod
    async def _emit_started(call: CapabilityCall) -> None:
        try:
            await HandTelemetry.emit_info(
                event_type=EventType.HAND_EXECUTION_STARTED,
                call=call,
                payload={
                    "capability": call.capability,
                },
            )
        except Exception:  # noqa: BLE001
            return

    @staticmethod
    async def _emit_completed(call: CapabilityCall, result: ExecutionResult) -> None:
        try:
            await HandTelemetry.emit_info(
                event_type=EventType.HAND_EXECUTION_COMPLETED,
                call=call,
                payload={
                    "capability": call.capability,
                    "success": result.success,
                    "status": result.status,
                    "duration_ms": result.duration_ms,
                },
            )
        except Exception:  # noqa: BLE001
            return

    @staticmethod
    def _should_use_windows_reliability(call: CapabilityCall) -> bool:
        if not call.execution_config.windows_reliability_enabled:
            return False
        if not is_feature_enabled("FEATURE_WINDOWS_RELIABILITY_GUARD"):
            return False
        return call.capability.startswith("desktop.")


_executor: HandExecutor | None = None


def get_hand_executor() -> HandExecutor:
    """Return singleton HandExecutor."""
    scope = current_task_scope()
    if scope is not None:
        return scope.service("hand_executor", HandExecutor)
    global _executor  # noqa: PLW0603
    if _executor is None:
        _executor = HandExecutor()
    return _executor
