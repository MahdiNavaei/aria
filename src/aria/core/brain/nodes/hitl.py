"""Human-in-the-loop node for ARIA Brain."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from enum import Enum
from uuid import uuid4

from aria.adapters.redis import get_state_store
from aria.core.brain.state import AgentState, TaskStatus
from aria.core.hand.guards.scoped_action_approval import REVIEW_KIND, get_scoped_action_approvals
from aria.core.hand.guards.scoped_text_fill_preview import validate_text_fill_preview_token
from aria.core.policy_wall import rules
from aria.core.policy_wall.domain_override_store import get_policy_wall_domain_override_store
from aria.core.task_scope import active_task_scope, current_task_scope
from aria.models.events import EventType
from aria.utils.events import EventEmitter
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class HITLDecisionState(str, Enum):
    """Explicit HITL decision state machine."""

    WAITING = "waiting"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


def _decision_state_for_action(action: str) -> HITLDecisionState | None:
    normalized = str(action or "").strip().lower()
    if normalized in {"approve", "correct", "completed", "retry"}:
        return HITLDecisionState.APPROVED
    if normalized == "reject":
        return HITLDecisionState.REJECTED
    if normalized == "cancel":
        return HITLDecisionState.CANCELLED
    return None


class HITLNode:
    """Handle human-in-the-loop requests and responses."""

    def __init__(self, poll_interval: float = 1.0) -> None:
        """Initialize HITL node with polling interval."""
        self.poll_interval = poll_interval

    async def __call__(self, state: AgentState) -> dict:
        """Handle HITL request and wait for response."""
        hitl_request = state.get("hitl_request")
        if not hitl_request:
            return {}

        store = await get_state_store()
        session_id = str(state["session_id"])
        scope = current_task_scope()
        scoped_owner: str | None = None
        if scope is not None:
            task_state = await store.get_session_state(session_id) or {}
            owner = str(task_state.get("owner_id") or task_state.get("user_id") or "")
            if (active_task_scope(session_id) is not scope or scope.session_id != session_id
                    or owner != scope.user_id or str(state.get("user_id") or "") != scope.user_id):
                return {"hitl_request": None, "task_status": TaskStatus.FAILED, "error": "Invalid HITL task scope"}
            scoped_owner = scope.user_id
            # A request generation is a server-generated unique ID, not a
            # reusable deterministic step label. The store CAS verifies it.
            hitl_request = hitl_request.model_copy(update={"request_id": str(uuid4())})

        if hitl_request.reason == REVIEW_KIND:
            if scope is None or not get_scoped_action_approvals().owns_challenge(hitl_request.context):
                return {"hitl_request": None, "task_status": TaskStatus.FAILED, "error": "Unissued action approval challenge"}

        logger.info(
            "HITL request initiated",
            request_id=hitl_request.request_id,
            reason=hitl_request.reason,
        )

        payload = hitl_request.model_dump(mode="json")
        hitl_key = f"hitl:{state['session_id']}"
        created_at = datetime.now(UTC)
        timeout_seconds = hitl_request.timeout_seconds
        expires_at = created_at.timestamp() + timeout_seconds
        trace_id = str(state.get("trace_id") or "")
        step_id = ""
        call_id = ""
        plan = state.get("plan")
        if plan is not None and getattr(plan, "current_step", None) is not None:
            current_step = getattr(plan, "current_step", None)
            step_id = str(getattr(current_step, "step_id", "") or "")
        last_action = state.get("last_action")
        if isinstance(last_action, dict):
            call_id = str(last_action.get("call_id") or "")
        await store.set_session_state(
            hitl_key,
            {
                "request": hitl_request.model_dump(mode="json"),
                "status": "pending",
                "decision_state": HITLDecisionState.WAITING.value,
                "created_at": created_at.isoformat(),
                "expires_at": expires_at,
                "trace_id": trace_id,
                "step_id": step_id,
                "call_id": call_id,
                **({"owner_id": scoped_owner} if scoped_owner else {}),
            },
        )
        if hasattr(store, "hitl_pending_add"):
            try:
                await store.hitl_pending_add(state["session_id"], expires_at=expires_at)
            except TypeError:
                await store.hitl_pending_add(state["session_id"])

        # Do not publish a challenge before its authoritative record exists.
        await self._emit_event(EventType.HUMAN_ACTION_RECEIVED, payload)
        response = await self._wait_for_response(
            state["session_id"],
            hitl_request.request_id,
            hitl_request.timeout_seconds,
        )

        if response is None:
            logger.warning("HITL request timed out", request_id=hitl_request.request_id)
            expiration_outcome: dict | None = None
            if hasattr(store, "hitl_expire_if_pending"):
                try:
                    timeout_transition_id = (
                        f"hitl-timeout:{state.get('session_id')}:{hitl_request.request_id}"
                    )
                    expiration_outcome = await store.hitl_expire_if_pending(
                        state["session_id"],
                        datetime.now(UTC).timestamp(),
                        transition_id=timeout_transition_id,
                        **({"expected_request_id": hitl_request.request_id} if scoped_owner else {}),
                    )
                except Exception as exc:  # noqa: BLE001
                    logger.debug(
                        "Atomic HITL timeout persistence failed",
                        session_id=state.get("session_id"),
                        error=str(exc),
                    )
            if expiration_outcome is None and scoped_owner:
                # No non-atomic fallback for an authenticated request.
                return {"hitl_request": None, "task_status": TaskStatus.FAILED, "error": "HITL expiry unavailable"}
            if expiration_outcome is None:
                try:
                    current = await store.get_session_state(hitl_key) or {}
                    current["status"] = "expired"
                    current["decision_state"] = HITLDecisionState.EXPIRED.value
                    current["expired_at"] = datetime.now(UTC).timestamp()
                    current["response"] = {"status": "timeout"}
                    await store.set_session_state(hitl_key, current)
                    if hasattr(store, "hitl_pending_remove"):
                        await store.hitl_pending_remove(state["session_id"])
                    expiration_outcome = {"changed": True}
                except Exception as exc:  # noqa: BLE001
                    logger.debug(
                        "Failed to persist HITL timeout state",
                        session_id=state.get("session_id"),
                        error=str(exc),
                    )
                    expiration_outcome = {"changed": False, "reason": "persist_error"}

            changed = bool((expiration_outcome or {}).get("changed", False))
            if changed:
                await self._emit_event(
                    EventType.HITL_EXPIRED,
                    {
                        "session_id": state.get("session_id"),
                        "request_id": hitl_request.request_id,
                        "reason": "timeout",
                        "error": "Human response timeout",
                    },
                )
                return {
                    "hitl_request": None,
                    "hitl_response": {"status": "timeout"},
                    "task_status": TaskStatus.FAILED,
                    "error": "Human response timeout",
                }

            latest = await store.get_session_state(hitl_key) or {}
            latest_status = str(latest.get("status") or "").strip().lower()
            latest_request = latest.get("request") if isinstance(latest, dict) else None
            latest_matches = isinstance(latest_request, dict) and latest_request.get("request_id") == hitl_request.request_id
            if latest_status == "responded" and (not scoped_owner or (latest_matches and latest.get("owner_id") == scoped_owner)):
                latest_response = latest.get("response") if isinstance(latest.get("response"), dict) else None
                if latest_response and (not scoped_owner or latest_response.get("request_id") == hitl_request.request_id):
                    response = latest_response
            if response is None:
                return {
                    "hitl_request": None,
                    "hitl_response": {"status": "timeout"},
                    "task_status": TaskStatus.FAILED,
                    "error": "Human response timeout",
                }

        logger.info(
            "HITL response received",
            request_id=hitl_request.request_id,
            action=response.get("action"),
        )

        await self._emit_event(
            EventType.HUMAN_FEEDBACK_RECEIVED,
            {"request_id": hitl_request.request_id, "response": response},
        )

        action = response.get("action")
        enriched_response = dict(response)
        if scoped_owner:
            enriched_response = _owned_response(response, payload)
        else:
            enriched_response.setdefault("_hitl_reason", hitl_request.reason)
            if isinstance(hitl_request.context, dict):
                if "step_id" in hitl_request.context:
                    enriched_response.setdefault("_hitl_step_id", hitl_request.context.get("step_id"))
                if "capability" in hitl_request.context:
                    enriched_response.setdefault("_hitl_capability", hitl_request.context.get("capability"))
        step_id = str(
            enriched_response.get("_hitl_step_id")
            or enriched_response.get("step_id")
            or "",
        ).strip()
        capability = str(
            enriched_response.get("_hitl_capability")
            or enriched_response.get("capability")
            or "",
        ).strip()
        approval_nonce = str(
            enriched_response.get("request_id")
            or hitl_request.request_id
            or "",
        ).strip()
        resume_directive = {
            "target": "executor",
            "issued_at": datetime.now(UTC).isoformat(),
            "nonce": approval_nonce,
        }
        if step_id:
            resume_directive["step_id"] = step_id
        if capability:
            resume_directive["capability"] = capability

        base_update = {
            "hitl_request": None,
            "hitl_response": enriched_response,
            "resume_directive": None,
        }

        action_handlers = {
            "approve": TaskStatus.EXECUTING,
            "correct": TaskStatus.EXECUTING,
            "completed": TaskStatus.EXECUTING,
            "retry": TaskStatus.EXECUTING,
            "reject": TaskStatus.CANCELLED,
            "cancel": TaskStatus.CANCELLED,
        }

        if action in action_handlers:
            base_update["task_status"] = action_handlers[action]
            if action == "reject":
                base_update["error"] = response.get("reason", "User rejected")
            if action == "cancel":
                base_update["error"] = response.get("reason", "User cancelled")
            if action in {"approve", "correct", "completed", "retry"}:
                base_update["resume_directive"] = resume_directive
            return base_update

        return base_update

    async def _wait_for_response(
        self,
        session_id: str,
        request_id: str,
        timeout_seconds: int,
    ) -> dict | None:
        """Wait for human response with timeout using polling."""
        store = await get_state_store()
        key = f"hitl:{session_id}"

        elapsed = 0.0
        while elapsed < timeout_seconds:
            current = await store.get_session_state(key)
            decision_state = str((current or {}).get("decision_state") or "").strip().lower()
            if current and current.get("status") == "responded":
                stored_request = current.get("request")
                if isinstance(stored_request, dict) and str(stored_request.get("request_id") or "") != request_id:
                    return None
                scope = current_task_scope()
                if scope is not None and (
                    active_task_scope(session_id) is not scope or current.get("owner_id") != scope.user_id
                    or not isinstance(stored_request, dict) or stored_request.get("request_id") != request_id
                    or not isinstance(current.get("response"), dict) or current["response"].get("request_id") != request_id
                ):
                    return None
                if decision_state in {
                    HITLDecisionState.APPROVED.value,
                    HITLDecisionState.REJECTED.value,
                    HITLDecisionState.CANCELLED.value,
                }:
                    return current.get("response")

                # Backward compatibility for legacy records without explicit decision_state.
                response = current.get("response")
                if isinstance(response, dict):
                    inferred = _decision_state_for_action(str(response.get("action") or ""))
                    if inferred in {
                        HITLDecisionState.APPROVED,
                        HITLDecisionState.REJECTED,
                        HITLDecisionState.CANCELLED,
                    }:
                        return response

            await asyncio.sleep(self.poll_interval)
            elapsed += self.poll_interval

        return None

    async def _emit_event(self, event_type: EventType, payload: dict) -> None:
        """Emit event with error handling."""
        try:
            await EventEmitter.emit(event_type, payload)
        except Exception as exc:  # noqa: BLE001
            logger.debug("HITL event emission skipped", error=str(exc))


def _domain_review_decision(
    pending: dict | None, response: dict,
) -> tuple[str | None, str] | None:
    """Return the persisted exact host and valid action, never a caller-selected host.

    None means this is not a domain review. An empty action denotes an invalid
    domain review response, which must not transition the pending request.
    """
    record = pending if isinstance(pending, dict) else {}
    request = record.get("request") or {}
    context = (request.get("context") or {}) if isinstance(request, dict) else {}
    if not isinstance(context, dict) or context.get("policy_wall_decision_kind") != "domain_allowlist_review":
        return None
    action = str(response.get("action") or "").strip().lower()
    choice = str(response.get("policy_wall_domain_action") or "").strip().lower()
    if not choice:
        choice = {"approve": "add_to_allowlist", "reject": "block", "cancel": "cancel"}.get(action, "")
    if not request.get("request_id") or str(response.get("request_id") or "").strip() != str(request["request_id"]):
        return None, ""
    if choice == "cancel" and action in {"reject", "cancel"}:
        return None, choice
    if (action, choice) not in {("approve", "add_to_allowlist"), ("reject", "block")}:
        return None, ""
    host = rules.canonical_domain(context.get("domain") or context.get("runtime_url"))
    if not host:
        return None, ""
    if context.get("runtime_url") and rules.canonical_domain(context["runtime_url"]) != host:
        return None, ""
    if "domain" in response and rules.canonical_domain(response.get("domain")) != host:
        return None, ""
    return host, choice


_RESPONSE_BINDING_FIELDS = {
    "step_id", "capability", "hitl_reason", "reason_type", "owner_id", "user_id", "principal_id",
    "phase2_approved", "judge_approved", "approval_source", "approval_nonce", "recent_human_approval",
    "approved_step_id", "approved_capability", "transition_id", "fencing_token",
    "review_token", "scoped_preview_verified",
}


def _owned_response(response: dict, request: dict) -> dict:
    """Use only the persisted challenge for identity/step metadata, not client hints."""
    sanitized = {key: value for key, value in response.items()
                 if not str(key).startswith("_hitl_") and key not in _RESPONSE_BINDING_FIELDS}
    sanitized["request_id"] = request.get("request_id")
    sanitized["action"] = str(response.get("action") or "").strip().lower()
    sanitized["_hitl_reason"] = request.get("reason")
    context = request.get("context")
    if isinstance(context, dict):
        for field in ("step_id", "capability"):
            if isinstance(context.get(field), str) and context[field]:
                sanitized[f"_hitl_{field}"] = context[field]
    return sanitized


async def submit_hitl_response(session_id: str, response: dict, *, principal_id: str | None = None) -> bool:
    """Submit human response for a HITL request.

    Returns True when a pending decision was updated, otherwise False.
    """
    store = await get_state_store()
    hitl_key = f"hitl:{session_id}"
    pending_record: dict | None = None
    try:
        raw_pending = await store.get_session_state(hitl_key)
        pending_record = raw_pending if isinstance(raw_pending, dict) else None
    except Exception:  # noqa: BLE001
        return False
    if pending_record is None:
        return False
    scope = current_task_scope()
    if scope is not None:
        if scope.closed or active_task_scope(session_id) is not scope or scope.session_id != session_id:
            return False
        if principal_id is not None and principal_id != scope.user_id:
            return False
        principal_id = scope.user_id
    domain_review = _domain_review_decision(pending_record, response)
    if domain_review is not None and not domain_review[1]:
        return False
    try:
        task_state = await store.get_session_state(session_id) or {}
    except Exception:  # noqa: BLE001
        return False
    pending_owner = str(pending_record.get("owner_id") or "")
    owner = str(task_state.get("owner_id") or "")
    if not owner and (principal_id or pending_owner or domain_review is not None):
        owner = str(task_state.get("user_id") or "")
    owned = bool(owner or pending_owner or principal_id)
    if owned and (not principal_id or not owner or owner != principal_id or (pending_owner and pending_owner != principal_id)):
        return False
    incoming_request_id = str(response.get("request_id") or "").strip()
    pending_request = pending_record.get("request") if isinstance(pending_record, dict) else {}
    pending_context = pending_request.get("context") if isinstance(pending_request, dict) else {}
    if owned:
        if not isinstance(pending_request, dict) or not incoming_request_id or incoming_request_id != pending_request.get("request_id"):
            return False
        raw_review_token = response.get("review_token")
        if pending_request.get("reason") == REVIEW_KIND:
            # Exact action review accepts a choice, not arbitrary notes or
            # private field content that could leak into events or storage.
            response = {"action": response.get("action"), "request_id": incoming_request_id}
        response = _owned_response(response, pending_request)
        binding = pending_context.get("scoped_action_binding") if isinstance(pending_context, dict) else None
        preview_id = binding.get("review_preview_id") if isinstance(binding, dict) else None
        if pending_request.get("reason") == REVIEW_KIND and preview_id is not None and response.get("action") == "approve":
            if not isinstance(preview_id, str) or not principal_id or not await validate_text_fill_preview_token(
                store, session_id=session_id, request_id=incoming_request_id, principal_id=principal_id,
                token=raw_review_token, preview_id=preview_id,
            ):
                return False
            response["scoped_preview_verified"] = preview_id
        # Scoped requests issued by this worker must be atomically transitioned.
        if pending_owner and not hasattr(store, "hitl_respond_if_waiting"):
            return False
    application_draft = pending_context.get("application_draft") if isinstance(pending_context, dict) else {}
    if isinstance(application_draft, dict) and application_draft:
        expected_fingerprint = str(application_draft.get("fingerprint") or "")
        if not expected_fingerprint or str(response.get("draft_fingerprint") or "") != expected_fingerprint:
            logger.warning("Ignoring generic HITL response for owner-bound job draft", session_id=session_id)
            return False
    action = str(response.get("action") or "").strip().lower()
    if isinstance(pending_request, dict) and pending_request.get("reason") == REVIEW_KIND:
        if not pending_owner or not owned or action not in {"approve", "reject", "cancel"}:
            return False
    decision_state = _decision_state_for_action(action)
    if decision_state is None:
        logger.info(
            "Ignoring HITL response with unsupported action",
            session_id=session_id,
            action=action,
        )
        return False

    if hasattr(store, "hitl_respond_if_waiting"):
        transition_id = str(
            response.get("transition_id")
            or f"hitl-response:{session_id}:{incoming_request_id}:{action}"
        )
        raw_fencing = response.get("fencing_token")
        try:
            fencing_token = int(raw_fencing) if raw_fencing is not None else None
        except (TypeError, ValueError):
            fencing_token = None
        outcome = await store.hitl_respond_if_waiting(
            session_id=session_id,
            request_id=incoming_request_id,
            response=response,
            responded_at=datetime.now(UTC).isoformat(),
            transition_id=transition_id,
            fencing_token=fencing_token,
        )
        changed = bool((outcome or {}).get("changed", False))
        if not changed:
            logger.info(
                "Ignoring HITL response",
                session_id=session_id,
                reason=str((outcome or {}).get("reason") or "already_resolved"),
            )
        else:
            await _apply_policy_wall_domain_mutation(
                session_id=session_id,
                response=response,
                pending_record=pending_record,
                principal_id=principal_id,
            )
        return changed

    lock_name = f"hitl:response:{session_id}"
    lock_acquired = False
    if hasattr(store, "acquire_lock"):
        lock_acquired = await store.acquire_lock(lock_name, ttl=5)
        if not lock_acquired:
            logger.info("HITL response lock contention", session_id=session_id)
            return False
    try:
        key = hitl_key
        current = await store.get_session_state(key)
        if not current:
            logger.info("Ignoring HITL response without pending record", session_id=session_id)
            return False
        if current.get("status") != "pending":
            logger.info(
                "Ignoring non-pending HITL response",
                session_id=session_id,
                status=current.get("status"),
            )
            return False
        current_decision_state = str(current.get("decision_state") or HITLDecisionState.WAITING.value).strip().lower()
        if current_decision_state != HITLDecisionState.WAITING.value:
            logger.info(
                "Ignoring HITL response for non-waiting decision state",
                session_id=session_id,
                decision_state=current_decision_state,
            )
            return False
        expected_request_id = ""
        request_payload = current.get("request")
        if isinstance(request_payload, dict):
            expected_request_id = str(request_payload.get("request_id") or "").strip()
        if expected_request_id and incoming_request_id != expected_request_id:
            logger.info(
                "Ignoring HITL response with request_id mismatch",
                session_id=session_id,
                expected_request_id=expected_request_id,
                incoming_request_id=incoming_request_id,
            )
            return False
        if owned:
            if current.get("owner_id") != pending_record.get("owner_id") or current.get("request") != pending_request:
                return False
            expiry = current.get("expires_at")
            if expiry is not None:
                try:
                    if float(expiry) <= datetime.now(UTC).timestamp():
                        return False
                except (TypeError, ValueError):
                    return False
        locked_review = _domain_review_decision(current, response)
        if locked_review != domain_review or (locked_review is not None and not locked_review[1]):
            return False
        current["status"] = "responded"
        current["decision_state"] = decision_state.value
        current["response"] = response
        current["responded_at"] = datetime.now(UTC).isoformat()
        await store.set_session_state(key, current)
        if hasattr(store, "hitl_pending_remove"):
            await store.hitl_pending_remove(session_id)
        await _apply_policy_wall_domain_mutation(
            session_id=session_id,
            response=response,
            pending_record=current,
            principal_id=principal_id,
        )
        return True
    finally:
        if lock_acquired and hasattr(store, "release_lock"):
            try:
                await store.release_lock(lock_name)
            except Exception as exc:  # noqa: BLE001
                logger.debug("Failed to release HITL response lock", session_id=session_id, error=str(exc))


async def _apply_policy_wall_domain_mutation(
    *,
    session_id: str,
    response: dict,
    pending_record: dict | None,
    principal_id: str | None = None,
) -> None:
    """Apply policy-wall domain allow/block decision derived from a HITL response.

    This is intentionally best-effort and idempotent. It runs only after the HITL response
    was atomically accepted by the state store.
    """

    decision = _domain_review_decision(pending_record, response)
    if decision is None or not decision[1] or decision[1] == "cancel":
        return
    domain, domain_action = decision
    if not domain:
        return
    action = str(response.get("action") or "").strip().lower()
    request_payload = (pending_record or {}).get("request") or {}
    request_id = str(request_payload.get("request_id") or "")
    store = (get_policy_wall_domain_override_store(principal_id=principal_id)
             if principal_id is not None else get_policy_wall_domain_override_store())

    if action == "approve" and domain_action == "add_to_allowlist":
        changed = store.add_domain_to_allowlist(
            domain,
            source="hitl_domain_review",
            session_id=session_id,
            request_id=request_id,
        )
        logger.info(
            "Policy wall domain added to runtime allowlist via HITL",
            session_id=session_id,
            domain=domain,
            changed=changed,
        )
        return

    if action == "reject" and domain_action == "block":
        changed = store.add_domain_to_blocklist(
            domain,
            source="hitl_domain_review",
            session_id=session_id,
            request_id=request_id,
        )
        logger.info(
            "Policy wall domain added to runtime blocklist via HITL",
            session_id=session_id,
            domain=domain,
            changed=changed,
        )
        return

    if action in {"reject", "cancel"} and domain_action == "cancel":
        logger.info(
            "Policy wall domain review cancelled by user",
            session_id=session_id,
            domain=domain,
        )
