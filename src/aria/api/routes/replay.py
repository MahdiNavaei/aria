"""Replay API endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from aria.replay import CounterfactualConfig, ReplayConfiguration, ReplayMode, get_replay_engine

router = APIRouter()


class ReplayRequest(BaseModel):
    trace_id: str
    mode: str = "exact"
    stop_on_divergence: bool = True
    counterfactuals: list[dict[str, Any]] = Field(default_factory=list)


@router.post("/replay")
async def replay_trace(request: ReplayRequest) -> dict[str, Any]:
    engine = get_replay_engine()
    cfs = [CounterfactualConfig(**c) for c in request.counterfactuals] if request.counterfactuals else []
    config = ReplayConfiguration(
        trace_id=request.trace_id,
        mode=ReplayMode(request.mode),
        stop_on_divergence=request.stop_on_divergence,
        counterfactuals=cfs,
    )
    result = await engine.replay_with_config(config)
    return result.to_summary()


@router.get("/replay/{trace_id}")
async def simple_replay(trace_id: str) -> dict[str, Any]:
    engine = get_replay_engine()
    result = await engine.replay(trace_id)
    return result.to_summary()


@router.post("/replay/{trace_id}/counterfactual")
async def counterfactual_replay(
    trace_id: str,
    counterfactuals: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Replay a trace with counterfactual modifications."""
    from aria.replay.config import ReplayConfiguration  # noqa: PLC0415

    engine = get_replay_engine()
    config = ReplayConfiguration(
        trace_id=trace_id,
        mode="counterfactual",
        counterfactuals=counterfactuals or {},
    )
    result = await engine.replay_with_config(config)
    return result.to_summary()
