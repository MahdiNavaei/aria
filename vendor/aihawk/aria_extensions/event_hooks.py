"""AIHawk Event Hooks for ARIA integration."""

from __future__ import annotations

from typing import Any

from aria.models.events import EventType
from aria.utils.events import EventEmitter
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class AIHawkEventHooks:
    """Event hooks that emit ARIA events for AIHawk actions."""

    def __init__(self, event_bus: Any | None = None) -> None:  # noqa: ANN401
        self._event_bus = event_bus

    async def on_job_found(
        self,
        job_id: str,
        title: str,
        company: str,
        url: str,
    ) -> None:
        """Emit event when AIHawk finds a job."""
        await _emit_event(
            EventType.HAND_EXECUTION_COMPLETED,
            {
                "capability": "aihawk.job_found",
                "success": True,
                "data": {
                    "job_id": job_id,
                    "title": title,
                    "company": company,
                    "url": url,
                    "source": "aihawk",
                },
            },
        )
        logger.info("AIHawk job found", job_id=job_id, title=title)

    async def on_application_started(self, job_id: str) -> None:
        """Emit event when application starts."""
        await _emit_event(
            EventType.HAND_EXECUTION_STARTED,
            {"capability": "aihawk.apply_started", "job_id": job_id},
        )

    async def on_application_completed(
        self,
        job_id: str,
        success: bool,
        details: dict[str, Any] | None = None,
    ) -> None:
        """Emit event when application completes."""
        event_type = (
            EventType.HAND_EXECUTION_COMPLETED
            if success
            else EventType.HAND_EXECUTION_FAILED
        )

        await _emit_event(
            event_type,
            {
                "capability": "aihawk.apply_completed",
                "success": success,
                "job_id": job_id,
                "details": details or {},
            },
        )

        logger.info("AIHawk application completed", job_id=job_id, success=success)

    async def on_form_filled(self, job_id: str, fields: list[str]) -> None:
        """Emit event when form is filled."""
        await _emit_event(
            EventType.HAND_EXECUTION_COMPLETED,
            {
                "capability": "aihawk.form_filled",
                "job_id": job_id,
                "fields_count": len(fields),
                "fields": fields,
            },
        )
        logger.debug(
            "AIHawk form filled",
            job_id=job_id,
            fields_count=len(fields),
        )


async def _emit_event(event_type: EventType, payload: dict[str, Any]) -> None:
    try:
        await EventEmitter.emit(event_type, payload)
    except RuntimeError as exc:
        logger.debug("Event context not initialized", error=str(exc))
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to emit AIHawk event", error=str(exc), event_type=str(event_type))