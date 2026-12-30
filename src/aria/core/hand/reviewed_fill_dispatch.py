"""One reviewed text-fill experiment; intentionally no planner or API route.

Requires the explicit default-off feature flag AND an injected test transport.
The experiment is not a production egress boundary. No raw action value is
serialized into a CapabilityCall, telemetry, result or learning record.
"""

from __future__ import annotations

import asyncio
import hashlib
from typing import Any
from uuid import uuid4

from aria.core.config import is_feature_enabled
from aria.core.hand.capability import Capability
from aria.core.hand.guards.reviewed_fill_readiness import ReviewedFillReadiness
from aria.core.hand.guards.scoped_action_approval import get_scoped_action_approvals
from aria.core.hand.guards.scoped_text_fill_target import _hash, _snapshot
from aria.core.policy_wall.rules import detect_prompt_injection, detect_tool_smuggling
from aria.core.reliability.effect_ledger import ActionSafetyClass, EffectLedger
from aria.core.safety.safety_gate import SafetyDecision, get_safety_gate
from aria.core.schemas.execution import (
    CapabilityCall,
    ErrorCategory,
    ExecutionContext,
    ExecutionError,
    ExecutionResult,
)
from aria.core.task_scope import PREPARED_TEXT_FILL_SERVICE, active_task_scope, current_task_scope

_FLAG = "FEATURE_REVIEWED_FILL_INTERNAL_EXPERIMENT"


def _result(code: str, *, success: bool = False, attempted: bool = False) -> ExecutionResult:
    result = ExecutionResult(
        call_id=f"reviewed_fill_{uuid4().hex[:12]}",
        success=success,
        status="completed" if success else ("uncertain" if attempted else "blocked"),
        result={"reviewed_fill": True, "attempted": attempted, "dom_value_observed": success, "code": code},
        error=None if success else ExecutionError(code=code, message="Reviewed fill did not complete as verified",
                                                  recoverable=False, category=ErrorCategory.PERMISSION),
        learning_eligible=False,
        semantic_success=success,
        semantic_score=1.0 if success else 0.0,
    )
    result.mark_completed(success=success)
    # mark_completed normalizes status; preserve the distinction for callers.
    result.status = "completed" if success else ("uncertain" if attempted else "blocked")
    return result


def _enabled(session: str) -> bool:
    return bool(is_feature_enabled(_FLAG, subject_id=session)
                and not is_feature_enabled("PHASE9_KILL_SWITCH_DISABLE_HAND_EXECUTION", subject_id=session)
                and not is_feature_enabled("PHASE9_KILL_SWITCH_QUARANTINE_NEW_RUNS", subject_id=session))


def _test_transport(proof: ReviewedFillReadiness) -> bool:
    lease = proof._prepared._adapter._proxy_lease
    return bool(lease is not None and lease.is_injected_test_transport())


async def dispatch_reviewed_fill(executor: Any, proof: Any) -> ExecutionResult:
    """Private, one-shot exact fill with all independent checks intact."""
    if type(proof) is not ReviewedFillReadiness:
        return _result("REVIEW_INVALID")
    scope = current_task_scope()
    if scope is None or active_task_scope(scope.session_id) is not scope or executor._runtime_scope is not scope:
        return _result("REVIEW_SCOPE_INVALID")
    try:
        if not _enabled(scope.session_id) or not _test_transport(proof):
            return _result("REVIEW_EXPERIMENT_DISABLED")
        # Share the exact prepared-target lifecycle lock with issue/close;
        # no new review can replace its DOM handle mid-dispatch.
        lock = scope.service("scoped_text_fill_lock", asyncio.Lock)
        async with lock:
            return await _dispatch_locked(executor, proof)
    except Exception:  # noqa: BLE001
        return _result("REVIEW_CHECK_FAILED")


