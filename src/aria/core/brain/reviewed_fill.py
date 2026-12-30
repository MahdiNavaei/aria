"""Private Brain coordinator for one exact, fixture-only reviewed text fill.

This is not a planner capability or HTTP/WS route. It deliberately does not
resume a generic graph checkpoint, initialize Hand/browser, or persist the
private label/value in AgentState. A replaced worker cannot resume it.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from uuid import uuid4

from aria.adapters.browser.adapter import BrowserAdapter
from aria.adapters.redis import get_state_store
from aria.core.brain.nodes.hitl import HITLNode
from aria.core.brain.state import HITLRequest, TaskStatus, create_initial_state
from aria.core.hand.executor import HandExecutor
from aria.core.hand.guards.reviewed_fill_readiness import get_reviewed_fill_readiness
from aria.core.hand.guards.scoped_action_approval import REVIEW_KIND
from aria.core.hand.guards.scoped_text_fill_target import PreparedTextFill, prepare_text_fill
from aria.core.hand.reviewed_fill_dispatch import _enabled, _result
from aria.core.schemas.execution import ExecutionContext, ExecutionResult
from aria.core.task_scope import PREPARED_TEXT_FILL_SERVICE, active_task_scope, current_task_scope
from aria.utils.events import event_context


async def run_reviewed_fill_experiment(
    adapter: BrowserAdapter,
    *,
    context: ExecutionContext,
    label: str,
    value: str,
    timeout_seconds: int = 120,
) -> ExecutionResult:
    """Prepare, wait for the owner, and dispatch on the same live worker.

    Only explicitly injected fixture transport is supported. Never retry a
    failed/uncertain effect, even when the exact human approval was obtained.
    """
    scope = current_task_scope()
    if (scope is None or active_task_scope(scope.session_id) is not scope
            or not isinstance(adapter, BrowserAdapter) or context.session_id != scope.session_id
            or type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 300):
        return _result("REVIEW_COORDINATOR_INVALID")
    context = context.model_copy(deep=True)
    lease = adapter._proxy_lease
    page = adapter.page
    if (not _enabled(scope.session_id) or lease is None or not lease.is_injected_test_transport()
            or page is None or not adapter.has_live_review_transport(page, page.url)):
        return _result("REVIEW_EXPERIMENT_DISABLED")
    lock = scope.service("reviewed_fill_coordinator_lock", asyncio.Lock)
    if lock.locked():
        return _result("REVIEW_COORDINATOR_BUSY")
    async with lock:
        prepared: PreparedTextFill | None = None
        store = None
        try:
            store = await get_state_store()
            owner = await store.get_session_state(scope.session_id) or {}
            existing = await store.get_session_state(f"hitl:{scope.session_id}") or {}
            if (str(owner.get("owner_id") or owner.get("user_id") or "") != scope.user_id
                    or existing.get("status") == "pending"
                    or scope.services.get(PREPARED_TEXT_FILL_SERVICE) is not None
                    or active_task_scope(scope.session_id) is not scope):
                return _result("REVIEW_COORDINATOR_BUSY_OR_UNOWNED")
            prepared = await prepare_text_fill(adapter, context=context, label=label, value=value)
            challenge = await prepared.issue()
            state = create_initial_state(scope.session_id, scope.user_id, "Reviewed text fill", context.domain)
            state["hitl_request"] = HITLRequest(
                request_id=str(uuid4()), reason=REVIEW_KIND, context=challenge,
                options=["approve", "reject", "cancel"], timeout_seconds=timeout_seconds,
                user_explanation="Review the exact field and value in the private preview.",
                action_summary="Fill one reviewed text field; no submission.",
            )
            async with event_context(scope.session_id, state["trace_id"]):
                update = await HITLNode(poll_interval=0.1)(state)
                directive = update.get("resume_directive")
                response = update.get("hitl_response")
                rid = directive.get("nonce") if isinstance(directive, dict) else None
                if (update.get("task_status") != TaskStatus.EXECUTING
                        or not isinstance(response, dict) or response.get("action") != "approve"
                        or not isinstance(rid, str) or response.get("request_id") != rid
                        or directive.get("target") != "executor"
                        or directive.get("step_id") != prepared.step_id
                        or directive.get("capability") != "web.fill"
                        or active_task_scope(scope.session_id) is not scope
                        or scope.services.get(PREPARED_TEXT_FILL_SERVICE) is not prepared
                        or not _enabled(scope.session_id)):
                    return _result("REVIEW_COORDINATOR_NOT_APPROVED")
                proof = await get_reviewed_fill_readiness(rid, step_id=prepared.step_id)
                if proof is None or proof._prepared is not prepared:
                    return _result("REVIEW_COORDINATOR_STALE")
                # Dedicated Hand entry only. No generic executor, planner,
                # fallback adapter, or request-provided approval metadata.
                return await HandExecutor().execute_reviewed_fill(proof)
        except Exception:  # noqa: BLE001
            return _result("REVIEW_COORDINATOR_FAILED")
        finally:
            if prepared is not None:
                async def cleanup() -> None:
                    binding = prepared._challenge_binding
                    await prepared.close()
                    if binding is None or store is None:
                        return
                    # If cancelled mid-wait, resolve only our exact still-
                    # pending generation, never a new review or owner reply.
                    record = await store.get_session_state(f"hitl:{scope.session_id}") or {}
                    request = record.get("request") or {}
                    req_context = request.get("context") or {}
                    rid = request.get("request_id")
                    if (record.get("status") == "pending" and record.get("owner_id") == scope.user_id
                            and request.get("reason") == REVIEW_KIND and isinstance(rid, str)
                            and req_context.get("scoped_action_binding") == binding):
                        await store.hitl_respond_if_waiting(
                            session_id=scope.session_id, request_id=rid,
                            response={"request_id": rid, "action": "cancel", "reason": "Worker review closed"},
                            responded_at=datetime.now(UTC).isoformat(),
                            transition_id=f"review-worker-closed:{scope.session_id}:{rid}",
                        )
                cleanup_task = asyncio.create_task(cleanup())
                try:
                    await asyncio.shield(cleanup_task)
                except asyncio.CancelledError:
                    await asyncio.shield(cleanup_task)
                    raise
                except Exception:  # noqa: BLE001
                    # Revocation/close precedes audit cleanup. Never renew.
                    pass
