"""Artifact lifecycle routes (promote / rollback)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException

from aria.config import get_settings

router = APIRouter()


def _artifact_roots() -> list[Path]:
    root = Path(get_settings().learning.artifacts_dir)
    return [root / "skills", root / "policies", root / "uirefs"]


def _find_artifact_file(artifact_id: str) -> Path | None:
    for folder in _artifact_roots():
        path = folder / f"{artifact_id}.json"
        if path.exists():
            return path
    return None


def _read_payload(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Failed to parse artifact payload: {exc}") from exc


def _write_payload(path: Path, payload: dict[str, Any]) -> None:
    try:
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Failed to persist artifact payload: {exc}") from exc


@router.post("/artifacts/{artifact_id}/promote")
async def promote_artifact(artifact_id: str) -> dict[str, Any]:
    """Promote one learning artifact to stable tier."""
    path = _find_artifact_file(artifact_id)
    if path is None:
        raise HTTPException(status_code=404, detail="Artifact not found")

    payload = _read_payload(path)
    confidence = float(payload.get("confidence", 0.5))
    payload["confidence"] = min(1.0, max(confidence, 0.8))
    payload["tier"] = "stable"
    payload["lifecycle_status"] = "promoted"
    payload["promoted_at"] = datetime.now(tz=UTC).isoformat()

    _write_payload(path, payload)
    return {"artifact_id": artifact_id, "status": "promoted", "path": str(path)}


@router.post("/artifacts/{artifact_id}/rollback")
async def rollback_artifact(artifact_id: str) -> dict[str, Any]:
    """Rollback one artifact to experimental tier."""
    path = _find_artifact_file(artifact_id)
    if path is None:
        raise HTTPException(status_code=404, detail="Artifact not found")

    payload = _read_payload(path)
    confidence = float(payload.get("confidence", 0.5))
    payload["confidence"] = max(0.0, min(confidence, 0.5))
    payload["tier"] = "experimental"
    payload["lifecycle_status"] = "rolled_back"
    payload["rolled_back_at"] = datetime.now(tz=UTC).isoformat()

    _write_payload(path, payload)
    return {"artifact_id": artifact_id, "status": "rolled_back", "path": str(path)}
