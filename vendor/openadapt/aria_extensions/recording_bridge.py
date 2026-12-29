"""Recording Bridge for OpenAdapt integration."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from aria.config import get_settings
from aria.models.events import EventType
from aria.utils.events import EventEmitter
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class RecordingBridge:
    """Bridge to OpenAdapt recording functionality."""

    def __init__(self) -> None:
        """Initialize recording bridge."""
        self._recording = False
        self._current_recording: dict[str, Any] | None = None
        self._recording_start: datetime | None = None
        self._action_buffer: list[dict[str, Any]] = []
        self._recordings_dir = Path(get_settings().vendor.openadapt.recordings_dir)
        self._recordings_dir.mkdir(parents=True, exist_ok=True)

    async def start_recording(self, name: str, description: str = "") -> str:
        """Start a new recording session."""
        if self._recording:
            logger.warning("Recording already in progress")
            return self._current_recording.get("id", "") if self._current_recording else ""

        recording_id = f"rec_{datetime.now(UTC).strftime('%Y%m%d_%H%M%S')}"
        self._recording = True
        self._recording_start = datetime.now(UTC)
        self._action_buffer = []
        self._current_recording = {
            "id": recording_id,
            "name": name,
            "description": description,
            "started_at": self._recording_start.isoformat(),
            "actions": [],
        }

        await self._start_openadapt_capture()

        await self._emit_event(
            EventType.HUMAN_ACTION_RECEIVED,
            {"type": "recording_started", "recording_id": recording_id, "name": name},
        )

        logger.info("Recording started", recording_id=recording_id, name=name)
        return recording_id

    async def stop_recording(self) -> dict[str, Any] | None:
        """Stop recording and return recording data."""
        if not self._recording:
            return None

        self._recording = False
        await self._stop_openadapt_capture()

        recording = self._current_recording
        self._current_recording = None

        if recording and self._recording_start:
            recording["ended_at"] = datetime.now(UTC).isoformat()
            recording["actions"] = self._action_buffer
            recording["duration_seconds"] = (
                datetime.now(UTC) - self._recording_start
            ).total_seconds()

            path = self._recordings_dir / f"{recording['id']}.json"
            try:
                path.write_text(json.dumps(recording, indent=2), encoding="utf-8")
                logger.debug("Recording saved", path=str(path))
            except OSError as exc:
                logger.error(
                    "Failed to save recording to disk",
                    recording_id=recording["id"],
                    error=str(exc),
                )

        self._action_buffer = []
        self._recording_start = None

        actions_count = len(recording.get("actions", [])) if recording else 0
        logger.info(
            "Recording stopped",
            recording_id=recording["id"] if recording else "unknown",
            actions_count=actions_count,
        )

        await self._emit_event(
            EventType.HUMAN_ACTION_RECEIVED,
            {
                "type": "recording_stopped",
                "actions": actions_count,
            },
        )

        return recording

    def record_action(self, action: dict[str, Any]) -> None:
        """Record a single action (called by hooks)."""
        if not self._recording or self._recording_start is None:
            return

        action["timestamp"] = datetime.now(UTC).isoformat()
        action["relative_time"] = (
            datetime.now(UTC) - self._recording_start
        ).total_seconds()
        self._action_buffer.append(action)

    @property
    def is_recording(self) -> bool:
        """Return whether recording is in progress."""
        return self._recording

    async def _start_openadapt_capture(self) -> None:
        """Start the actual OpenAdapt capture.

        TODO: This requires OpenAdapt's recording module to be installed and
        running as a subprocess or imported directly. The integration would:
        1. Import openadapt.record module
        2. Start a recording session with mouse/keyboard hooks
        3. Stream recorded actions to self.record_action()
        See: https://github.com/OpenAdaptAI/OpenAdapt
        """
        try:
            # Placeholder - requires OpenAdapt subprocess integration
            logger.info("OpenAdapt capture requested (not yet wired)")
        except ImportError:
            logger.warning("OpenAdapt not fully installed, using fallback")

    async def _stop_openadapt_capture(self) -> None:
        """Stop the OpenAdapt capture."""
        try:
            pass
        except ImportError:
            logger.debug("OpenAdapt capture stop skipped")

    async def _emit_event(self, event_type: EventType, payload: dict[str, Any]) -> None:
        """Emit event with error handling."""
        try:
            await EventEmitter.emit(event_type, payload)
        except RuntimeError as exc:
            logger.debug("Event context not initialized", error=str(exc))
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to emit recording event", error=str(exc))