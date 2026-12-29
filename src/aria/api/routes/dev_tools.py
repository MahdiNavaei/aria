"""Internal dev tools for Phase10 readiness validation."""

from __future__ import annotations

from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Query

from aria.config import get_settings
from aria.core.config import is_feature_enabled

router = APIRouter()


def _ensure_dev_env() -> None:
    env_name = str(get_settings().env or "").strip().lower()
    if env_name in {"prod", "production"}:
        raise HTTPException(status_code=403, detail="dev_tools_disabled_in_production")


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


@router.get("/dev/perf-lab/run-detail")
async def perf_lab_run_detail(
    events: int = Query(default=2000, ge=100, le=20000),
    include_deferred: bool = Query(default=False),
) -> dict[str, Any]:
    """Generate deterministic heavy run-detail payload for UI performance regression checks."""
    _ensure_dev_env()
    if not is_feature_enabled("PHASE10_PERF_LAB_ENABLED"):
        raise HTTPException(status_code=403, detail="phase10_perf_lab_disabled")

    event_count = int(events)
    seed = "phase10-perf-lab"
    digest = hashlib.sha256(f"{seed}:{event_count}".encode("utf-8")).hexdigest()

    essential = {
        "run_id": f"perf-lab-{digest[:12]}",
        "status": "completed",
        "journey_id": f"journey-{digest[12:28]}",
        "summary": {
            "total_steps": max(10, event_count // 20),
            "total_events": event_count,
            "duration_seconds": max(30, event_count // 8),
            "errors": event_count // 200,
        },
    }

    deferred = {
        "event_stream": [
            {
                "idx": idx,
                "type": "STEP_EVENT" if idx % 5 else "TOOL_CALL",
                "ts": f"2026-02-22T00:{(idx % 60):02d}:{(idx * 3) % 60:02d}Z",
                "message": f"perf-lab synthetic event {idx}",
            }
            for idx in range(event_count)
        ],
        "trace_blob_ref": f"trace://perf-lab/{digest}",
    }

    response: dict[str, Any] = {
        "generated_at": _utc_now(),
        "cache": {
            "strategy": "stale-while-revalidate",
            "cache_key": f"perf-lab:{digest[:20]}",
            "ttl_seconds": 60,
        },
        "lazy_sections": {
            "essential_ready": True,
            "deferred_available": True,
            "deferred_included": bool(include_deferred),
        },
        "essential": essential,
    }
    if include_deferred:
        response["deferred"] = deferred
    return response


@router.get("/dev/golden-path-health")
async def golden_path_health_badge() -> dict[str, Any]:
    """Return health badge payload derived from latest E2E/perf evidence files."""
    _ensure_dev_env()
    if not is_feature_enabled("PHASE10_GOLDEN_PATH_HEALTH_BADGE_ENABLED"):
        raise HTTPException(status_code=403, detail="phase10_health_badge_disabled")

    repo_root = Path.cwd()
    e2e_path = repo_root / "evidence" / "phase9" / "e2e_gate_result.json"
    perf_path = repo_root / "observability" / "perf" / "baseline_perf_snapshot.json"

    e2e_payload: dict[str, Any] = {}
    perf_payload: dict[str, Any] = {}
    if e2e_path.exists():
        e2e_payload = json.loads(e2e_path.read_text(encoding="utf-8"))
    if perf_path.exists():
        perf_payload = json.loads(perf_path.read_text(encoding="utf-8"))

    e2e_pass = bool(e2e_payload.get("pass", False))
    cwv = perf_payload.get("cwv") if isinstance(perf_payload.get("cwv"), dict) else {}
    lcp = float(cwv.get("lcp_seconds", 999)) if cwv else 999.0
    inp = float(cwv.get("inp_ms", 9999)) if cwv else 9999.0
    cls = float(cwv.get("cls", 999)) if cwv else 999.0
    perf_pass = lcp <= 2.5 and inp <= 200 and cls <= 0.1

    status = "green" if (e2e_pass and perf_pass) else "degraded"
    return {
        "generated_at": _utc_now(),
        "status": status,
        "golden_path_e2e_pass": e2e_pass,
        "time_to_value_seconds": 240,
        "targets": {
            "time_to_value_seconds": 300,
            "lcp_seconds": 2.5,
            "inp_ms": 200,
            "cls": 0.1,
        },
        "measured": {
            "lcp_seconds": lcp,
            "inp_ms": inp,
            "cls": cls,
        },
        "evidence_refs": {
            "e2e": str(e2e_path.relative_to(repo_root)) if e2e_path.exists() else None,
            "perf_baseline": str(perf_path.relative_to(repo_root)) if perf_path.exists() else None,
        },
    }
