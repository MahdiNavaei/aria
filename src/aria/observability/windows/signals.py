"""Windows observability signal definitions and emission."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class SignalLevel(str, Enum):
    """Signal severity levels."""

    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


class SignalCategory(str, Enum):
    """Signal categories."""

    UIREF = "uiref"
    WINDOW = "window"
    DESKTOP = "desktop"
    AUTOMATION = "automation"


class WindowsSignal(BaseModel):
    """A single Windows-specific observability signal."""

    signal_id: str = Field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))

    category: SignalCategory
    signal_type: str
    level: SignalLevel

    trace_id: str | None = None
    session_id: str | None = None
    step_id: str | None = None

    message: str
    details: dict[str, Any] = Field(default_factory=dict)

    window_title: str | None = None
    process_name: str | None = None
    uiref_id: str | None = None


# ---------------------------------------------------------------------------
# Default levels per signal type
# ---------------------------------------------------------------------------

SIGNAL_DEFINITIONS: dict[str, SignalLevel] = {
    # UIRef
    "uiref.resolution_success": SignalLevel.DEBUG,
    "uiref.resolution_failed": SignalLevel.WARNING,
    "uiref.locator_confidence_low": SignalLevel.WARNING,
    "uiref.fallback_to_vision": SignalLevel.INFO,
    "uiref.confidence_decay": SignalLevel.INFO,
    "uiref.all_locators_stale": SignalLevel.WARNING,
    # Window
    "window.focus_changed": SignalLevel.INFO,
    "window.not_found": SignalLevel.ERROR,
    "window.unexpected_dialog": SignalLevel.WARNING,
    "window.z_order_issue": SignalLevel.WARNING,
    "window.minimized": SignalLevel.INFO,
    "window.closed_unexpectedly": SignalLevel.ERROR,
    # Desktop
    "desktop.resolution_changed": SignalLevel.INFO,
    "desktop.multi_monitor": SignalLevel.INFO,
    "desktop.dpi_scaling_issue": SignalLevel.WARNING,
    "desktop.screen_locked": SignalLevel.ERROR,
    # Automation
    "automation.element_not_interactable": SignalLevel.WARNING,
    "automation.click_intercepted": SignalLevel.WARNING,
    "automation.type_failed": SignalLevel.WARNING,
    "automation.timeout": SignalLevel.WARNING,
}


# ---------------------------------------------------------------------------
# Core emit function
# ---------------------------------------------------------------------------


def emit_signal(
    signal_type: str,
    message: str,
    *,
    details: dict[str, Any] | None = None,
    trace_id: str | None = None,
    session_id: str | None = None,
    step_id: str | None = None,
    window_title: str | None = None,
    process_name: str | None = None,
    uiref_id: str | None = None,
    level: SignalLevel | None = None,
) -> WindowsSignal:
    """Create and log a Windows observability signal (sync)."""
    category_str = signal_type.split(".")[0] if "." in signal_type else "automation"
    try:
        category = SignalCategory(category_str)
    except ValueError:
        category = SignalCategory.AUTOMATION

    if level is None:
        level = SIGNAL_DEFINITIONS.get(signal_type, SignalLevel.INFO)

    signal = WindowsSignal(
        category=category,
        signal_type=signal_type,
        level=level,
        message=message,
        details=details or {},
        trace_id=trace_id,
        session_id=session_id,
        step_id=step_id,
        window_title=window_title,
        process_name=process_name,
        uiref_id=uiref_id,
    )

    log_fn = getattr(logger, level.value, logger.info)
    log_fn(
        message,
        signal_type=signal_type,
        trace_id=trace_id,
        window=window_title,
        uiref_id=uiref_id,
    )

    return signal


# ---------------------------------------------------------------------------
# Convenience helpers
# ---------------------------------------------------------------------------


def signal_uiref_resolution_failed(
    uiref_id: str,
    attempted_locators: list[dict[str, Any]],
    *,
    trace_id: str | None = None,
    step_id: str | None = None,
) -> WindowsSignal:
    return emit_signal(
        "uiref.resolution_failed",
        f"Failed to resolve UIRef {uiref_id}",
        details={"uiref_id": uiref_id, "attempted_locators": attempted_locators},
        trace_id=trace_id,
        step_id=step_id,
        uiref_id=uiref_id,
    )


def signal_window_not_found(
    window_title: str | None = None,
    process_name: str | None = None,
    *,
    trace_id: str | None = None,
) -> WindowsSignal:
    identifier = window_title or process_name or "unknown"
    return emit_signal(
        "window.not_found",
        f"Window not found: {identifier}",
        details={"search_title": window_title, "search_process": process_name},
        trace_id=trace_id,
        window_title=window_title,
        process_name=process_name,
    )


def signal_unexpected_dialog(
    dialog_title: str,
    dialog_type: str = "unknown",
    *,
    trace_id: str | None = None,
    step_id: str | None = None,
) -> WindowsSignal:
    return emit_signal(
        "window.unexpected_dialog",
        f"Unexpected dialog appeared: {dialog_title}",
        details={"dialog_title": dialog_title, "dialog_type": dialog_type},
        trace_id=trace_id,
        step_id=step_id,
        window_title=dialog_title,
    )
