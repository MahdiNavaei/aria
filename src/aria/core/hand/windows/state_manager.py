"""Window state management helpers for reliable desktop automation."""

from __future__ import annotations

import asyncio
from typing import Any

from aria.observability.windows.signals import emit_signal


class WindowStateManager:
    """Helpers for foreground/idle checks and dialog detection."""

    async def ensure_foreground(self, window: Any) -> bool:
        """Bring target window to foreground."""
        try:
            if hasattr(window, "restore"):
                try:
                    window.restore()
                except Exception:  # noqa: BLE001
                    pass
            window.set_focus()
            title = ""
            try:
                title = str(window.window_text() or "")
            except Exception:  # noqa: BLE001
                title = ""
            emit_signal("window.focus_changed", "Window focused", window_title=title)
            return True
        except Exception as exc:  # noqa: BLE001
            emit_signal(
                "window.not_found",
                "Failed to focus window",
                details={"error": str(exc)},
            )
            return False

    async def wait_for_idle(self, timeout_ms: int = 5_000) -> bool:
        """Wait a short stabilization period."""
        await asyncio.sleep(min(timeout_ms, 10_000) / 1000)
        return True

    async def handle_known_dialog(self, dialog_title: str) -> str:
        """Return best effort action for known dialogs."""
        lowered = dialog_title.lower()
        if "uac" in lowered or "permission" in lowered:
            emit_signal("window.unexpected_dialog", "UAC dialog detected", window_title=dialog_title)
            return "wait_for_user"
        if "save" in lowered:
            emit_signal("window.unexpected_dialog", "Save dialog detected", window_title=dialog_title)
            return "dismiss"
        emit_signal("window.unexpected_dialog", "Unknown dialog detected", window_title=dialog_title)
        return "log_only"
