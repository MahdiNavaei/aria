"""Teacher Feedback API endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from aria.api.auth import Principal, require_admin_principal
from aria.teacher import get_teacher_analyzer

router = APIRouter()


@router.post("/teacher/analyze/{trace_id}")
async def analyze_trace(trace_id: str, task_description: str | None = None) -> dict[str, Any]:
    analyzer = get_teacher_analyzer()
    try:
        fb, dec = await analyzer.analyze_trace(trace_id, task_description)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"trace_id": trace_id, "feedback": fb.to_display(), "decision": {"action": dec.action.value, "reason": dec.reason, "learning_weight": dec.learning_weight, "rules": dec.rules_applied}}


@router.get("/teacher/feedback/{trace_id}")
async def get_feedback(trace_id: str) -> dict[str, Any]:
    analyzer = get_teacher_analyzer()
    fb = analyzer.get_feedback(trace_id)
    if not fb:
        raise HTTPException(status_code=404, detail="Not found")
    return fb.to_display()


@router.get("/teacher/pending-reviews")
async def pending_reviews() -> dict[str, Any]:
    analyzer = get_teacher_analyzer()
    pending = await analyzer.get_pending_reviews()
    return {"count": len(pending), "traces": [{"trace_id": tid, "summary": fb.summary[:200], "verdict": fb.verdict.value} for tid, fb in pending]}


@router.post("/teacher/batch")
async def analyze_batch(body: dict[str, Any]) -> dict[str, Any]:
    """Analyze multiple traces in batch."""
    trace_ids = body.get("trace_ids")
    if (not isinstance(trace_ids, list) or not 1 <= len(trace_ids) <= 20
            or any(not isinstance(item, str) or not item or len(item) > 128 for item in trace_ids)
            or len(set(trace_ids)) != len(trace_ids)):
        raise HTTPException(status_code=400, detail="Provide 1 to 20 unique trace_ids")
    analyzer = get_teacher_analyzer()
    results, errors = await analyzer.analyze_selected(trace_ids)
    return {
        "total": len(trace_ids), "analyzed": len(results), "errors": errors,
        "results": {tid: fb.to_display() for tid, fb in results.items()},
    }


@router.post("/teacher/human-review/{trace_id}")
async def submit_human_review(trace_id: str, body: dict[str, Any],
                              principal: Principal = Depends(require_admin_principal)) -> dict[str, Any]:
    """Record an administrator's review; no automatic learning promotion."""
    verdict, notes = body.get("verdict"), body.get("notes", "")
    if verdict not in ("approve", "reject", "needs_review") or not isinstance(notes, str) or len(notes) > 2000:
        raise HTTPException(status_code=400, detail="Invalid review")
    analyzer = get_teacher_analyzer()
    try:
        return analyzer.record_human_review(trace_id, principal_id=principal.user_id, verdict=verdict, notes=notes)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Teacher feedback unavailable") from exc
    except OSError as exc:
        raise HTTPException(status_code=503, detail="Review could not be recorded") from exc
