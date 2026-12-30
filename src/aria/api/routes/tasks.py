"""Task management endpoints."""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict

from aria.adapters.redis import get_state_store
from aria.api.auth import hitl_approval_binding_valid
from aria.api.task_history import read_task_history_state, record_task_history_state
from aria.api.task_runtime import (
    finalize_brain_run_outcome,
    map_status_for_task_store,
    normalize_runtime_task_status,
    resolve_task_domain,
    run_task_execution,
    task_result_state_fields,
)
from aria.core.brain import get_brain
from aria.core.brain.nodes.hitl import submit_hitl_response
from aria.core.config import is_feature_enabled
from aria.core.learning.action_outcome_ledger import (
    emit_hitl_response_shadow,
    emit_resume_api_call_shadow,
    emit_task_submission_shadow,
    emit_task_terminal_verification_shadow,
)
from aria.core.mcp.task_bootstrap import ensure_mcp_ready_for_task
from aria.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter()
_TASK_STATE_FALLBACK: dict[str, dict[str, Any]] = {}
_PHASE9_FLAG_SET_VERSION = "phase9-v1.0.0"


def _spawn_background_task(coro: Any, *, name: str) -> asyncio.Task[None]:  # noqa: ANN401
    """Create background task and report uncaught exceptions."""
    task: asyncio.Task[None] = asyncio.create_task(coro)

    def _on_done(done_task: asyncio.Task[None]) -> None:
        with contextlib.suppress(asyncio.CancelledError):
            exc = done_task.exception()
            if exc is not None:
                logger.exception("Background task failed", task_name=name, error=str(exc))

    task.add_done_callback(_on_done)
    return task


class TaskCreate(BaseModel):
    """Task creation payload; identity comes from the authenticated API key."""

    model_config = ConfigDict(extra="forbid")

    goal: str
    domain: str = "auto"
    auto_execute: bool = False
    user_preferences: dict[str, Any] | None = None
    golden_path_journey_id: str | None = None


class TaskResponse(BaseModel):
    """Task response payload."""

    task_id: str
    session_id: str
    goal: str
    domain: str
    status: str
    golden_path_journey_id: str
    rollout_cohort: str = "phase9-control"
    flag_set_version: str = _PHASE9_FLAG_SET_VERSION


class HITLResponse(BaseModel):
    """HITL response payload."""

    action: str  # approve, reject, cancel, completed, retry
    request_id: str | None = None
    reason: str | None = None
    data: dict[str, Any] | None = None


@router.post("/", response_model=TaskResponse)
async def create_task(task: TaskCreate, request: Request) -> TaskResponse:
    """Create and optionally start a task owned by the authenticated principal."""
    user_id = request.state.principal.user_id
    session_id = str(uuid4())
    domain = await _resolve_domain(task.goal, task.domain)
    journey_id = _normalize_journey_id(task.golden_path_journey_id, session_id=session_id)
    phase9_enabled = is_feature_enabled("PHASE9_GOLDEN_PATH_ENABLED", subject_id=user_id)
    rollout_cohort = "phase9-enabled" if phase9_enabled else "phase9-control"
    quarantine_new_runs = is_feature_enabled("PHASE9_KILL_SWITCH_QUARANTINE_NEW_RUNS", subject_id=user_id)
    status = (
        "quarantined"
        if quarantine_new_runs
        else "running"
        if task.auto_execute
        else "created"
    )
    if task.auto_execute and quarantine_new_runs:
        logger.warning(
            "New run quarantined by kill-switch",
            session_id=session_id,
            user_id=user_id,
        )

    payload = {
        "status": status,
        "goal": task.goal,
        "domain": domain,
        "user_id": user_id,
        "owner_id": user_id,
        "golden_path_journey_id": journey_id,
        "rollout_cohort": rollout_cohort,
        "flag_set_version": _PHASE9_FLAG_SET_VERSION,
    }
    if quarantine_new_runs:
        payload["quarantine_reason"] = "phase9_kill_switch_new_runs"
    await _persist_new_owned_task(session_id, payload)
    emit_task_submission_shadow(
        task_id=session_id,
        goal=task.goal,
        domain=domain,
        status=status,
    )

    # Persist owner identity before the background task can emit events.
    if task.auto_execute and not quarantine_new_runs:
        _spawn_background_task(
            _run_brain_task(
                goal=task.goal,
                domain=domain,
                session_id=session_id,
                user_id=user_id,
                user_preferences=task.user_preferences,
                golden_path_journey_id=journey_id,
                rollout_cohort=rollout_cohort,
                flag_set_version=_PHASE9_FLAG_SET_VERSION,
            ),
            name=f"brain_run:{session_id}",
        )

    return TaskResponse(
        task_id=session_id,
        session_id=session_id,
        goal=task.goal,
        domain=domain,
        status=status,
        golden_path_journey_id=journey_id,
        rollout_cohort=rollout_cohort,
        flag_set_version=_PHASE9_FLAG_SET_VERSION,
    )


