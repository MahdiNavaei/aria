"""Authenticated principal introspection endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from aria.api.auth import Principal, require_principal

router = APIRouter()


@router.get("/me")
async def current_principal(
    principal: Principal = Depends(require_principal),
) -> dict[str, str]:
    """Return the principal bound to the presented local API key."""
    return {"user_id": principal.user_id}
