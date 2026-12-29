"""Failure Taxonomy API endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

from aria.failures import get_analyzer, get_clusterer, get_failure_store

router = APIRouter()


@router.get("/failures/analysis")
async def get_analysis(hours: int = Query(24, ge=1, le=168)) -> dict[str, Any]:
    analyzer = get_analyzer()
    report = await analyzer.analyze(hours=hours)
    top_clusters = [
        {
            "cluster_id": cluster.cluster_id,
            "category": cluster.category.value,
            "count": cluster.failure_count,
        }
        for cluster in report.clusters[:5]
    ]
    recent_failures = [
        {
            "error_message": failure.error_message[:200],
            "severity": failure.severity.value,
            "category": failure.category.value,
        }
        for failure in get_failure_store().get_recent(hours=hours, limit=20)
    ]
    return {
        "report_id": report.report_id,
        "window_hours": report.analysis_window_hours,
        "total_failures": report.total_failures,
        "clusters": len(report.clusters),
        "patterns": len(report.patterns),
        "health_score": report.health_score,
        "health_summary": report.health_summary,
        "top_clusters": top_clusters,
        "recent_failures": recent_failures,
    }


@router.get("/failures/clusters")
async def get_clusters(hours: int = Query(24, ge=1, le=168)) -> dict[str, Any]:
    clusterer = get_clusterer()
    clusters = clusterer.cluster_recent(hours=hours)
    return {"count": len(clusters), "clusters": [c.model_dump(mode="json") for c in clusters]}


@router.get("/failures/recent")
async def get_recent(hours: int = Query(24, ge=1, le=168), limit: int = Query(50, ge=1, le=500)) -> dict[str, Any]:
    store = get_failure_store()
    recs = store.get_recent(hours=hours, limit=limit)
    return {"failures": [{"failure_id": r.failure_id, "error_message": r.error_message[:200], "category": r.category.value, "severity": r.severity.value, "source": r.source.value} for r in recs]}


@router.post("/failures")
async def record_failure(body: dict[str, Any]) -> dict[str, Any]:
    """Record a new failure for analysis."""
    from aria.failures.classifier import classify_failure  # noqa: PLC0415
    from aria.failures.analyzer import get_failure_analyzer  # noqa: PLC0415

    error_message = body.get("error_message", "")
    component = body.get("component", "")
    context = body.get("context", {})

    record = classify_failure(error_message, component, context)
    analyzer = get_failure_analyzer()
    analyzer.record_failure(record)

    return {"failure_id": record.failure_id, "category": record.category.value, "severity": record.severity.value}


@router.get("/failures/{failure_id}")
async def get_failure(failure_id: str) -> dict[str, Any]:
    """Get a single failure record by ID."""
    store = get_failure_store()
    for rec in store.get_recent(hours=168, limit=1000):
        if rec.failure_id == failure_id:
            return rec.model_dump(mode="json")
    return JSONResponse(status_code=404, content={"error": "Failure not found"})
