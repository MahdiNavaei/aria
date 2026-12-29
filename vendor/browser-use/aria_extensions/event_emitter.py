"""Browser Event Emitter for ARIA integration."""

from __future__ import annotations

from aria.models.events import EventType
from aria.utils.events import EventEmitter
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class BrowserEventEmitter:
    """Emit ARIA events for browser-use actions."""

    async def on_navigation(self, url: str, source: str = "browser_use") -> None:
        """Emit navigation event."""
        await _emit_event(
            EventType.HAND_EXECUTION_COMPLETED,
            {
                "capability": "web.navigate",
                "success": True,
                "data": {"url": url, "source": source},
            },
        )

    async def on_click(
        self,
        element_description: str,
        coordinates: tuple[int, int] | None = None,
    ) -> None:
        """Emit click event."""
        await _emit_event(
            EventType.HAND_EXECUTION_COMPLETED,
            {
                "capability": "web.click",
                "success": True,
                "data": {
                    "element": element_description,
                    "coordinates": coordinates,
                    "source": "browser_use",
                },
            },
        )

    async def on_type(self, element_description: str, text_length: int) -> None:
        """Emit type event (without actual text for privacy)."""
        await _emit_event(
            EventType.HAND_EXECUTION_COMPLETED,
            {
                "capability": "web.type",
                "success": True,
                "data": {
                    "element": element_description,
                    "text_length": text_length,
                    "source": "browser_use",
                },
            },
        )

    async def on_action_failed(self, action: str, error: str) -> None:
        """Emit action failure event."""
        await _emit_event(
            EventType.HAND_EXECUTION_FAILED,
            {
                "capability": f"browser_use.{action}",
                "success": False,
                "error": error,
                "source": "browser_use",
            },
        )


async def _emit_event(event_type: EventType, payload: dict) -> None:
    try:
        await EventEmitter.emit(event_type, payload)
    except RuntimeError as exc:
        logger.debug("Event context not initialized", error=str(exc))
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to emit browser-use event", error=str(exc), event_type=str(event_type))