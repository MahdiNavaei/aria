"""Alert webhook endpoints for Alertmanager integration."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from aria.utils.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.post("/alerts/webhook")
async def alertmanager_webhook(payload: dict[str, Any]) -> dict[str, Any]:
    """Receive Alertmanager webhook payload and log summary."""
    alerts = payload.get("alerts") if isinstance(payload, dict) else None
    count = len(alerts) if isinstance(alerts, list) else 0

    logger.warning(
        "Alertmanager webhook received",
        status=payload.get("status") if isinstance(payload, dict) else "unknown",
        alerts=count,
    )

    return {"received": True, "alerts": count}
