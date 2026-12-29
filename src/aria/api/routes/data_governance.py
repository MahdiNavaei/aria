"""Data governance control endpoints used by Settings UI."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException

from aria.config import get_settings
from aria.core.security.secrets import get_secrets_manager

router = APIRouter()


@router.post("/data-governance/delete/{category}")
async def delete_data(category: str) -> dict[str, Any]:
    """Delete a category of local user data."""
    normalized = category.strip().lower()
    deleted_paths: list[str] = []

    settings = get_settings()
    targets = _category_targets(normalized, settings)
    if targets is None:
        raise HTTPException(status_code=400, detail=f"Unknown data category: {category}")

    for path in targets:
        removed = _remove_path(path)
        if removed:
            deleted_paths.append(str(path))

    return {"ok": True, "category": normalized, "deleted_paths": deleted_paths}


@router.post("/data-governance/reset-skills")
async def reset_skills() -> dict[str, Any]:
    """Delete learned skills/policies/uirefs artifacts."""
    artifacts_root = Path(get_settings().learning.artifacts_dir)
    deleted = []
    for name in ("skills", "policies", "uirefs"):
        target = artifacts_root / name
        if _remove_path(target):
            deleted.append(str(target))
    return {"ok": True, "deleted_paths": deleted}


@router.post("/data-governance/revoke-access")
async def revoke_access() -> dict[str, Any]:
    """Revoke all active runtime secrets/tokens."""
    manager = get_secrets_manager()
    revoked_count = manager.revoke_all(reason="user_request")
    return {"ok": True, "revoked_count": revoked_count}


@router.get("/data-governance/export-summary")
async def export_summary() -> dict[str, Any]:
    """Return summary of user-governed local data."""
    settings = get_settings()
    artifacts_root = Path(settings.learning.artifacts_dir)
    user_root = Path(settings.user_context.storage_path)
    jobs_dir = Path(settings.job_apply.jobs_dir)

    return {
        "artifacts": {
            "skills": _count_json(artifacts_root / "skills"),
            "policies": _count_json(artifacts_root / "policies"),
            "uirefs": _count_json(artifacts_root / "uirefs"),
        },
        "user_context": {
            "identities": _count_json(user_root / "identities"),
            "profiles": _count_json(user_root / "profiles"),
            "preferences": _count_json(user_root / "preferences"),
            "history_files": _count_json(user_root / "history"),
        },
        "jobs": {
            "files": _count_json(jobs_dir),
        },
    }


def _category_targets(category: str, settings: Any) -> list[Path] | None:  # noqa: ANN401
    artifacts_root = Path(settings.learning.artifacts_dir)
    user_root = Path(settings.user_context.storage_path)
    jobs_dir = Path(settings.job_apply.jobs_dir)

    mapping = {
        "all": [artifacts_root, user_root, jobs_dir],
        "artifacts": [artifacts_root],
        "profile": [user_root / "profiles", user_root / "preferences", user_root / "identities"],
        "history": [user_root / "history"],
        "jobs": [jobs_dir],
    }
    return mapping.get(category)


def _remove_path(path: Path) -> bool:
    if not path.exists():
        return False
    if path.is_file():
        path.unlink(missing_ok=True)
        return True
    if path.is_dir():
        # Keep directory root for app stability; clear contents only.
        for child in path.iterdir():
            if child.is_dir():
                shutil.rmtree(child, ignore_errors=True)
            else:
                child.unlink(missing_ok=True)
        return True
    return False


def _count_json(path: Path) -> int:
    if not path.exists():
        return 0
    if path.is_file():
        return int(path.suffix.lower() == ".json")
    return sum(1 for item in path.rglob("*.json"))
