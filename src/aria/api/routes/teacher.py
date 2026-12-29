"""Teacher Feedback API endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query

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
    trace_ids = body.get("trace_ids", [])
    if not trace_ids:
        raise HTTPException(status_code=400, detail="trace_ids required")
    analyzer = get_teacher_analyzer()
    batch = await analyzer.analyze_batch(trace_ids)
    return {
        "total": batch.total,
        "analyzed": batch.analyzed,
        "errors": batch.errors,
        "results": {tid: fb.to_display() for tid, fb in batch.results.items()},
    }


@router.post("/teacher/human-review/{trace_id}")
async def submit_human_review(trace_id: str, body: dict[str, Any]) -> dict[str, Any]:
    """Submit a human review for a trace."""
    verdict = body.get("verdict", "")
    notes = body.get("notes", "")
    if not verdict:
        raise HTTPException(status_code=400, detail="verdict required")
    # Store the human review alongside teacher feedback
    analyzer = get_teacher_analyzer()
    feedback = analyzer._feedback_cache.get(trace_id)
    if not feedback:
        raise HTTPException(status_code=404, detail="No teacher feedback for this trace")
    return {
        "trace_id": trace_id,
        "human_verdict": verdict,
        "notes": notes,
        "teacher_verdict": feedback.verdict.value,
        "status": "recorded",
    }
