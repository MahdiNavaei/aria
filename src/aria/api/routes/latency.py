"""Latency budget dashboard API."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from aria.observability.latency import get_budget_tracker

router = APIRouter()


@router.get("/latency/budgets")
async def get_active_budgets() -> dict:
    """Return all active latency budgets."""
    tracker = get_budget_tracker()
    budgets = tracker.get_all_active_budgets()
    return {"count": len(budgets), "budgets": [b.to_dashboard_dict() for b in budgets]}


@router.get("/latency/budgets/{trace_id}", response_model=None)
async def get_budget(trace_id: str) -> JSONResponse | dict:
    """Return budget for a specific trace."""
    tracker = get_budget_tracker()
    budget = tracker.get_budget(trace_id)
    if not budget:
        return JSONResponse(status_code=404, content={"error": "Budget not found"})
    return budget.to_dashboard_dict()
