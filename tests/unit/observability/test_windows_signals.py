"""Tests for Windows observability signals."""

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


# ---------------------------------------------------------------------------
# emit_signal
# ---------------------------------------------------------------------------


def test_emit_signal_basic() -> None:
    sig = emit_signal("uiref.resolution_failed", "test fail", trace_id="t1")
    assert isinstance(sig, WindowsSignal)
    assert sig.signal_type == "uiref.resolution_failed"
    assert sig.level == SignalLevel.WARNING
    assert sig.category == SignalCategory.UIREF
    assert sig.trace_id == "t1"


def test_emit_signal_level_override() -> None:
    sig = emit_signal("window.focus_changed", "focus", level=SignalLevel.ERROR)
    assert sig.level == SignalLevel.ERROR


def test_emit_signal_unknown_category() -> None:
    sig = emit_signal("unknown.thing", "hmm")
    assert sig.category == SignalCategory.AUTOMATION  # fallback


# ---------------------------------------------------------------------------
# Convenience helpers
# ---------------------------------------------------------------------------


def test_signal_uiref_resolution_failed() -> None:
    sig = signal_uiref_resolution_failed("uiref.login", [{"type": "css", "result": "not_found"}])
    assert sig.uiref_id == "uiref.login"
    assert sig.signal_type == "uiref.resolution_failed"


def test_signal_window_not_found() -> None:
    sig = signal_window_not_found(window_title="Notepad")
    assert "Notepad" in sig.message
    assert sig.signal_type == "window.not_found"
    assert sig.level == SignalLevel.ERROR


def test_signal_unexpected_dialog() -> None:
    sig = signal_unexpected_dialog("Save Changes?", dialog_type="confirmation")
    assert sig.signal_type == "window.unexpected_dialog"
    assert sig.details["dialog_type"] == "confirmation"


# ---------------------------------------------------------------------------
# WindowsSignalCollector
# ---------------------------------------------------------------------------


def test_collector_add_and_summary() -> None:
    collector = WindowsSignalCollector(retention_minutes=60)
    collector.add(emit_signal("uiref.resolution_failed", "fail1", trace_id="t1"))
    collector.add(emit_signal("window.not_found", "nf", trace_id="t1"))
    collector.add(emit_signal("window.focus_changed", "fc", trace_id="t2"))

    summary = collector.get_summary()
    assert summary["total_signals"] == 3
    assert summary["unique_traces"] == 2
    assert summary["errors"] >= 1
    assert summary["warnings"] >= 1


def test_collector_get_for_trace() -> None:
    collector = WindowsSignalCollector()
    collector.add(emit_signal("uiref.resolution_failed", "a", trace_id="t1"))
    collector.add(emit_signal("window.not_found", "b", trace_id="t2"))
    assert len(collector.get_for_trace("t1")) == 1
    assert len(collector.get_for_trace("t2")) == 1
    assert len(collector.get_for_trace("t3")) == 0


def test_collector_analyze_trace() -> None:
    collector = WindowsSignalCollector()
    for _ in range(3):
        collector.add(emit_signal("uiref.resolution_failed", "fail", trace_id="t1", uiref_id="btn"))
    collector.add(emit_signal("window.not_found", "nf", trace_id="t1", window_title="Chrome"))

    analysis = collector.analyze_trace("t1")
    assert analysis["signal_count"] == 4
    assert len(analysis["issues"]) >= 2  # repeated_uiref_failure + window_not_found