@router.get("/")
async def list_tasks(request: Request) -> dict[str, Any]:
    """List only the authenticated principal's persisted task history."""
    owner_id = request.state.principal.user_id
    store = await _safe_state_store()
    try:
        tasks = await read_task_history_state(store, owner_id=owner_id)
    except Exception as exc:  # noqa: BLE001
        logger.debug("Failed to read task history", error=str(exc))
        if store is not None:
            tasks = await read_task_history_state(None, owner_id=owner_id)
        else:
            raise HTTPException(status_code=503, detail="Task history unavailable") from exc
    return {"tasks": tasks}


@router.get("/{task_id}")
async def get_task(task_id: str) -> dict:
    """Get task status."""
    return await _read_task_state(task_id)


@router.get("/{task_id}/share")
async def get_task_share(task_id: str) -> dict[str, Any]:
    """Return deterministic share-link metadata for one task."""
    state = await _read_task_state(task_id)
    journey_id = str(state.get("golden_path_journey_id") or _normalize_journey_id(None, session_id=task_id))
    token = _build_share_token(task_id=task_id, journey_id=journey_id)
    share_url = f"/share/{task_id}?token={token}"
    return {
        "task_id": task_id,
        "share_url": share_url,
        "share_token": token,
        "golden_path_journey_id": journey_id,
        "rollout_cohort": str(state.get("rollout_cohort") or "phase9-unknown"),
        "flag_set_version": str(state.get("flag_set_version") or _PHASE9_FLAG_SET_VERSION),
    }


@router.post("/{task_id}/pause")
async def pause_task(task_id: str) -> dict[str, str]:
    """Pause a running task."""
    await _set_flag(task_id, "pause", value=True)
    return {"status": "paused"}


@router.post("/{task_id}/resume")
async def resume_task(task_id: str) -> dict[str, str]:
    """Resume a paused task, including explicit backend-restart recovery."""
    await _set_flag(task_id, "pause", value=False)
    state = await _read_task_state(task_id)
    status = _normalize_status_for_task_state(state.get("status"))
    if status not in {"running", "blocked", "paused"}:
        emit_resume_api_call_shadow(
            task_id=task_id,
            response_status="not_resumable",
            previous_status=status,
        )
        return {"status": "not_resumable"}

    if bool(state.get("restart_resume_in_progress")):
        emit_resume_api_call_shadow(
            task_id=task_id,
            response_status="resume_already_in_progress",
            previous_status=status,
        )
        return {"status": "resume_already_in_progress"}

    update = {
        "restart_resume_in_progress": True,
        "restart_resume_requested_at": datetime.now(UTC).isoformat(),
    }
    await _store_task_state(task_id, update)
    _spawn_background_task(
        _resume_brain_task(session_id=task_id, existing_state={**state, **update}),
        name=f"brain_resume:{task_id}",
    )
    emit_resume_api_call_shadow(
        task_id=task_id,
        response_status="resume_started",
        previous_status=status,
    )
    return {"status": "resume_started"}


@router.post("/{task_id}/stop")
async def stop_task(task_id: str) -> dict[str, str]:
    """Stop a task."""
    await _set_flag(task_id, "stop", value=True)
    return {"status": "stopped"}


