"""Feature flag and A/B testing API routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from aria.core.config import Variant, get_ab_test_manager, get_feature_flag_manager

router = APIRouter()


class FeatureFlagUpdate(BaseModel):
    """Partial update for a feature flag."""

    enabled: bool | None = None
    rollout_percent: int | None = Field(default=None, ge=0, le=100)


class VariantPayload(BaseModel):
    """One variant payload for experiment creation."""

    name: str
    weight: float = Field(default=0.5, ge=0)
    payload: dict[str, Any] = Field(default_factory=dict)


class ExperimentCreate(BaseModel):
    """Experiment creation payload."""

    name: str
    variants: list[VariantPayload]


@router.get("/features")
async def list_feature_flags() -> dict[str, dict[str, Any]]:
    """List all feature flags."""
    manager = get_feature_flag_manager()
    await manager.reload_if_stale()
    return {
        name: flag.model_dump(mode="json")
        for name, flag in manager.list_all().items()
    }


@router.patch("/features/{flag_name}")
async def update_feature_flag(
    flag_name: str,
    payload: FeatureFlagUpdate,
) -> dict[str, Any]:
    """Update one feature flag."""
    manager = get_feature_flag_manager()
    flags = manager.list_all()
    if flag_name not in flags:
        raise HTTPException(status_code=404, detail=f"Unknown feature flag: {flag_name}")

    existing = flags[flag_name]
    enabled = existing.enabled if payload.enabled is None else payload.enabled
    rollout_percent = (
        existing.rollout_percent if payload.rollout_percent is None else payload.rollout_percent
    )

    updated = await manager.aset_flag(
        flag_name,
        enabled=enabled,
        rollout_percent=rollout_percent,
    )
    return updated.model_dump(mode="json")


@router.post("/experiments")
async def create_experiment(payload: ExperimentCreate) -> dict[str, Any]:
    """Create or replace an A/B experiment."""
    manager = get_ab_test_manager()
    variants = [
        Variant(name=item.name, weight=item.weight, payload=item.payload)
        for item in payload.variants
    ]
    experiment = manager.create_experiment(payload.name, variants)
    return {
        "name": experiment.name,
        "variants": [item.name for item in experiment.variants],
        "started_at": experiment.started_at.isoformat(),
    }


@router.get("/experiments/{experiment_name}/assign")
async def assign_variant(
    experiment_name: str,
    subject_id: str,
) -> dict[str, str]:
    """Assign one subject to experiment variant and record exposure."""
    manager = get_ab_test_manager()
    try:
        variant = manager.record_exposure(experiment_name, subject_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"experiment": experiment_name, "subject_id": subject_id, "variant": variant}


@router.post("/experiments/{experiment_name}/convert")
async def record_conversion(
    experiment_name: str,
    subject_id: str,
    converted: bool = True,
) -> dict[str, str]:
    """Record conversion for a subject."""
    manager = get_ab_test_manager()
    try:
        variant = manager.record_conversion(
            experiment_name,
            subject_id,
            converted=converted,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"experiment": experiment_name, "subject_id": subject_id, "variant": variant}


@router.get("/experiments/{experiment_name}")
async def get_experiment_results(experiment_name: str) -> dict[str, Any]:
    """Return computed experiment results."""
    manager = get_ab_test_manager()
    try:
        result = manager.results(experiment_name)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return result.model_dump(mode="json")
