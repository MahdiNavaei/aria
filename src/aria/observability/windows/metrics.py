"""Prometheus metrics for Windows observability (optional dependency)."""

from __future__ import annotations

from aria.utils.logging import get_logger

logger = get_logger(__name__)

try:
    from prometheus_client import Counter, Gauge, Histogram  # type: ignore[import-untyped]

    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False

# ---------------------------------------------------------------------------
# Metric objects (only when prometheus_client is installed)
# ---------------------------------------------------------------------------

if PROMETHEUS_AVAILABLE:
    UIREF_RESOLUTION_TOTAL = Counter(
        "aria_uiref_resolution_total",
        "UIRef resolution attempts",
        ["status", "locator_type"],
    )
    UIREF_RESOLUTION_DURATION = Histogram(
        "aria_uiref_resolution_seconds",
        "UIRef resolution duration",
        ["locator_type"],
        buckets=[0.1, 0.25, 0.5, 1, 2, 5],
    )
    LOCATOR_CONFIDENCE = Histogram(
        "aria_locator_confidence",
        "Locator confidence score distribution",
        ["locator_type"],
        buckets=[0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0],
    )
    UIREF_FALLBACK_TOTAL = Counter(
        "aria_uiref_fallback_total",
        "UIRef fallbacks to vision",
        ["from_type"],
    )
    WINDOW_FOCUS_CHANGES = Counter(
        "aria_window_focus_changes_total",
        "Window focus changes during tasks",
    )
    WINDOW_NOT_FOUND = Counter(
        "aria_window_not_found_total",
        "Window not found errors",
        ["search_method"],
    )
    UNEXPECTED_DIALOGS = Counter(
        "aria_unexpected_dialogs_total",
        "Unexpected dialogs encountered",
        ["dialog_type"],
    )
    ACTIVE_MONITORS = Gauge("aria_active_monitors", "Number of active monitors")
    DPI_SCALING = Gauge("aria_dpi_scaling_percent", "Current DPI scaling percentage")


# ---------------------------------------------------------------------------
# Safe helper functions
# ---------------------------------------------------------------------------


def record_uiref_resolution(
    success: bool,
    locator_type: str,
    duration_seconds: float,
    confidence: float | None = None,
) -> None:
    if not PROMETHEUS_AVAILABLE:
        return
    status = "success" if success else "failed"
    UIREF_RESOLUTION_TOTAL.labels(status=status, locator_type=locator_type).inc()
    UIREF_RESOLUTION_DURATION.labels(locator_type=locator_type).observe(duration_seconds)
    if confidence is not None:
        LOCATOR_CONFIDENCE.labels(locator_type=locator_type).observe(confidence)


def record_window_not_found(search_method: str) -> None:
    if not PROMETHEUS_AVAILABLE:
        return
    WINDOW_NOT_FOUND.labels(search_method=search_method).inc()


def record_unexpected_dialog(dialog_type: str) -> None:
    if not PROMETHEUS_AVAILABLE:
        return
    UNEXPECTED_DIALOGS.labels(dialog_type=dialog_type).inc()
