"""API routes for User Context Management."""

from __future__ import annotations

import asyncio
import os
from typing import Any

from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel

from aria.core.user_context.schema import LanguageCode, ResponseStyle
from aria.utils.logging import get_logger

router = APIRouter(prefix="/user-context", tags=["user-context"])
logger = get_logger(__name__)


class UpdateProfileRequest(BaseModel):
    display_name: str | None = None
    headline: str | None = None
    summary: str | None = None
    email: str | None = None
    phone: str | None = None
    linkedin_url: str | None = None
    github_url: str | None = None


class UpdatePreferencesRequest(BaseModel):
    language: LanguageCode | None = None
    response_style: ResponseStyle | None = None
    confirm_before_submit: bool | None = None
    auto_apply_threshold: int | None = None
    save_history: bool | None = None
    anonymize_logs: bool | None = None


class FeedbackRequest(BaseModel):
    rating: int | None = None
    text: str | None = None
    category: str | None = None
    session_id: str | None = None
    domain: str | None = None


@router.get("/{user_id}")
async def get_user_context(user_id: str) -> dict[str, Any]:
    """Get full user context."""
    from aria.core.user_context.manager import get_loaded_context
    manager = await get_loaded_context(user_id)
    return {
        "user_id": user_id,
        "identity": manager.identity.model_dump(mode="json"),
        "profile": manager.profile.model_dump(mode="json") if manager.profile else None,
        "preferences": manager.preferences.model_dump(mode="json"),
        "session": manager.session.model_dump(mode="json") if manager.session else None,
        "context_for_prompt": manager.get_context_for_prompt(),
    }


@router.put("/{user_id}/profile")
async def update_profile(user_id: str, request: UpdateProfileRequest) -> dict[str, Any]:
    """Update user profile."""
    from aria.core.user_context.manager import get_loaded_context
    manager = await get_loaded_context(user_id)
    updates = {k: v for k, v in request.model_dump().items() if v is not None}
    if not manager.profile:
        from aria.core.user_context.profile_builder import get_profile_builder
        builder = get_profile_builder(user_id)
        profile = builder.from_manual({"display_name": updates.get("display_name", user_id), **updates})
        await manager.set_profile(profile)
    else:
        await manager.update_profile(**updates)
    return {"updated": True, "fields": list(updates.keys())}


@router.patch("/{user_id}/profile")
async def patch_profile(user_id: str, request: UpdateProfileRequest) -> dict[str, Any]:
    """Backward-compatible alias for partial profile updates."""
    return await update_profile(user_id, request)


@router.post("/{user_id}/profile/resume")
async def upload_resume(user_id: str, file: UploadFile = File(...)) -> dict[str, Any]:
    """Upload and parse resume."""
    import tempfile
    from pathlib import Path
    from aria.core.user_context.manager import get_loaded_context
    from aria.core.user_context.profile_builder import get_profile_builder

    # Save uploaded file temporarily
    suffix = Path(file.filename or "resume.pdf").suffix
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        builder = get_profile_builder(user_id)
        profile = builder.from_resume(tmp_path)

        manager = await get_loaded_context(user_id)
        if manager.profile:
            profile = builder.merge(manager.profile, profile)

        await manager.set_profile(profile)

        return {
            "parsed": True,
            "display_name": profile.display_name,
            "skills_count": len(profile.skills),
            "experience_count": len(profile.experience),
            "education_count": len(profile.education),
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Resume parsing failed: {e}")
    finally:
        # Ensure UploadFile handle is closed before cleaning up temp file on Windows.
        try:
            await file.close()
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to close uploaded resume file handle", path=tmp_path, error=str(exc))

        for attempt in range(5):
            try:
                os.unlink(tmp_path)
                break
            except FileNotFoundError:
                break
            except PermissionError as exc:
                if attempt == 4:
                    logger.warning("Failed to delete temp resume file", path=tmp_path, error=str(exc))
                    break
                await asyncio.sleep(0.2 * (attempt + 1))


@router.get("/{user_id}/preferences")
async def get_preferences(user_id: str) -> dict[str, Any]:
    """Get user preferences."""
    from aria.core.user_context.manager import get_loaded_context
    manager = await get_loaded_context(user_id)
    return manager.preferences.model_dump(mode="json")


@router.patch("/{user_id}/preferences")
async def update_preferences(user_id: str, request: UpdatePreferencesRequest) -> dict[str, Any]:
    """Update preferences."""
    from aria.core.user_context.manager import get_loaded_context
    manager = await get_loaded_context(user_id)
    updated = []
    for key, value in request.model_dump().items():
        if value is not None:
            await manager.update_preference(key, value)
            updated.append(key)
    return {"updated": updated}


@router.post("/{user_id}/feedback")
async def submit_feedback(user_id: str, request: FeedbackRequest) -> dict[str, Any]:
    """Submit user feedback."""
    from aria.core.user_context.feedback_collector import get_feedback_collector
    collector = get_feedback_collector(user_id)
    entry = await collector.collect(
        rating=request.rating,
        text=request.text,
        category=request.category,
        session_id=request.session_id,
        domain=request.domain,
    )
    return {"feedback_id": entry.feedback_id, "rating": entry.rating}


@router.get("/{user_id}/history")
async def get_history(user_id: str, limit: int = 20) -> dict[str, Any]:
    """Get interaction history."""
    from aria.core.user_context.manager import get_loaded_context
    manager = await get_loaded_context(user_id)
    interactions = await manager.get_recent_interactions(limit)
    return {"total": len(interactions), "interactions": [i.model_dump(mode="json") for i in interactions]}