@router.post("/{task_id}/hitl")
async def submit_hitl(task_id: str, response: HITLResponse, request: Request) -> dict[str, Any]:
    """Submit HITL (Human-in-the-Loop) response for a task.

    Args:
        task_id: The task/session ID
        response: HITL response with action and optional data

    Returns:
        Acknowledgment with status

    """
    try:
        # Build response payload for HITL system
        hitl_payload = dict(response.data or {})
        # Top-level validated fields take precedence over arbitrary supplemental data.
        hitl_payload["action"] = response.action
        if response.request_id:
            hitl_payload["request_id"] = response.request_id
        else:
            hitl_payload.pop("request_id", None)
        if response.reason:
            hitl_payload["reason"] = response.reason

        # Bind decisions to the exact pending request and enforce its persisted expiry.
        store = await _safe_state_store()
        hitl_state = await store.get_session_state(f"hitl:{task_id}") if store else {}
        request_payload = hitl_state.get("request") if isinstance(hitl_state, dict) else {}
        pending_request_id = str((request_payload or {}).get("request_id") or "").strip()
        pending_status = str((hitl_state or {}).get("status") or "").strip().lower()
        if str((request_payload or {}).get("reason") or "") == "job_application_draft_review":
            raise HTTPException(status_code=409, detail="job_draft_use_review_endpoint")
        raw_expiry = (hitl_state or {}).get("expires_at")
        if pending_status == "pending" and raw_expiry is not None:
            try:
                expired = float(raw_expiry) <= datetime.now(UTC).timestamp()
            except (TypeError, ValueError):
                expired = True
            if expired:
                if store and hasattr(store, "hitl_expire_if_pending"):
                    await store.hitl_expire_if_pending(
                        task_id,
                        datetime.now(UTC).timestamp(),
                        transition_id=f"api-hitl-expire:{task_id}:{pending_request_id}",
                        expected_request_id=pending_request_id,
                    )
                raise HTTPException(status_code=409, detail="hitl_response_expired")
        if response.action.strip().lower() == "approve" and not hitl_approval_binding_valid(
            response.action,
            response.request_id,
            pending_request_id,
            pending_status,
        ):
            raise HTTPException(status_code=409, detail="approval_request_binding_required")

        # Submit to HITL handler only after principal and request binding checks pass.
        applied = await submit_hitl_response(task_id, hitl_payload, principal_id=request.state.principal.user_id)
        ignored_reason: str | None = None
        expected_request_id: str | None = pending_request_id or None

        # Update task state
        if store and applied:
            current = await store.get_session_state(task_id) or {}
            current["hitl_pending"] = False
            current["hitl_response"] = response.action
            await store.set_session_state(task_id, current)
            await record_task_history_state(store, task_id, current)
        elif store and not applied:
            hitl_state = await store.get_session_state(f"hitl:{task_id}") or {}
            if isinstance(hitl_state, dict):
                pending_status = str(hitl_state.get("status") or "").strip().lower()
                request_payload = hitl_state.get("request") if isinstance(hitl_state.get("request"), dict) else {}
                expected_candidate = str((request_payload or {}).get("request_id") or "").strip()
                expected_request_id = expected_candidate or None
                incoming_request_id = str(response.request_id or "").strip()
                if pending_status == "expired":
                    raise HTTPException(status_code=409, detail="hitl_response_expired")
                if expected_candidate and incoming_request_id and expected_candidate != incoming_request_id:
                    ignored_reason = "request_id_mismatch"
                elif pending_status and pending_status != "pending":
                    ignored_reason = "already_resolved"
                else:
                    ignored_reason = "not_pending_or_unknown"
        elif applied:
            current = dict(_TASK_STATE_FALLBACK.get(task_id) or {})
            current["hitl_pending"] = False
            current["hitl_response"] = response.action
            _TASK_STATE_FALLBACK[task_id] = current
            await record_task_history_state(None, task_id, current)

        logger.info(
            "HITL response submitted",
            task_id=task_id,
            action=response.action,
        )
        emit_hitl_response_shadow(
            task_id=task_id,
            action=response.action,
            request_id=response.request_id,
            applied=applied,
            expected_request_id=expected_request_id,
            ignored_reason=ignored_reason,
        )

        return {
            "status": ("accepted" if applied else "ignored"),
            "action": response.action,
            "task_id": task_id,
            "reason": ignored_reason,
            "expected_request_id": expected_request_id,
        }

    except HTTPException:
        raise
    except Exception:
        logger.exception("Failed to submit HITL response", task_id=task_id)
        raise HTTPException(
            status_code=500,
            detail="hitl_response_failed",
        ) from None


