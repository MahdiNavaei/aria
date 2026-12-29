"""Windows signal collector — aggregates signals for analysis."""

from __future__ import annotations

from collections import defaultdict
from datetime import UTC, datetime, timedelta
from typing import Any

from aria.observability.windows.signals import SignalCategory, SignalLevel, WindowsSignal


class WindowsSignalCollector:
    """Collect and aggregate Windows signals for analysis."""

    def __init__(self, retention_minutes: int = 60) -> None:
        self._signals: list[WindowsSignal] = []
        self._retention = timedelta(minutes=retention_minutes)
        self._by_trace: dict[str, list[WindowsSignal]] = defaultdict(list)
        self._by_category: dict[SignalCategory, list[WindowsSignal]] = defaultdict(list)

    def add(self, signal: WindowsSignal) -> None:
        self._signals.append(signal)
        if signal.trace_id:
            self._by_trace[signal.trace_id].append(signal)
        self._by_category[signal.category].append(signal)
        self._cleanup()

    def _cleanup(self) -> None:
        cutoff = datetime.now(UTC) - self._retention
        self._signals = [s for s in self._signals if s.timestamp > cutoff]
        for key in list(self._by_trace):
            self._by_trace[key] = [s for s in self._by_trace[key] if s.timestamp > cutoff]
            if not self._by_trace[key]:
                del self._by_trace[key]
        for cat in list(self._by_category):
            self._by_category[cat] = [s for s in self._by_category[cat] if s.timestamp > cutoff]

    # -- queries ------------------------------------------------------------

    def get_for_trace(self, trace_id: str) -> list[WindowsSignal]:
        return list(self._by_trace.get(trace_id, []))

    def get_by_level(self, level: SignalLevel) -> list[WindowsSignal]:
        return [s for s in self._signals if s.level == level]

    def get_errors(self) -> list[WindowsSignal]:
        return self.get_by_level(SignalLevel.ERROR)

    def get_warnings(self) -> list[WindowsSignal]:
        return self.get_by_level(SignalLevel.WARNING)

    def get_summary(self) -> dict[str, Any]:
        by_type: dict[str, int] = defaultdict(int)
        by_level: dict[str, int] = defaultdict(int)
        for signal in self._signals:
            by_type[signal.signal_type] += 1
            by_level[signal.level.value] += 1
        return {
            "total_signals": len(self._signals),
            "unique_traces": len(self._by_trace),
            "by_level": dict(by_level),
            "by_type": dict(by_type),
            "errors": len(self.get_errors()),
            "warnings": len(self.get_warnings()),
        }

    def analyze_trace(self, trace_id: str) -> dict[str, Any]:
        signals = self.get_for_trace(trace_id)
        if not signals:
            return {"trace_id": trace_id, "signals": [], "analysis": "No signals found"}

        by_type: dict[str, list[WindowsSignal]] = defaultdict(list)
        for s in signals:
            by_type[s.signal_type].append(s)

        issues: list[dict[str, Any]] = []
        uiref_failures = by_type.get("uiref.resolution_failed", [])
        if len(uiref_failures) > 2:
            issues.append({
                "type": "repeated_uiref_failure",
                "count": len(uiref_failures),
                "recommendation": "Consider updating UIRef locators or using vision fallback",
            })
        window_nf = by_type.get("window.not_found", [])
        if window_nf:
            issues.append({
                "type": "window_not_found",
                "count": len(window_nf),
                "windows": [s.window_title for s in window_nf],
                "recommendation": "Verify window titles and process names",
            })
        dialogs = by_type.get("window.unexpected_dialog", [])
        if dialogs:
            issues.append({
                "type": "unexpected_dialogs",
                "count": len(dialogs),
                "dialogs": [s.details.get("dialog_title") for s in dialogs],
                "recommendation": "Add dialog handlers or update expected flow",
            })

        return {
            "trace_id": trace_id,
            "signal_count": len(signals),
            "error_count": len([s for s in signals if s.level == SignalLevel.ERROR]),
            "warning_count": len([s for s in signals if s.level == SignalLevel.WARNING]),
            "issues": issues,
            "timeline": [
                {
                    "timestamp": s.timestamp.isoformat(),
                    "type": s.signal_type,
                    "level": s.level.value,
                    "message": s.message,
                }
                for s in sorted(signals, key=lambda x: x.timestamp)
            ],
        }
