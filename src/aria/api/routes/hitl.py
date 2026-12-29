"""HITL (Human-in-the-Loop) API routes."""

from __future__ import annotations

from fastapi import APIRouter

from aria.adapters.redis import get_state_store

router = APIRouter()


@router.get("/pending_count")
async def hitl_pending_count() -> dict:
    """Return count of pending HITL requests."""
    store = await get_state_store()
    if hasattr(store, "hitl_pending_count"):
        return {"count": int(await store.hitl_pending_count())}
    if not hasattr(store, "hitl_pending_smembers"):
        return {"count": 0}
    members = await store.hitl_pending_smembers()
    return {"count": len(members)}


@router.get("/latest_pending")
async def hitl_latest_pending() -> dict:
    """Return the most recent pending HITL request, if any."""
    store = await get_state_store()
    members: list[str] = []
    if hasattr(store, "hitl_pending_latest"):
        members = [str(item) for item in await store.hitl_pending_latest(limit=1)]
    elif hasattr(store, "hitl_pending_smembers"):
        members = sorted([str(item) for item in await store.hitl_pending_smembers()], reverse=True)[:1]
    if not members:
        return {"pending": None}
    session_id = members[0]
    hitl_state = await store.get_session_state(f"hitl:{session_id}")
    if not hitl_state or hitl_state.get("status") != "pending":
        return {"pending": None}
    request = hitl_state.get("request") or {}
    timeout_seconds = int(request.get("timeout_seconds") or 60)
    risk_level = str(request.get("risk_level") or "medium")
    context = request.get("context") if isinstance(request.get("context"), dict) else {}
    valid_actions = request.get("valid_actions") if isinstance(request.get("valid_actions"), list) else None
    return {
        "pending": {
            "request_id": request.get("request_id"),
            "reason": request.get("reason", "unknown"),
            "severity": risk_level,
            "risk_level": risk_level,
            "task_id": session_id,
            "context": context,
            "options": request.get("options"),
            "timeout": timeout_seconds,
            "valid_actions": valid_actions or ["approve", "reject", "retry"],
            "user_explanation": request.get("user_explanation"),
            "action_summary": request.get("action_summary"),
            "risk_description": request.get("risk_description"),
            "if_approved": request.get("if_approved"),
            "if_rejected": request.get("if_rejected"),
            "created_at": hitl_state.get("created_at"),
            "expires_at": hitl_state.get("expires_at"),
        },
    }