async def _safe_state_store() -> Any | None:  # noqa: ANN401
    try:
        return await asyncio.wait_for(get_state_store(), timeout=0.5)
    except Exception as exc:  # noqa: BLE001
        logger.debug("State store unavailable", error=str(exc))
        return None


def _normalize_status_for_task_state(status: Any) -> str:  # noqa: ANN401
    """Normalize brain/native statuses to REST task-state contract values."""
    return map_status_for_task_store(normalize_runtime_task_status(status))


async def _run_brain_task(
    *,
    goal: str,
    domain: str,
    session_id: str,
    user_id: str,
    user_preferences: dict[str, Any] | None = None,
    golden_path_journey_id: str | None = None,
    rollout_cohort: str | None = None,
    flag_set_version: str = _PHASE9_FLAG_SET_VERSION,
) -> None:
    """Run brain in background and persist terminal task state safely."""
    phase9_state = _phase9_state_fields(
        session_id=session_id,
        golden_path_journey_id=golden_path_journey_id,
        rollout_cohort=rollout_cohort,
        flag_set_version=flag_set_version,
    )
    running_state = {
        "status": "running",
        "goal": goal,
        "domain": domain,
        "user_id": user_id,
        **phase9_state,
    }
    await _store_task_state(session_id, running_state)

    outcome = await run_task_execution(
        goal=goal,
        domain=domain,
        session_id=session_id,
        user_id=user_id,
        user_preferences=user_preferences,
        ensure_mcp_ready_for_task_fn=ensure_mcp_ready_for_task,
        get_brain_fn=get_brain,
        get_brain_timeout_seconds=15,
    )
    update: dict[str, Any] = {
        "status": map_status_for_task_store(outcome.status),
        "goal": goal,
        "domain": domain,
        "user_id": user_id,
        **phase9_state,
    }
    if outcome.error:
        update["error"] = outcome.error
    if outcome.error_code:
        update["error_code"] = outcome.error_code
    update.update(_task_result_state_fields_with_evidence_payload(outcome.final_state))
    await _store_task_state(session_id, update)
    emit_task_terminal_verification_shadow(task_id=session_id, state=update)


async def _resume_brain_task(
    *,
    session_id: str,
    existing_state: dict[str, Any],
) -> None:
    """Resume a checkpointed Brain graph after backend process restart."""
    goal = str(existing_state.get("goal") or "")
    domain = str(existing_state.get("domain") or "generic")
    user_id = str(existing_state.get("user_id") or "default")
    phase9_state = _phase9_state_fields(
        session_id=session_id,
        golden_path_journey_id=str(existing_state.get("golden_path_journey_id") or ""),
        rollout_cohort=str(existing_state.get("rollout_cohort") or "phase9-control"),
        flag_set_version=str(existing_state.get("flag_set_version") or _PHASE9_FLAG_SET_VERSION),
    )

    try:
        brain = await asyncio.wait_for(get_brain(), timeout=15)
        final_state = await brain.resume(session_id)
        outcome = finalize_brain_run_outcome(final_state if isinstance(final_state, dict) else {})
    except asyncio.TimeoutError:
        outcome = finalize_brain_run_outcome(
            {
                "task_status": "failed",
                "error": "Worker did not accept resume in time.",
                "error_code": "executor_resume_timeout",
            },
        )
    except Exception as exc:  # noqa: BLE001
        outcome = finalize_brain_run_outcome(
            {
                "task_status": "failed",
                "error": str(exc),
                "error_code": "brain_resume_failed",
            },
        )

    update: dict[str, Any] = {
        "status": map_status_for_task_store(outcome.status),
        "goal": goal,
        "domain": domain,
        "user_id": user_id,
        "restart_resume_in_progress": False,
        "restart_resumed_at": datetime.now(UTC).isoformat(),
        **phase9_state,
    }
    if outcome.error:
        update["error"] = outcome.error
    if outcome.error_code:
        update["error_code"] = outcome.error_code
    update.update(_task_result_state_fields_with_evidence_payload(outcome.final_state))
    await _store_task_state(session_id, update)
    emit_task_terminal_verification_shadow(task_id=session_id, state=update)


