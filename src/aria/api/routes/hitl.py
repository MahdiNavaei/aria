"""Principal-scoped HITL status API routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request

from aria.adapters.redis import get_state_store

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


@router.get("/pending_count")
async def hitl_pending_count(request: Request) -> dict[str, int]:
    """Return only this principal's pending HITL count."""
    store = await get_state_store()
    session_ids = await _pending_sessions_for_owner(store, request.state.principal.user_id)
    return {"count": len(session_ids)}


@router.get("/latest_pending")
async def hitl_latest_pending(request: Request) -> dict[str, Any]:
    """Return the latest pending HITL request owned by the authenticated principal."""
    store = await get_state_store()
    members = await _pending_sessions_for_owner(store, request.state.principal.user_id)
    for session_id in reversed(members):
        hitl_state = await store.get_session_state(f"hitl:{session_id}")
        if not hitl_state or hitl_state.get("status") != "pending":
            continue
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
