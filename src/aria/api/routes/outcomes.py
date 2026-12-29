"""API routes for Outcome Tracking."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from aria.core.outcomes.schema import OutcomeStatus, StatusSource
from aria.core.outcomes.tracker import get_outcome_tracker
from aria.core.outcomes.analyzer import get_analyzer
from aria.core.outcomes.reports import ReportGenerator

router = APIRouter(prefix="/outcomes", tags=["outcomes"])


class CreateOutcomeRequest(BaseModel):
    application_id: str
    job_url: str | None = None
    company_name: str | None = None
    job_title: str | None = None
    platform: str | None = None
    matching_score: float | None = None
    matching_label: str | None = None


class UpdateStatusRequest(BaseModel):
    status: OutcomeStatus
    source: StatusSource = StatusSource.API
    notes: str | None = None


class UpdateFeedbackRequest(BaseModel):
    rejection_reason: str | None = None
    user_notes: str | None = None
    would_apply_again: bool | None = None


@router.post("")
async def create_outcome(request: CreateOutcomeRequest) -> dict[str, Any]:
    tracker = get_outcome_tracker()
    outcome = tracker.create(
        application_id=request.application_id,
        job_url=request.job_url,
        company_name=request.company_name,
        job_title=request.job_title,
        platform=request.platform,
        matching_score=request.matching_score,
        matching_label=request.matching_label,
    )
    return {"outcome_id": outcome.outcome_id, "status": outcome.status.value}


@router.get("")
async def list_outcomes(
    status: OutcomeStatus | None = None,
    company: str | None = None,
    limit: int = Query(default=50, le=200),
    offset: int = 0,
) -> dict[str, Any]:
    tracker = get_outcome_tracker()
    if status:
        outcomes = list(tracker.list_by_status(status))
    elif company:
        outcomes = list(tracker.list_by_company(company))
    else:
        outcomes = list(tracker.list_all())
    total = len(outcomes)
    outcomes = outcomes[offset : offset + limit]
    return {"total": total, "outcomes": [o.model_dump(mode="json") for o in outcomes]}


@router.get("/stats")
async def get_stats() -> dict[str, Any]:
    return get_outcome_tracker().get_stats()


@router.get("/report/weekly")
async def get_weekly_report(format: str = "json") -> Any:
    return ReportGenerator().generate_weekly_report(format=format)


@router.get("/report/monthly")
async def get_monthly_report(format: str = "json") -> Any:
    return ReportGenerator().generate_monthly_report(format=format)


@router.get("/funnel")
async def get_funnel() -> dict[str, Any]:
    analyzer = get_analyzer()
    funnel = analyzer.analyze_funnel()
    return {
        "total": funnel.total_applications,
        "response_rate": funnel.response_rate,
        "interview_rate": funnel.interview_rate,
        "offer_rate": funnel.offer_rate,
        "acceptance_rate": funnel.acceptance_rate,
    }


@router.get("/{outcome_id}")
async def get_outcome(outcome_id: str) -> dict[str, Any]:
    outcome = get_outcome_tracker().get(outcome_id)
    if not outcome:
        raise HTTPException(status_code=404, detail="Outcome not found")
    return outcome.model_dump(mode="json")


@router.patch("/{outcome_id}/status")
async def update_status(outcome_id: str, request: UpdateStatusRequest) -> dict[str, Any]:
    outcome = get_outcome_tracker().update(outcome_id, request.status, request.source, request.notes)
    if not outcome:
        raise HTTPException(status_code=404, detail="Outcome not found")
    return {"outcome_id": outcome.outcome_id, "status": outcome.status.value}


@router.patch("/{outcome_id}/feedback")
async def update_feedback(outcome_id: str, request: UpdateFeedbackRequest) -> dict[str, Any]:
    outcome = get_outcome_tracker().update_feedback(outcome_id, request.rejection_reason, request.user_notes, request.would_apply_again)
    if not outcome:
        raise HTTPException(status_code=404, detail="Outcome not found")
    return {"outcome_id": outcome.outcome_id, "feedback_updated": True}


@router.delete("/{outcome_id}")
async def delete_outcome(outcome_id: str) -> dict[str, Any]:
    if not get_outcome_tracker().delete(outcome_id):
        raise HTTPException(status_code=404, detail="Outcome not found")
    return {"deleted": True}