def _task_result_state_fields_with_evidence_payload(final_state: dict[str, Any] | None) -> dict[str, Any]:
    fields = task_result_state_fields(final_state)
    if "result" in fields:
        return fields

    state = dict(final_state or {})
    last_result = state.get("last_result")
    evidence_ref = last_result.get("evidence_bundle_ref") if isinstance(last_result, dict) else None
    payload = _load_result_payload_compact(evidence_ref if isinstance(evidence_ref, dict) else None)
    if payload is None:
        return fields

    fields["result"] = _structured_result_from_evidence_payload(payload, evidence_ref)
    if "last_response" not in fields:
        fields["last_response"] = _format_structured_result_response(fields["result"])
    return fields


def _load_result_payload_compact(evidence_ref: dict[str, Any] | None) -> dict[str, Any] | None:
    if not evidence_ref:
        return None
    artifact_paths = evidence_ref.get("artifact_paths")
    if not isinstance(artifact_paths, list) or "result_payload_compact.json" not in artifact_paths:
        return None

    created_at = str(evidence_ref.get("created_at") or "").strip()
    try:
        evidence_date = datetime.fromisoformat(created_at.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        return None

    payload_path = (
        Path("data")
        / "artifacts"
        / "evidence"
        / evidence_date
        / str(evidence_ref.get("run_id") or "")
        / str(evidence_ref.get("step_id") or "")
        / str(evidence_ref.get("evidence_bundle_id") or "")
        / "result_payload_compact.json"
    )
    try:
        payload = json.loads(payload_path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        logger.debug("Failed to load compact evidence payload", path=str(payload_path), error=str(exc))
        return None
    return payload if isinstance(payload, dict) else None


def _structured_result_from_evidence_payload(
    payload: dict[str, Any],
    evidence_ref: dict[str, Any] | None,
) -> dict[str, Any]:
    result = dict(payload)
    if "url" not in result and "current_url" in result:
        result["url"] = result.get("current_url")
    if evidence_ref:
        result["evidence"] = (
            Path("data")
            / "artifacts"
            / "evidence"
            / datetime.fromisoformat(str(evidence_ref["created_at"]).replace("Z", "+00:00")).date().isoformat()
            / str(evidence_ref.get("run_id") or "")
            / str(evidence_ref.get("step_id") or "")
            / str(evidence_ref.get("evidence_bundle_id") or "")
            / "manifest.json"
        ).as_posix()
    if result.get("status") == "ok":
        result["status"] = "completed"
    return result


def _format_structured_result_response(result: dict[str, Any]) -> str:
    ordered_keys = [
        "page_title",
        "url",
        "page_header",
        "release_date",
        "standalone_installer_text",
        "alternate_os_links_text",
        "testing_release_links_text",
        "release_notes_label",
        "release_or_version_text",
        "primary_download_text",
        "status",
        "evidence",
    ]
    lines = []
    labels = {
        "page_title": "Page title",
        "url": "URL",
        "page_header": "Page header",
        "release_date": "Release date",
        "standalone_installer_text": "Standalone installer",
        "alternate_os_links_text": "Alternate OS links",
        "testing_release_links_text": "Testing release links",
        "release_notes_label": "Release notes label",
        "release_or_version_text": "Release/version",
        "primary_download_text": "Primary download",
        "status": "Status",
        "evidence": "Evidence",
    }
    for key in ordered_keys:
        value = result.get(key)
        if value is not None:
            lines.append(f"{labels[key]}: {value}")
    return "\n".join(lines)


async def _persist_new_owned_task(session_id: str, state: dict[str, Any]) -> None:
    """Persist ownership in the same backend used by authentication before scheduling.

    Redis startup/fallback can take longer than the ordinary status-read budget.
    Never acknowledge or start a new task using only the route-local cache.
    """
    try:
        # The singleton may deliberately choose its in-memory backend on a local
        # Redis outage. That is still the authoritative store for this process.
        store = await asyncio.wait_for(get_state_store(), timeout=12.0)
        await asyncio.wait_for(store.set_session_state(session_id, state), timeout=5.0)
        persisted = await asyncio.wait_for(store.get_session_state(session_id), timeout=5.0)
        if not persisted or persisted.get("owner_id") != state.get("owner_id"):
            raise RuntimeError("initial_owner_state_unverified")
    except Exception as exc:
        logger.warning("Initial owned task state unavailable", session_id=session_id)
        raise HTTPException(status_code=503, detail="task_ownership_store_unavailable") from exc

    _TASK_STATE_FALLBACK[session_id] = dict(persisted)
    try:
        await record_task_history_state(store, session_id, persisted)
    except Exception:
        logger.warning("Initial task history index unavailable", session_id=session_id)
        await record_task_history_state(None, session_id, persisted)


async def _store_task_state(session_id: str, state: dict[str, Any]) -> None:
    store = await _safe_state_store()
    if store is None:
        current = dict(_TASK_STATE_FALLBACK.get(session_id) or {})
        current.update(state)
        _TASK_STATE_FALLBACK[session_id] = current
        await record_task_history_state(None, session_id, current)
        return
    try:
        current = await store.get_session_state(session_id) or {}
        current.update(state)
        await store.set_session_state(session_id, current)
        _TASK_STATE_FALLBACK[session_id] = dict(current)
        await record_task_history_state(store, session_id, current)
    except Exception as exc:  # noqa: BLE001
        logger.debug("Failed to persist task state", session_id=session_id, error=str(exc))
        current = dict(_TASK_STATE_FALLBACK.get(session_id) or {})
        current.update(state)
        _TASK_STATE_FALLBACK[session_id] = current
        await record_task_history_state(None, session_id, current)


async def _set_flag(session_id: str, flag: str, *, value: bool) -> None:
    store = await _safe_state_store()
    if store is None:
        current = dict(_TASK_STATE_FALLBACK.get(session_id) or {})
        current[f"{flag}_requested"] = value
        _TASK_STATE_FALLBACK[session_id] = current
        return
    try:
        await store.set_flag(f"{flag}:{session_id}", value=value)
    except Exception as exc:  # noqa: BLE001
        logger.debug("Failed to set task flag", session_id=session_id, flag=flag, error=str(exc))
        current = dict(_TASK_STATE_FALLBACK.get(session_id) or {})
        current[f"{flag}_requested"] = value
        _TASK_STATE_FALLBACK[session_id] = current


def _normalize_journey_id(raw: str | None, *, session_id: str) -> str:
    candidate = str(raw or "").strip()
    if candidate:
        return candidate
    digest = hashlib.sha256(f"phase9:{session_id}".encode("utf-8")).hexdigest()[:16]
    return f"journey-{digest}"


def _build_share_token(*, task_id: str, journey_id: str) -> str:
    payload = f"phase9-share:{task_id}:{journey_id}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24]


def _phase9_state_fields(
    *,
    session_id: str,
    golden_path_journey_id: str | None,
    rollout_cohort: str | None,
    flag_set_version: str,
) -> dict[str, str]:
    return {
        "golden_path_journey_id": _normalize_journey_id(golden_path_journey_id, session_id=session_id),
        "rollout_cohort": str(rollout_cohort or "phase9-control"),
        "flag_set_version": str(flag_set_version or _PHASE9_FLAG_SET_VERSION),
    }


async def _read_task_state(task_id: str) -> dict[str, Any]:
    store = await _safe_state_store()
    fallback_state = _TASK_STATE_FALLBACK.get(task_id)
    if store is None:
        if fallback_state:
            return dict(fallback_state)
        raise HTTPException(status_code=503, detail="State store unavailable")

    try:
        state = await store.get_session_state(task_id)
    except Exception as exc:  # noqa: BLE001
        logger.debug("Failed to read task state", task_id=task_id, error=str(exc))
        if fallback_state:
            return dict(fallback_state)
        raise HTTPException(status_code=503, detail="Task state unavailable") from exc
    if not state and fallback_state:
        return dict(fallback_state)
    if not state:
        raise HTTPException(status_code=404, detail="Task not found")
    return state


async def _resolve_domain(goal: str, requested_domain: str | None) -> str:
    """Resolve task domain, allowing auto-detection from natural-language goal."""
    return await resolve_task_domain(goal, requested_domain)
