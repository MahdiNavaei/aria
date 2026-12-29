"""Why NOT? Inspector API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Query

from aria.inspector import get_inspector

router = APIRouter()


@router.get("/why-not/trace/{trace_id}")
async def why_not_trace(trace_id: str) -> dict:
    """Get all NOT explanations for a trace."""
    inspector = get_inspector()
    responses = await inspector.inspect_trace(trace_id)
    return {
        "trace_id": trace_id,
        "blocked_actions": len(responses),
        "explanations": [r.to_display_dict() for r in responses],
    }


@router.get("/why-not/{action}")
async def why_not_action(
    action: str,
    trace_id: str | None = Query(None),
    step_id: str | None = Query(None),
) -> dict:
    """Explain why an action was not executed."""
    inspector = get_inspector()
    response = await inspector.inspect(action=action, trace_id=trace_id, step_id=step_id)
    return response.to_display_dict()
