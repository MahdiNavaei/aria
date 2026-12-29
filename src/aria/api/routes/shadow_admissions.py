"""Review-only API routes for shadow memory admissions."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict

from aria.core.learning.shadow_review_service import (
    ShadowCandidateFilter,
    ShadowCandidateNotFoundError,
    ShadowReviewError,
    ShadowReviewService,
)

router = APIRouter()


class ShadowReviewRequest(BaseModel):
    """Review transition request for one shadow candidate."""

    model_config = ConfigDict(extra="forbid")

    to_state: str
    reviewer: str
    reason: str
    transition_id: str


@router.get("/learning/shadow-admissions/summary")
async def get_shadow_admission_summary() -> dict[str, Any]:
    """Return the current shadow admission review summary."""
    return {"ok": True, "summary": ShadowReviewService.from_default().export_review_summary()}


@router.get("/learning/shadow-admissions")
async def list_shadow_admissions(
    request: Request,
) -> dict[str, Any]:
    """List review-only shadow admission candidates."""
    query = request.query_params
    filters = ShadowCandidateFilter(
        state=query.get("state"),
        admission_target=query.get("admission_target"),
        pii_class=query.get("pii_class"),
        redaction_status=query.get("redaction_status"),
        source_kind=query.get("source_kind"),
        task_id=query.get("task_id"),
        domain=query.get("domain"),
        min_score=_parse_min_score(query.get("min_score")),
        requires_human_review=_parse_optional_bool(query.get("requires_human_review")),
    )
    return {"ok": True, "candidates": ShadowReviewService.from_default().list_candidates(filters)}


@router.get("/learning/shadow-admissions/{candidate_id}")
async def get_shadow_admission(candidate_id: str) -> dict[str, Any]:
    """Return one shadow admission candidate."""
    try:
        candidate = ShadowReviewService.from_default().get_candidate(candidate_id)
    except ShadowCandidateNotFoundError as exc:
        raise HTTPException(status_code=404, detail="candidate_not_found") from exc
    return {"ok": True, "candidate": candidate}


def _parse_min_score(raw: str | None) -> float | None:
    if raw is None:
        return None
    try:
        value = float(raw)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="invalid_min_score") from exc
    if value < 0.0 or value > 1.0:
        raise HTTPException(status_code=422, detail="invalid_min_score")
    return value


def _parse_optional_bool(raw: str | None) -> bool | None:
    if raw is None:
        return None
    normalized = raw.strip().lower()
    if normalized in {"1", "true", "yes"}:
        return True
    if normalized in {"0", "false", "no"}:
        return False
    raise HTTPException(status_code=422, detail="invalid_requires_human_review")


@router.post("/learning/shadow-admissions/{candidate_id}/review")
async def review_shadow_admission(
    candidate_id: str,
    request: ShadowReviewRequest,
) -> dict[str, Any]:
    """Apply an allowed review-only transition."""
    try:
        candidate = ShadowReviewService.from_default().review_candidate(
            candidate_id,
            to_state=request.to_state,
            reviewer=request.reviewer,
            reason=request.reason,
            transition_id=request.transition_id,
        )
    except ShadowCandidateNotFoundError as exc:
        raise HTTPException(status_code=404, detail="candidate_not_found") from exc
    except ShadowReviewError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ok": True, "candidate": candidate}
