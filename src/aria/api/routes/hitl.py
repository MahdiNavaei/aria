"""Principal-scoped HITL status API routes."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from aria.adapters.redis import get_state_store
from aria.core.hand.guards.scoped_text_fill_preview import get_pending_text_fill_preview

router = APIRouter()


async def _pending_sessions_for_owner(store: Any, owner_id: str) -> list[str]:  # noqa: ANN401
    """Return only pending session IDs whose persisted task owner matches."""
    if hasattr(store, "hitl_pending_smembers"):
        members = await store.hitl_pending_smembers()
    elif hasattr(store, "hitl_pending_latest"):
        members = await store.hitl_pending_latest(limit=1000)
    else:
        return []

    owned: list[str] = []
    for raw_session_id in members:
        session_id = str(raw_session_id)
        task_state = await store.get_session_state(session_id)
        actual_owner = str(
            (task_state or {}).get("owner_id") or (task_state or {}).get("user_id") or "",
        ).strip()
        if actual_owner == owner_id:
            owned.append(session_id)
    return owned


async def _pending_requests_for_owner(store: Any, owner_id: str) -> list[tuple[str, dict[str, Any]]]:
    """Filter the indexed requests by ownership, live status and persisted expiry."""
    rows: list[tuple[str, dict[str, Any]]] = []
    now_ts = datetime.now(UTC).timestamp()
    for session_id in await _pending_sessions_for_owner(store, owner_id):
        state = await store.get_session_state(f"hitl:{session_id}")
        if not isinstance(state, dict) or state.get("status") != "pending":
            continue
        if state.get("expires_at") is not None:
            try:
                if float(state["expires_at"]) <= now_ts:
                    continue
            except (TypeError, ValueError):
                continue
        rows.append((session_id, state))
    return rows


def _pending_order(row: tuple[str, dict[str, Any]]) -> tuple[float, str]:
    session_id, state = row
    try:
        created = datetime.fromisoformat(str(state.get("created_at") or "").replace("Z", "+00:00"))
        if created.tzinfo is None:
            created = created.replace(tzinfo=UTC)
        timestamp = created.timestamp()
    except (TypeError, ValueError, OverflowError):
        timestamp = 0.0
    return timestamp, session_id


@router.get("/pending_count")
async def hitl_pending_count(request: Request) -> dict[str, int]:
    """Return only this principal's live pending HITL count."""
    store = await get_state_store()
    rows = await _pending_requests_for_owner(store, request.state.principal.user_id)
    return {"count": len(rows)}


@router.get("/latest_pending")
async def hitl_latest_pending(request: Request) -> dict[str, Any]:
    """Return the newest live pending request owned by the authenticated principal."""
    store = await get_state_store()
    rows = await _pending_requests_for_owner(store, request.state.principal.user_id)
    for session_id, hitl_state in sorted(rows, key=_pending_order, reverse=True):
        request_payload = hitl_state.get("request") or {}
        timeout_seconds = int(request_payload.get("timeout_seconds") or 60)
        risk_level = str(request_payload.get("risk_level") or "medium")
        context = request_payload.get("context") if isinstance(request_payload.get("context"), dict) else {}
        valid_actions = request_payload.get("valid_actions") if isinstance(request_payload.get("valid_actions"), list) else None
        return {
            "pending": {
                "request_id": request_payload.get("request_id"),
                "reason": request_payload.get("reason", "unknown"),
                "severity": risk_level,
                "risk_level": risk_level,
                "task_id": session_id,
                "context": context,
                "options": request_payload.get("options"),
                "timeout": timeout_seconds,
                "valid_actions": valid_actions or ["approve", "reject", "retry"],
                "user_explanation": request_payload.get("user_explanation"),
                "action_summary": request_payload.get("action_summary"),
                "risk_description": request_payload.get("risk_description"),
                "if_approved": request_payload.get("if_approved"),
                "if_rejected": request_payload.get("if_rejected"),
                "created_at": hitl_state.get("created_at"),
                "expires_at": hitl_state.get("expires_at"),
            },
        }
    return {"pending": None}


@router.get("/preview/{session_id}/{request_id}")
async def hitl_private_preview(session_id: str, request_id: str, request: Request) -> JSONResponse:
    """Return exact pending text-fill preview only to its authenticated owner."""
    headers = {"Cache-Control": "no-store, private", "Pragma": "no-cache"}
    store = await get_state_store()
    result = await get_pending_text_fill_preview(
        store, session_id=session_id, request_id=request_id, principal_id=request.state.principal.user_id,
    )
    if result is None:
        raise HTTPException(status_code=404, detail="review_preview_unavailable", headers=headers)
    return JSONResponse(result, headers=headers)
