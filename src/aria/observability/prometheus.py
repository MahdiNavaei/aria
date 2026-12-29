"""Prometheus metrics for ARIA.

All metrics are lazily defined so the module can be imported even when
``prometheus_client`` is not installed.  If the library is absent every
helper is a harmless no-op.
"""

from __future__ import annotations

from typing import Any

from aria.utils.logging import get_logger

logger = get_logger(__name__)

try:
    from prometheus_client import (  # type: ignore[import-untyped]
        CONTENT_TYPE_LATEST,
        REGISTRY,
        CollectorRegistry,
        Counter,
        Gauge,
        Histogram,
        Info,
        generate_latest,
        multiprocess,
    )

    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False

# ---------------------------------------------------------------------------
# Metric definitions (only when prometheus_client is installed)
# ---------------------------------------------------------------------------

if PROMETHEUS_AVAILABLE:
    TASKS_TOTAL = Counter(
        "aria_tasks_total",
        "Total number of tasks",
        ["domain", "status"],
    )
    TASKS_DURATION = Histogram(
        "aria_task_duration_seconds",
        "Task execution duration",
        ["domain"],
        buckets=[1, 5, 10, 30, 60, 120, 300, 600, 1800],
    )
    TASKS_IN_PROGRESS = Gauge(
        "aria_tasks_in_progress",
        "Tasks currently in progress",
        ["domain"],
    )
    STEPS_TOTAL = Counter(
        "aria_steps_total",
        "Total steps executed",
        ["capability", "status"],
    )
    STEP_DURATION = Histogram(
        "aria_step_duration_seconds",
        "Step execution duration",
        ["capability"],
        buckets=[0.1, 0.25, 0.5, 1, 2.5, 5, 10, 30],
    )
    MODEL_INFERENCE_DURATION = Histogram(
        "aria_model_inference_seconds",
        "Model inference duration",
        ["model", "role"],
        buckets=[0.1, 0.5, 1, 2, 5, 10, 30, 60],
    )
    MODEL_TOKENS_USED = Counter(
        "aria_model_tokens_total",
        "Total tokens used",
        ["model", "type"],
    )
    SAFETY_BLOCKS_TOTAL = Counter(
        "aria_safety_blocks_total",
        "Actions blocked by safety",
        ["reason"],
    )
    SAFETY_HITL_REQUESTS = Counter(
        "aria_safety_hitl_requests_total",
        "HITL requests triggered by safety",
        ["reason"],
    )
    ERRORS_TOTAL = Counter(
        "aria_errors_total",
        "Total errors",
        ["error_type", "recoverable"],
    )
    WARMUP_RUNS_TOTAL = Counter("aria_warmup_runs_total", "Total warmup runs")
    WARMUP_FAILURES_TOTAL = Counter("aria_warmup_failures_total", "Total warmup check failures")
    WARMUP_DURATION_MS = Histogram(
        "aria_warmup_duration_ms",
        "Warmup run duration in milliseconds",
        buckets=[10, 50, 100, 250, 500, 1000, 2500, 5000],
    )
    ACTIVE_SESSIONS = Gauge("aria_active_sessions", "Active sessions")
    VRAM_USAGE_BYTES = Gauge("aria_vram_usage_bytes", "GPU VRAM usage in bytes")
    ARIA_INFO = Info("aria", "ARIA application info")


# ---------------------------------------------------------------------------
# Helper functions (safe no-ops when prometheus_client is absent)
# ---------------------------------------------------------------------------


def setup_info() -> None:
    """Populate the ``aria_info`` metric."""
    if not PROMETHEUS_AVAILABLE:
        return
    from aria import __version__

    ARIA_INFO.info({"version": __version__})


def generate_metrics() -> tuple[bytes, str]:
    """Return ``(body, content_type)`` for the ``/metrics`` endpoint."""
    if not PROMETHEUS_AVAILABLE:
        return b"# prometheus_client not installed\n", "text/plain"
    import os

    if os.environ.get("PROMETHEUS_MULTIPROC_DIR"):
        registry = CollectorRegistry()
        multiprocess.MultiProcessCollector(registry)
        return generate_latest(registry), CONTENT_TYPE_LATEST
    return generate_latest(REGISTRY), CONTENT_TYPE_LATEST


def record_task_started(domain: str) -> None:
    if not PROMETHEUS_AVAILABLE:
        return
    TASKS_TOTAL.labels(domain=domain, status="started").inc()
    TASKS_IN_PROGRESS.labels(domain=domain).inc()


def record_task_completed(domain: str, duration_seconds: float, success: bool) -> None:
    if not PROMETHEUS_AVAILABLE:
        return
    status = "success" if success else "failed"
    TASKS_TOTAL.labels(domain=domain, status=status).inc()
    TASKS_DURATION.labels(domain=domain).observe(duration_seconds)
    TASKS_IN_PROGRESS.labels(domain=domain).dec()


def record_step_executed(capability: str, duration_seconds: float, success: bool) -> None:
    if not PROMETHEUS_AVAILABLE:
        return
    status = "success" if success else "failed"
    STEPS_TOTAL.labels(capability=capability, status=status).inc()
    STEP_DURATION.labels(capability=capability).observe(duration_seconds)


def record_model_inference(
    model: str,
    role: str,
    duration_seconds: float,
    input_tokens: int,
    output_tokens: int,
) -> None:
    if not PROMETHEUS_AVAILABLE:
        return
    MODEL_INFERENCE_DURATION.labels(model=model, role=role).observe(duration_seconds)
    MODEL_TOKENS_USED.labels(model=model, type="input").inc(input_tokens)
    MODEL_TOKENS_USED.labels(model=model, type="output").inc(output_tokens)


def record_safety_block(reason: str) -> None:
    if not PROMETHEUS_AVAILABLE:
        return
    SAFETY_BLOCKS_TOTAL.labels(reason=reason).inc()


def record_safety_hitl(reason: str) -> None:
    if not PROMETHEUS_AVAILABLE:
        return
    SAFETY_HITL_REQUESTS.labels(reason=reason).inc()


def record_error(error_type: str, recoverable: bool) -> None:
    if not PROMETHEUS_AVAILABLE:
        return
    ERRORS_TOTAL.labels(error_type=error_type, recoverable=str(recoverable).lower()).inc()


def update_active_sessions(count: int) -> None:
    if not PROMETHEUS_AVAILABLE:
        return
    ACTIVE_SESSIONS.set(count)


def update_vram_usage(bytes_used: int) -> None:
    if not PROMETHEUS_AVAILABLE:
        return
    VRAM_USAGE_BYTES.set(bytes_used)
