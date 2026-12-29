"""Windows-specific observability for ARIA."""

from __future__ import annotations

from aria.observability.windows.collector import WindowsSignalCollector
from aria.observability.windows.signals import (
    SignalCategory,
    SignalLevel,
    WindowsSignal,
    emit_signal,
    signal_uiref_resolution_failed,
    signal_unexpected_dialog,
    signal_window_not_found,
)

__all__ = [
    "SignalCategory",
    "SignalLevel",
    "WindowsSignal",
    "WindowsSignalCollector",
    "emit_signal",
    "signal_uiref_resolution_failed",
    "signal_unexpected_dialog",
    "signal_window_not_found",
]
