"""Warm-up and readiness API routes."""

from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks

from aria.core.warmup import get_warmup_manager

router = APIRouter()


@router.get("/status")
async def warmup_status() -> dict:
    """Return current warmup status: state, last_run_ts, checks, failures."""
    manager = get_warmup_manager()
    return manager.get_status()


@router.post("/run")
async def warmup_run(background_tasks: BackgroundTasks) -> dict:
    """Trigger warmup async; returns run_id immediately."""
    manager = get_warmup_manager()
    run_id = manager.start_run()
    background_tasks.add_task(manager.run, run_id)
    return {"run_id": run_id, "state": "running"}
