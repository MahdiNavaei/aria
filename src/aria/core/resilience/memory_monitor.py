"""Memory monitoring and leak detection."""

from __future__ import annotations

import gc
import tracemalloc
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Callable

from aria.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class MemorySnapshot:
    timestamp: datetime
    current_bytes: int
    peak_bytes: int


class LeakDetector:
    """Detect memory growth using tracemalloc snapshots."""

    def __init__(self, growth_threshold_percent: float = 20.0) -> None:
        self._growth_threshold = growth_threshold_percent
        self._baseline: MemorySnapshot | None = None

    def take_snapshot(self) -> MemorySnapshot:
        if not tracemalloc.is_tracing():
            tracemalloc.start()
        current, peak = tracemalloc.get_traced_memory()
        snapshot = MemorySnapshot(
            timestamp=datetime.now(UTC),
            current_bytes=current,
            peak_bytes=peak,
        )
        if self._baseline is None:
            self._baseline = snapshot
        return snapshot

    def is_leaking(self, snapshot: MemorySnapshot) -> bool:
        if self._baseline is None:
            self._baseline = snapshot
            return False
        baseline = self._baseline.current_bytes
        if baseline == 0:
            return False
        growth = ((snapshot.current_bytes - baseline) / baseline) * 100
        return growth >= self._growth_threshold


class MemoryMonitor:
    """Monitor memory usage and invoke callbacks on pressure."""

    def __init__(self) -> None:
        self._callbacks_warning: list[Callable[[MemorySnapshot], None]] = []
        self._callbacks_critical: list[Callable[[MemorySnapshot], None]] = []
        self._detector = LeakDetector()

    def on_warning(self, callback: Callable[[MemorySnapshot], None]) -> None:
        self._callbacks_warning.append(callback)

    def on_critical(self, callback: Callable[[MemorySnapshot], None]) -> None:
        self._callbacks_critical.append(callback)

    def check(self, warning_threshold_bytes: int, critical_threshold_bytes: int) -> dict[str, Any]:
        snapshot = self._detector.take_snapshot()
        result = {
            "current_bytes": snapshot.current_bytes,
            "peak_bytes": snapshot.peak_bytes,
            "leak_detected": self._detector.is_leaking(snapshot),
        }

        if snapshot.current_bytes >= critical_threshold_bytes:
            gc.collect()
            for cb in self._callbacks_critical:
                cb(snapshot)
            result["status"] = "critical"
            return result

        if snapshot.current_bytes >= warning_threshold_bytes:
            for cb in self._callbacks_warning:
                cb(snapshot)
            result["status"] = "warning"
            return result

        result["status"] = "ok"
        return result
