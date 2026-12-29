"""HITL bridge for AIHawk workflows."""

from __future__ import annotations

from typing import Any, Awaitable, Callable

from aria.models.events import EventType
from aria.utils.events import EventEmitter
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class AIHawkHITL:
    """Bridge for human-in-the-loop steps."""

    def __init__(
        self,
        event_bus: Any | None = None,  # noqa: ANN401
        hitl_callback: Callable[[str, dict[str, Any]], Awaitable[dict[str, Any]]]
        | None = None,
    ) -> None:
        """Initialize HITL bridge with optional callback."""
        self._event_bus = event_bus
        self._hitl_callback = hitl_callback

    async def request_login(
        self,
        platform: str,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Request human login intervention."""
        payload = {"type": "login_required", "platform": platform, "context": context or {}}
        await self._emit_event(payload)
        logger.info("HITL login requested", platform=platform)
        return await self._dispatch("login", payload)

    async def request_confirmation(
        self,
        action: str,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Request human confirmation for a sensitive action."""
        payload = {"type": "confirmation", "action": action, "context": context or {}}
        await self._emit_event(payload)
        logger.info("HITL confirmation requested", action=action)
        return await self._dispatch("confirmation", payload)

    async def request_captcha(
        self,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Request human captcha solving."""
        payload = {"type": "captcha_required", "context": context or {}}
        await self._emit_event(payload)
        logger.info("HITL captcha requested")
        return await self._dispatch("captcha", payload)

    async def resume(self, context: dict[str, Any] | None = None) -> dict[str, Any]:
        """Signal workflow to resume after human action."""
        payload = {"type": "resume", "context": context or {}}
        await self._emit_event(payload)
        logger.info("HITL resume signaled")
        return await self._dispatch("resume", payload)

    async def _dispatch(self, request_type: str, payload: dict[str, Any]) -> dict[str, Any]:
        if self._hitl_callback is None:
            return {
                "success": False,
                "error": "HITL callback not configured",
                "request_type": request_type,
            }
        return await self._hitl_callback(request_type, payload)

    async def _emit_event(self, payload: dict[str, Any]) -> None:
        try:
            await EventEmitter.emit(EventType.HUMAN_ACTION_RECEIVED, payload)
        except RuntimeError as exc:
            logger.debug("Event context not initialized", error=str(exc))
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to emit HITL event", error=str(exc), payload_type=payload.get("type"))