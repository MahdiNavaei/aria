"""Screenshot streaming for UI clients."""

from __future__ import annotations

import asyncio
import base64
import contextlib
from io import BytesIO
from typing import TYPE_CHECKING

from PIL import Image

from aria.config import get_settings
from aria.core.task_scope import active_task_scope
from aria.utils.logging import get_logger

if TYPE_CHECKING:
    from aria.api.websocket.server import ConnectionManager

logger = get_logger(__name__)


def _get_manager() -> ConnectionManager:
    """Get the connection manager (lazy import to avoid circular dependency)."""
    from aria.api.websocket.server import manager  # noqa: PLC0415

    return manager


class ScreenshotStreamer:
    """Stream screenshots to connected WebSocket clients."""

    def __init__(self, *, interval: float = 1.0, quality: int = 50) -> None:
        """Initialize the screenshot streamer.

        Args:
            interval: Capture interval in seconds.
            quality: JPEG quality (0-100).

        """
        self.interval = interval
        self.quality = quality
        self._tasks: dict[str, asyncio.Task[None]] = {}

    async def start(self, session_id: str) -> None:
        """Start one stream per task; never replace another task's stream."""
        existing = self._tasks.get(session_id)
        if existing is not None and not existing.done():
            return
        self._tasks[session_id] = asyncio.create_task(self._stream_loop(session_id))
        logger.info("Screenshot streaming started", session_id=session_id)

    async def stop(self, session_id: str | None = None) -> None:
        """Stop only the selected task (or all streams on service shutdown)."""
        keys = [session_id] if session_id is not None else list(self._tasks)
        tasks = [task for key in keys if (task := self._tasks.pop(key, None)) is not None]
        for task in tasks:
            task.cancel()
        for task in tasks:
            with contextlib.suppress(asyncio.CancelledError):
                await task

    async def _stream_loop(self, session_id: str) -> None:
        """Capture only the browser page attached to the active scoped task."""
        ui_settings = get_settings().ui.screenshot_streaming
        interval = max(0.2, ui_settings.interval_ms / 1000)
        while True:
            try:
                scope = active_task_scope(session_id)
                service = scope.services.get("screenshot_service") if scope else None
                if service is not None and service.has_browser_page:
                    screenshot = await service.capture(source="browser")
                    # Scope closed or replaced during asynchronous capture: drop
                    # the frame. There is deliberately no singleton fallback.
                    if active_task_scope(session_id) is scope:
                        compressed = self._compress_screenshot(screenshot.image_bytes, max_width=ui_settings.max_width)
                        await _get_manager().send_to_session(
                            session_id,
                            {
                                "type": "screenshot",
                                "session_id": session_id,
                                "data": compressed,
                                "width": screenshot.width,
                                "height": screenshot.height,
                                "timestamp": screenshot.timestamp.isoformat(),
                            },
                        )
            except Exception as exc:  # noqa: BLE001
                logger.debug("Scoped screenshot unavailable", error_type=type(exc).__name__)
            await asyncio.sleep(interval)

    def _compress_screenshot(self, image_bytes: bytes, *, max_width: int) -> str:
        """Compress and encode screenshot for streaming."""
        with Image.open(BytesIO(image_bytes)) as source:
            image = source.convert("RGB")

        if image.width > max_width:
            ratio = max_width / image.width
            new_size = (max_width, int(image.height * ratio))
            image = image.resize(new_size, Image.Resampling.LANCZOS)

        with BytesIO() as buffer:
            image.save(buffer, format="JPEG", quality=self.quality)
            return base64.b64encode(buffer.getvalue()).decode("utf-8")


_streamer: ScreenshotStreamer | None = None


def get_screenshot_streamer() -> ScreenshotStreamer:
    """Return singleton screenshot streamer."""
    global _streamer  # noqa: PLW0603
    if _streamer is None:
        settings = get_settings().ui.screenshot_streaming
        _streamer = ScreenshotStreamer(
            interval=settings.interval_ms / 1000,
            quality=settings.quality,
        )
    return _streamer