async def _dispatch_locked(executor: Any, proof: ReviewedFillReadiness) -> ExecutionResult:
    scope = proof._scope
    target = proof._prepared
    ledger = None
    reservation = None
    invoked = False
    consumed = False
    try:
        boundary = await proof.boundary_context()
        captured = await proof.inspect_restrictive_metadata()
        if boundary is None or captured is None or not _enabled(scope.session_id) or not _test_transport(proof):
            return _result("REVIEW_INVALID")
        # No external tool, untrusted adapter, or irreversible intent can
        # borrow local reviewed text-fill authority.
        if (executor._trust_scoring_target(captured) is not None
                or captured.get("external_tool") or captured.get("irreversible_action")
                or captured.get("ambiguous_action")):
            return _result("REVIEW_EXTERNAL_OR_AMBIGUOUS")
        call = CapabilityCall(capability="web.fill", context=ExecutionContext(
            session_id=scope.session_id, step_id=target.step_id))
        if executor._remote_runner_gateway.should_delegate(call):
            return _result("REVIEW_REMOTE_DELEGATION_DENIED")
        if not await executor._permission_checker.check_reviewed_fill(proof):
            return _result("REVIEW_PERMISSION_DENIED")
        if not await executor._action_firewall.check_reviewed_fill(proof):
            return _result("REVIEW_FIREWALL_DENIED")
        if not await executor._sandbox_enforcer.check_reviewed_fill(proof):
            return _result("REVIEW_SANDBOX_DENIED")
        if not (await executor._safety_matrix.evaluate_reviewed_fill(proof)).allowed:
            return _result("REVIEW_MATRIX_DENIED")
        allowed, _ = await executor._trust_gate.check_reviewed_fill(proof)
        if not allowed:
            return _result("REVIEW_TRUST_DENIED")
        safety = get_safety_gate()
        if (await safety.check_reviewed_fill(proof)).decision != SafetyDecision.ALLOW:
            return _result("REVIEW_SAFETY_DENIED")
        # Ordinary text filling can trigger page-side JS. Use conservative
        # irreversible ledger treatment and an opaque digest, not raw data.
        binding = target._challenge_binding
        if not binding:
            return _result("REVIEW_INVALID")
        key = hashlib.sha256(f"{scope.user_id}:{scope.session_id}:{target.step_id}:{proof._request_id}:{binding['binding_id']}".encode()).hexdigest()
        async def state_store():
            return proof._store
        ledger = EffectLedger(state_store_factory=state_store)
        reservation = await ledger.prepare(
            tenant_id=scope.user_id, idempotency_key=f"review-fill:{key}", adapter_id="hand.web.reviewed",
            action_type="web.fill", action_class=ActionSafetyClass.IRREVERSIBLE_WRITE,
            parameters={"resource_id": target._target_id, "digest": binding["parameters_sha256"]},
        )
        if not reservation.allowed or reservation.already_applied:
            reservation = None
            return _result("REVIEW_EFFECT_ALREADY_RESERVED")
        # Re-read guards before CAS; nothing in caller metadata establishes
        # authority, including a confirmation flag or Teacher/Judge output.
        if (not _enabled(scope.session_id) or not _test_transport(proof)
                or not await executor._permission_checker.check_reviewed_fill(proof)
                or not await executor._action_firewall.check_reviewed_fill(proof)
                or not await executor._sandbox_enforcer.check_reviewed_fill(proof)
                or not (await executor._safety_matrix.evaluate_reviewed_fill(proof)).allowed
                or not (await executor._trust_gate.check_reviewed_fill(proof))[0]
                or (await safety.check_reviewed_fill(proof)).decision != SafetyDecision.ALLOW
                or not await proof.validate_current()):
            return _result("REVIEW_GUARD_CHANGED")
        rate = await safety.rate_limiter.consume(scope.user_id, safety._get_rate_action("web.fill"))
        if not rate.allowed:
            return _result("REVIEW_RATE_DENIED")
        # Snapshot exact prior field. Never export the value or raw DOM.
        before = await _snapshot(target._element, target._observed_url)
        if before is None or _hash(before) != target._snapshot_sha256:
            return _result("REVIEW_TARGET_CHANGED")
        expected = _hash({**before, "value": target._value})
        consumed = await get_scoped_action_approvals().consume(
            proof._store, request_id=proof._request_id, step_id=target.step_id, capability="web.fill",
            observed_url=target._observed_url, parameters=target._binding_parameters(),
        )
        if not consumed:
            return _result("REVIEW_ALREADY_CONSUMED")
        # CAS burned: do not fall back, renew or reacquire target. Check
        # independent late security observations and then the original node.
        if (not _enabled(scope.session_id) or not _test_transport(proof)
                or active_task_scope(scope.session_id) is not scope
                or scope.services.get(PREPARED_TEXT_FILL_SERVICE) is not target):
            return _result("REVIEW_SCOPE_REVOKED")
        source = await target._page.content()
        if (not isinstance(source, str) or len(source) > 2_000_000 or detect_prompt_injection(source)
                or detect_tool_smuggling(source)
                or (await safety.captcha_handler.detect_captcha(page_source=source)).detected):
            return _result("REVIEW_LATE_RISK")
        if (not await target.still_matches(step_id=target.step_id, label=target._label, value=target._value)
                or not _enabled(scope.session_id) or not _test_transport(proof)
                or scope.services.get(PREPARED_TEXT_FILL_SERVICE) is not target):
            return _result("REVIEW_TARGET_CHANGED_AFTER_CAS")

        invoked = True
        # A retained ElementHandle, not locator.first or a click/type path.
        # A failure is an uncertain effect, not permission to retry.
        await target._element.fill(target._value, timeout=1000)
        after = await _snapshot(target._element, target._observed_url)
        same_document = await target._element.evaluate(
            "(element, doc) => element.ownerDocument === doc && element.isConnected", target._document)
        if (after is None or _hash(after) != expected or not same_document
                or not target._active() or not _test_transport(proof)
                or target._page.url != target._observed_url
                or target._adapter._destination_policy_failure(target._observed_url, Capability.WEB_FILL, target._context) is not None):
            return _result("REVIEW_EFFECT_UNVERIFIED", attempted=True)
        finalized = await ledger.finalize(
            ledger_key=reservation.key, owner=reservation.owner,
            observed_effect_fingerprint=hashlib.sha256(("reviewed-fill-observed:"+expected).encode()).hexdigest(),
            result_payload={"dom_value_observed": True},
        )
        if not finalized:
            return _result("REVIEW_LEDGER_UNVERIFIED", attempted=True)
        return _result("REVIEW_DOM_VALUE_OBSERVED", success=True, attempted=True)
    except Exception:  # noqa: BLE001
        return _result("REVIEW_EXECUTION_UNCERTAIN" if invoked else "REVIEW_CHECK_FAILED", attempted=invoked)
    finally:
        if ledger is not None and reservation is not None and not invoked:
            try:
                await ledger.release(ledger_key=reservation.key, owner=reservation.owner)
            except Exception:  # noqa: BLE001
                pass
        if consumed:
            try:
                # The caller already holds the preparation lifecycle lock.
                await target._close_locked()
            except Exception:  # noqa: BLE001
                pass
