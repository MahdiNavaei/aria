---
title: "Phase 13: Observability + Latency Budget + Windows Signals"
version: v2
date: "2026-02-05"
status: pending
priority: high
depends_on: ["phase-12"]
enables: ["phase-14", "phase-32"]
---

# فاز ۱۳: Observability + Latency Budget + Windows Signals

## 🎯 هدف فاز

تکمیل **Observability** و اضافه کردن **دو مفهوم کلیدی جدید**:

### ۱. Observability پایه
- **Prometheus Metrics Endpoint** (`/metrics`) با فرمت استاندارد
- **Correlation ID Middleware** برای tracking درخواست‌ها
- **OpenTelemetry FastAPI Instrumentation**
- **Startup Configuration** برای logging و tracing
- **Health Check Enhancement**

### ۲. 🆕 Latency Budget Dashboard
- **تعریف بودجه زمانی** برای هر عملیات (مثلاً: Eye ≤ 2s، Hand ≤ 500ms)
- **مانیتورینگ لحظه‌ای** مصرف بودجه
- **هشدار خودکار** وقتی مصرف بودجه به حد بحرانی می‌رسد
- **Decision point**: آیا ادامه دهیم یا به HITL برویم؟

### ۳. 🆕 Windows-Specific Observability
- **سیگنال‌های UIRef**: Resolution success/failure، locator confidence
- **سیگنال‌های Window**: Focus changes، window not found، z-order issues
- **سیگنال‌های Desktop**: Screen changes، multi-monitor، DPI scaling

> ⚠️ **وضعیت فعلی:** Logging و Tracing setup شده‌اند اما integration کامل نیست. هیچ سیگنال Windows-specific نداریم.

## 📋 پیش‌نیازها و Setup

### پکیج‌های Python مورد نیاز

```bash
# Prometheus
pip install prometheus-client>=0.19.0
pip install prometheus-fastapi-instrumentator>=6.1.0

# OpenTelemetry instrumentation
pip install opentelemetry-instrumentation-fastapi>=0.43b0
pip install opentelemetry-instrumentation-httpx>=0.43b0
pip install opentelemetry-instrumentation-redis>=0.43b0

# Async support
pip install opentelemetry-instrumentation-aiohttp-client>=0.43b0
```

### فایل‌های config مورد نیاز

```yaml
# config/observability.yaml
observability:
  # Logging
  logging:
    level: info
    format: json  # json یا console
    include_trace_id: true
    include_session_id: true
    redact_pii: true
    
  # Metrics
  metrics:
    enabled: true
    endpoint: /metrics
    include_default_metrics: true
    buckets:
      latency: [0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0]
    
  # Tracing
  tracing:
    enabled: true
    exporter: otlp  # otlp, jaeger, console
    endpoint: http://localhost:4317
    sample_rate: 1.0  # 0.0 to 1.0
    
  # Health checks
  health:
    check_ollama: true
    check_redis: true
    check_kafka: true
    check_disk: true
    disk_threshold_percent: 90
```

### Environment Variables

```bash
# اضافه کنید به .env

# Observability
OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317
OTEL_SERVICE_NAME=aria
OTEL_TRACES_SAMPLER=parentbased_always_on

# Prometheus
PROMETHEUS_MULTIPROC_DIR=/tmp/prometheus_multiproc

# Logging
LOG_LEVEL=info
LOG_FORMAT=json
```

### فایل‌هایی که تغییر می‌کنند

```
WorkFinder/
├── src/aria/
│   ├── api/
│   │   ├── main.py             # + startup events, middleware
│   │   ├── middleware/         # ← جدید
│   │   │   ├── __init__.py
│   │   │   ├── correlation.py  # Correlation ID middleware
│   │   │   └── metrics.py      # Metrics middleware
│   │   └── routes/
│   │       └── metrics.py      # ← جدید (Prometheus endpoint)
│   └── utils/
│       ├── logging.py          # به‌روزرسانی
│       └── tracing.py          # به‌روزرسانی
├── config/
│   └── observability.yaml      # ← جدید
└── .env
```

## 🔗 پروژه‌های مرجع این فاز

| پروژه | نوع | کاربرد |
|-------|-----|--------|
| **prometheus-client** | 📥 pip install | Prometheus metrics library |
| **prometheus-fastapi-instrumentator** | 📥 pip install | Auto-instrument FastAPI |
| **OpenTelemetry** | 📥 pip install | Distributed tracing |

---

## گام ۱: Prometheus Metrics Endpoint

### توضیح
اضافه کردن endpoint `/metrics` با فرمت Prometheus.

### کارها
1. ایجاد custom metrics
2. Endpoint برای scrape
3. Auto-instrumentation

### پرامپت Codex

```
Create Prometheus metrics endpoint in src/aria/api/routes/metrics.py:

Reference: Docs/observability.md and prometheus-fastapi-instrumentator docs

```python
"""
Prometheus Metrics for ARIA API.

Exposes /metrics endpoint for Prometheus scraping.
"""

from fastapi import APIRouter, Response
from prometheus_client import (
    Counter,
    Histogram,
    Gauge,
    Info,
    generate_latest,
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    multiprocess,
    REGISTRY,
)
from prometheus_client.core import GaugeMetricFamily
import os

from aria.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter()

# Custom metrics

# Task metrics
TASKS_TOTAL = Counter(
    "aria_tasks_total",
    "Total number of tasks",
    ["domain", "status"]
)

TASKS_DURATION = Histogram(
    "aria_task_duration_seconds",
    "Task execution duration",
    ["domain"],
    buckets=[1, 5, 10, 30, 60, 120, 300, 600, 1800]
)

TASKS_IN_PROGRESS = Gauge(
    "aria_tasks_in_progress",
    "Number of tasks currently in progress",
    ["domain"]
)

# Step metrics
STEPS_TOTAL = Counter(
    "aria_steps_total",
    "Total number of steps executed",
    ["capability", "status"]
)

STEP_DURATION = Histogram(
    "aria_step_duration_seconds",
    "Step execution duration",
    ["capability"],
    buckets=[0.1, 0.25, 0.5, 1, 2.5, 5, 10, 30]
)

# Model metrics
MODEL_INFERENCE_DURATION = Histogram(
    "aria_model_inference_seconds",
    "Model inference duration",
    ["model", "role"],
    buckets=[0.1, 0.5, 1, 2, 5, 10, 30, 60]
)

MODEL_TOKENS_USED = Counter(
    "aria_model_tokens_total",
    "Total tokens used",
    ["model", "type"]  # type: input, output
)

MODELS_LOADED = Gauge(
    "aria_models_loaded",
    "Number of models currently loaded"
)

# Safety metrics
SAFETY_BLOCKS_TOTAL = Counter(
    "aria_safety_blocks_total",
    "Total actions blocked by safety",
    ["reason"]
)

SAFETY_HITL_REQUESTS = Counter(
    "aria_safety_hitl_requests_total",
    "Total HITL requests triggered by safety",
    ["reason"]
)

# Error metrics
ERRORS_TOTAL = Counter(
    "aria_errors_total",
    "Total errors",
    ["error_type", "recoverable"]
)

# Session metrics
ACTIVE_SESSIONS = Gauge(
    "aria_active_sessions",
    "Number of active sessions"
)

# Resource metrics
VRAM_USAGE_BYTES = Gauge(
    "aria_vram_usage_bytes",
    "GPU VRAM usage in bytes"
)

# Info metric
ARIA_INFO = Info(
    "aria",
    "ARIA application info"
)


def setup_info():
    """Setup info metric with version info."""
    from aria import __version__
    
    ARIA_INFO.info({
        "version": __version__,
        "python_version": "3.11",
    })


@router.get("/metrics")
async def metrics() -> Response:
    """
    Prometheus metrics endpoint.
    
    Returns metrics in Prometheus exposition format.
    """
    # Check for multiprocess mode
    if "prometheus_multiproc_dir" in os.environ or os.environ.get("PROMETHEUS_MULTIPROC_DIR"):
        registry = CollectorRegistry()
        multiprocess.MultiProcessCollector(registry)
        metrics_output = generate_latest(registry)
    else:
        metrics_output = generate_latest(REGISTRY)
    
    return Response(
        content=metrics_output,
        media_type=CONTENT_TYPE_LATEST
    )


# Helper functions to record metrics

def record_task_started(domain: str) -> None:
    """Record task started."""
    TASKS_TOTAL.labels(domain=domain, status="started").inc()
    TASKS_IN_PROGRESS.labels(domain=domain).inc()


def record_task_completed(domain: str, duration_seconds: float, success: bool) -> None:
    """Record task completed."""
    status = "success" if success else "failed"
    TASKS_TOTAL.labels(domain=domain, status=status).inc()
    TASKS_DURATION.labels(domain=domain).observe(duration_seconds)
    TASKS_IN_PROGRESS.labels(domain=domain).dec()


def record_step_executed(capability: str, duration_seconds: float, success: bool) -> None:
    """Record step execution."""
    status = "success" if success else "failed"
    STEPS_TOTAL.labels(capability=capability, status=status).inc()
    STEP_DURATION.labels(capability=capability).observe(duration_seconds)


def record_model_inference(
    model: str,
    role: str,
    duration_seconds: float,
    input_tokens: int,
    output_tokens: int
) -> None:
    """Record model inference."""
    MODEL_INFERENCE_DURATION.labels(model=model, role=role).observe(duration_seconds)
    MODEL_TOKENS_USED.labels(model=model, type="input").inc(input_tokens)
    MODEL_TOKENS_USED.labels(model=model, type="output").inc(output_tokens)


def record_safety_block(reason: str) -> None:
    """Record safety block."""
    SAFETY_BLOCKS_TOTAL.labels(reason=reason).inc()


def record_safety_hitl(reason: str) -> None:
    """Record safety HITL request."""
    SAFETY_HITL_REQUESTS.labels(reason=reason).inc()


def record_error(error_type: str, recoverable: bool) -> None:
    """Record error."""
    ERRORS_TOTAL.labels(
        error_type=error_type,
        recoverable=str(recoverable).lower()
    ).inc()


def update_active_sessions(count: int) -> None:
    """Update active sessions gauge."""
    ACTIVE_SESSIONS.set(count)


def update_vram_usage(bytes_used: int) -> None:
    """Update VRAM usage gauge."""
    VRAM_USAGE_BYTES.set(bytes_used)


def update_models_loaded(count: int) -> None:
    """Update models loaded gauge."""
    MODELS_LOADED.set(count)
```

Also create the __init__.py for metrics:
```python
# src/aria/api/routes/metrics.py __init__.py
from .metrics import router as metrics_router
from .metrics import (
    record_task_started,
    record_task_completed,
    record_step_executed,
    record_model_inference,
    record_safety_block,
    record_safety_hitl,
    record_error,
    update_active_sessions,
)

__all__ = [
    "metrics_router",
    "record_task_started",
    "record_task_completed",
    "record_step_executed",
    "record_model_inference",
    "record_safety_block",
    "record_safety_hitl",
    "record_error",
    "update_active_sessions",
]
```
```

---

## گام ۲: Correlation ID Middleware

### توضیح
Middleware برای tracking درخواست‌ها با correlation ID.

### کارها
1. Extract/Generate correlation ID
2. Propagate to context
3. Add to responses

### پرامپت Codex

```
Create Correlation ID Middleware in src/aria/api/middleware/correlation.py:

Reference: Docs/observability.md

```python
"""
Correlation ID Middleware for ARIA API.

Extracts or generates correlation IDs for request tracing.
Propagates IDs through the request context.
"""

import uuid
from contextvars import ContextVar
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from aria.utils.logging import get_logger

logger = get_logger(__name__)

# Context variables for correlation
trace_id_var: ContextVar[str] = ContextVar("trace_id", default="")
session_id_var: ContextVar[str] = ContextVar("session_id", default="")
request_id_var: ContextVar[str] = ContextVar("request_id", default="")


class CorrelationMiddleware(BaseHTTPMiddleware):
    """
    Middleware to handle correlation IDs.
    
    Headers:
    - X-Trace-ID: Trace ID for distributed tracing
    - X-Session-ID: Session ID for user session
    - X-Request-ID: Unique request ID
    """
    
    TRACE_ID_HEADER = "X-Trace-ID"
    SESSION_ID_HEADER = "X-Session-ID"
    REQUEST_ID_HEADER = "X-Request-ID"
    
    async def dispatch(
        self,
        request: Request,
        call_next: Callable
    ) -> Response:
        # Extract or generate IDs
        trace_id = request.headers.get(self.TRACE_ID_HEADER) or str(uuid.uuid4())
        session_id = request.headers.get(self.SESSION_ID_HEADER) or ""
        request_id = request.headers.get(self.REQUEST_ID_HEADER) or str(uuid.uuid4())
        
        # Set context variables
        trace_id_token = trace_id_var.set(trace_id)
        session_id_token = session_id_var.set(session_id)
        request_id_token = request_id_var.set(request_id)
        
        # Store in request state for access in routes
        request.state.trace_id = trace_id
        request.state.session_id = session_id
        request.state.request_id = request_id
        
        try:
            # Log request with correlation IDs
            logger.info(
                "Request started",
                method=request.method,
                path=request.url.path,
                trace_id=trace_id,
                session_id=session_id,
                request_id=request_id
            )
            
            # Process request
            response = await call_next(request)
            
            # Add correlation headers to response
            response.headers[self.TRACE_ID_HEADER] = trace_id
            response.headers[self.REQUEST_ID_HEADER] = request_id
            if session_id:
                response.headers[self.SESSION_ID_HEADER] = session_id
            
            # Log response
            logger.info(
                "Request completed",
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                trace_id=trace_id
            )
            
            return response
            
        finally:
            # Reset context variables
            trace_id_var.reset(trace_id_token)
            session_id_var.reset(session_id_token)
            request_id_var.reset(request_id_token)


def get_trace_id() -> str:
    """Get current trace ID from context."""
    return trace_id_var.get()


def get_session_id() -> str:
    """Get current session ID from context."""
    return session_id_var.get()


def get_request_id() -> str:
    """Get current request ID from context."""
    return request_id_var.get()


def get_correlation_ids() -> dict[str, str]:
    """Get all correlation IDs as dict."""
    return {
        "trace_id": trace_id_var.get(),
        "session_id": session_id_var.get(),
        "request_id": request_id_var.get(),
    }
```

Also create __init__.py:
```python
# src/aria/api/middleware/__init__.py
from .correlation import (
    CorrelationMiddleware,
    get_trace_id,
    get_session_id,
    get_request_id,
    get_correlation_ids,
    trace_id_var,
    session_id_var,
)

__all__ = [
    "CorrelationMiddleware",
    "get_trace_id",
    "get_session_id",
    "get_request_id",
    "get_correlation_ids",
    "trace_id_var",
    "session_id_var",
]
```
```

---

## گام ۳: OpenTelemetry Instrumentation

### توضیح
یکپارچه‌سازی کامل OpenTelemetry با FastAPI.

### کارها
1. Auto-instrument FastAPI
2. Custom spans
3. Context propagation

### پرامپت Codex

```
Update src/aria/utils/tracing.py for complete OpenTelemetry integration:

Reference: opentelemetry-instrumentation-fastapi documentation

```python
"""
OpenTelemetry Tracing for ARIA.

Provides distributed tracing with automatic FastAPI instrumentation.
"""

import os
from typing import Any, Callable
from functools import wraps
from contextlib import contextmanager

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    ConsoleSpanExporter,
)
from opentelemetry.sdk.resources import Resource, SERVICE_NAME, SERVICE_VERSION
from opentelemetry.trace import Status, StatusCode, Span
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator

from aria.utils.logging import get_logger

logger = get_logger(__name__)

# Global tracer
_tracer: trace.Tracer | None = None
_initialized = False


def configure_tracing(
    service_name: str = "aria",
    service_version: str = "0.1.0",
    environment: str = "development",
    exporter: str = "console"  # console, otlp, jaeger
) -> None:
    """
    Configure OpenTelemetry tracing.
    
    Args:
        service_name: Name of the service
        service_version: Version of the service
        environment: Environment (development, production)
        exporter: Exporter type (console, otlp, jaeger)
    """
    global _tracer, _initialized
    
    if _initialized:
        logger.debug("Tracing already initialized")
        return
    
    # Create resource
    resource = Resource.create({
        SERVICE_NAME: service_name,
        SERVICE_VERSION: service_version,
        "deployment.environment": environment,
    })
    
    # Create tracer provider
    provider = TracerProvider(resource=resource)
    
    # Add exporter
    if exporter == "otlp":
        try:
            from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
            
            endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317")
            otlp_exporter = OTLPSpanExporter(endpoint=endpoint)
            provider.add_span_processor(BatchSpanProcessor(otlp_exporter))
            logger.info(f"OTLP exporter configured: {endpoint}")
            
        except ImportError:
            logger.warning("OTLP exporter not available, falling back to console")
            provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))
    
    elif exporter == "jaeger":
        try:
            from opentelemetry.exporter.jaeger.thrift import JaegerExporter
            
            jaeger_exporter = JaegerExporter(
                agent_host_name=os.getenv("JAEGER_AGENT_HOST", "localhost"),
                agent_port=int(os.getenv("JAEGER_AGENT_PORT", "6831")),
            )
            provider.add_span_processor(BatchSpanProcessor(jaeger_exporter))
            logger.info("Jaeger exporter configured")
            
        except ImportError:
            logger.warning("Jaeger exporter not available, falling back to console")
            provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))
    
    else:
        # Console exporter (default)
        provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))
        logger.info("Console exporter configured")
    
    # Set global provider
    trace.set_tracer_provider(provider)
    
    # Create tracer
    _tracer = trace.get_tracer(service_name, service_version)
    _initialized = True
    
    logger.info(
        "Tracing configured",
        service=service_name,
        version=service_version,
        exporter=exporter
    )


def instrument_fastapi(app) -> None:
    """
    Instrument FastAPI application with OpenTelemetry.
    
    Args:
        app: FastAPI application instance
    """
    try:
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
        
        FastAPIInstrumentor.instrument_app(
            app,
            excluded_urls="/health,/metrics"
        )
        logger.info("FastAPI instrumented with OpenTelemetry")
        
    except ImportError:
        logger.warning("FastAPI instrumentation not available")


def instrument_httpx() -> None:
    """Instrument httpx for outgoing HTTP tracing."""
    try:
        from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
        
        HTTPXClientInstrumentor().instrument()
        logger.info("HTTPX instrumented with OpenTelemetry")
        
    except ImportError:
        logger.warning("HTTPX instrumentation not available")


def instrument_redis() -> None:
    """Instrument Redis for tracing."""
    try:
        from opentelemetry.instrumentation.redis import RedisInstrumentor
        
        RedisInstrumentor().instrument()
        logger.info("Redis instrumented with OpenTelemetry")
        
    except ImportError:
        logger.warning("Redis instrumentation not available")


def get_tracer(name: str = __name__) -> trace.Tracer:
    """Get a tracer instance."""
    global _tracer
    
    if _tracer is None:
        configure_tracing()
    
    return trace.get_tracer(name)


@contextmanager
def create_span(
    name: str,
    attributes: dict[str, Any] | None = None,
    kind: trace.SpanKind = trace.SpanKind.INTERNAL
):
    """
    Context manager for creating spans.
    
    Usage:
        with create_span("my_operation", {"key": "value"}) as span:
            # do work
            span.set_attribute("result", "success")
    """
    tracer = get_tracer()
    
    with tracer.start_as_current_span(name, kind=kind) as span:
        if attributes:
            for key, value in attributes.items():
                span.set_attribute(key, value)
        
        try:
            yield span
        except Exception as e:
            span.set_status(Status(StatusCode.ERROR, str(e)))
            span.record_exception(e)
            raise


def traced(
    name: str | None = None,
    attributes: dict[str, Any] | None = None
) -> Callable:
    """
    Decorator to trace a function.
    
    Usage:
        @traced("my_function", {"important": True})
        async def my_function():
            pass
    """
    def decorator(func: Callable) -> Callable:
        span_name = name or func.__name__
        
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            with create_span(span_name, attributes) as span:
                result = await func(*args, **kwargs)
                return result
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            with create_span(span_name, attributes) as span:
                result = func(*args, **kwargs)
                return result
        
        # Return appropriate wrapper
        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper
    
    return decorator


def get_current_span() -> Span | None:
    """Get the current active span."""
    return trace.get_current_span()


def get_current_trace_id() -> str | None:
    """Get the current trace ID."""
    span = trace.get_current_span()
    if span and span.is_recording():
        return format(span.get_span_context().trace_id, "032x")
    return None


def inject_trace_context(headers: dict) -> dict:
    """Inject trace context into headers for propagation."""
    propagator = TraceContextTextMapPropagator()
    propagator.inject(headers)
    return headers


def extract_trace_context(headers: dict):
    """Extract trace context from headers."""
    propagator = TraceContextTextMapPropagator()
    return propagator.extract(headers)
```
```

---

## گام ۴: به‌روزرسانی API Main با Startup Events

### توضیح
اضافه کردن startup events برای initialize کردن logging و tracing.

### کارها
1. Startup event handler
2. Middleware registration
3. Router mounting

### پرامپت Codex

```
Update src/aria/api/main.py with complete observability setup:

```python
"""
ARIA API - FastAPI Application.

Main entry point for the ARIA REST API.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from aria.config import get_settings
from aria.utils.logging import configure_logging, get_logger
from aria.utils.tracing import (
    configure_tracing,
    instrument_fastapi,
    instrument_httpx,
    instrument_redis,
)
from aria.api.middleware import CorrelationMiddleware
from aria.api.routes import health, tasks, profiles, jobs, analytics
from aria.api.routes.metrics import router as metrics_router, setup_info

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan handler.
    
    Handles startup and shutdown events.
    """
    # ===== STARTUP =====
    settings = get_settings()
    
    # Configure logging
    configure_logging(
        env=settings.app.environment,
        log_level=settings.observability.logging.level,
        json_format=settings.observability.logging.format == "json"
    )
    logger.info("Logging configured")
    
    # Configure tracing
    if settings.observability.tracing.enabled:
        configure_tracing(
            service_name="aria",
            service_version="0.1.0",
            environment=settings.app.environment,
            exporter=settings.observability.tracing.exporter
        )
        
        # Instrument libraries
        instrument_httpx()
        instrument_redis()
        logger.info("Tracing configured")
    
    # Setup Prometheus info metric
    setup_info()
    
    # Initialize services
    logger.info("Initializing services...")
    
    # Check Ollama connection
    try:
        from aria.core.llm import get_llm_client
        llm = get_llm_client()
        logger.info("LLM client initialized")
    except Exception as e:
        logger.warning(f"LLM client initialization failed: {e}")
    
    # Check Redis connection
    try:
        from aria.adapters.redis import get_state_store
        store = await get_state_store()
        await store.connect()
        logger.info("Redis connected")
    except Exception as e:
        logger.warning(f"Redis connection failed: {e}")
    
    # Check Kafka connection
    if settings.kafka.enabled:
        try:
            from aria.adapters.kafka import get_event_bus
            bus = await get_event_bus()
            await bus.connect()
            logger.info("Kafka connected")
        except Exception as e:
            logger.warning(f"Kafka connection failed: {e}")
    
    logger.info("ARIA API started", environment=settings.app.environment)
    
    yield
    
    # ===== SHUTDOWN =====
    logger.info("Shutting down ARIA API...")
    
    # Disconnect services
    try:
        from aria.adapters.redis import get_state_store
        store = await get_state_store()
        await store.disconnect()
    except:
        pass
    
    try:
        from aria.adapters.kafka import get_event_bus
        bus = await get_event_bus()
        await bus.disconnect()
    except:
        pass
    
    logger.info("ARIA API shutdown complete")


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    settings = get_settings()
    
    app = FastAPI(
        title="ARIA API",
        description="Adaptive Reasoning & Intelligent Automation - Personal AI Assistant",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs" if settings.app.debug else None,
        redoc_url="/redoc" if settings.app.debug else None,
    )
    
    # ===== MIDDLEWARE =====
    
    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.api.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Correlation ID middleware
    app.add_middleware(CorrelationMiddleware)
    
    # OpenTelemetry instrumentation (after other middleware)
    if settings.observability.tracing.enabled:
        instrument_fastapi(app)
    
    # ===== ROUTES =====
    
    # Health check
    app.include_router(health.router, tags=["Health"])
    
    # Metrics (Prometheus)
    if settings.observability.metrics.enabled:
        app.include_router(metrics_router, tags=["Metrics"])
    
    # API routes
    app.include_router(tasks.router, prefix="/api/tasks", tags=["Tasks"])
    app.include_router(profiles.router, prefix="/api/profiles", tags=["Profiles"])
    app.include_router(jobs.router, prefix="/api/jobs", tags=["Jobs"])
    app.include_router(analytics.router, prefix="/api/analytics", tags=["Analytics"])
    
    # WebSocket
    from aria.api.websocket import router as ws_router
    app.include_router(ws_router, tags=["WebSocket"])
    
    return app


# Create app instance
app = create_app()


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "aria.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
```
```

---

## گام ۵: Enhanced Health Checks

### توضیح
بهبود health checks با بررسی همه سرویس‌ها.

### کارها
1. Liveness probe
2. Readiness probe
3. Detailed health endpoint

### پرامپت Codex

```
Update src/aria/api/routes/health.py with comprehensive health checks:

```python
"""
Health Check Routes for ARIA API.

Provides:
- /health - Detailed health status
- /health/live - Kubernetes liveness probe
- /health/ready - Kubernetes readiness probe
"""

from fastapi import APIRouter, Response
from pydantic import BaseModel
from datetime import datetime
import psutil
import os

from aria.utils.logging import get_logger
from aria.config import get_settings

logger = get_logger(__name__)

router = APIRouter()


class ServiceHealth(BaseModel):
    """Health status of a service."""
    name: str
    status: str  # healthy, degraded, unhealthy
    latency_ms: float | None = None
    message: str | None = None


class HealthResponse(BaseModel):
    """Full health check response."""
    status: str  # healthy, degraded, unhealthy
    timestamp: str
    version: str
    environment: str
    services: list[ServiceHealth]
    system: dict


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """
    Comprehensive health check.
    
    Checks all dependent services and system resources.
    """
    settings = get_settings()
    services = []
    overall_status = "healthy"
    
    # Check Ollama
    ollama_health = await check_ollama()
    services.append(ollama_health)
    if ollama_health.status == "unhealthy":
        overall_status = "degraded"
    
    # Check Redis
    redis_health = await check_redis()
    services.append(redis_health)
    if redis_health.status == "unhealthy":
        overall_status = "degraded"
    
    # Check Kafka (if enabled)
    if settings.kafka.enabled:
        kafka_health = await check_kafka()
        services.append(kafka_health)
        if kafka_health.status == "unhealthy":
            overall_status = "degraded"
    
    # Check disk space
    disk_health = check_disk()
    services.append(disk_health)
    if disk_health.status == "unhealthy":
        overall_status = "unhealthy"  # Critical
    
    # Check memory
    memory_health = check_memory()
    services.append(memory_health)
    
    # System info
    system_info = {
        "cpu_percent": psutil.cpu_percent(),
        "memory_percent": psutil.virtual_memory().percent,
        "disk_percent": psutil.disk_usage("/").percent,
        "pid": os.getpid(),
        "uptime_seconds": get_uptime(),
    }
    
    return HealthResponse(
        status=overall_status,
        timestamp=datetime.utcnow().isoformat(),
        version="0.1.0",
        environment=settings.app.environment,
        services=services,
        system=system_info
    )


@router.get("/health/live")
async def liveness_probe() -> dict:
    """
    Kubernetes liveness probe.
    
    Returns 200 if the application is running.
    """
    return {"status": "alive"}


@router.get("/health/ready")
async def readiness_probe(response: Response) -> dict:
    """
    Kubernetes readiness probe.
    
    Returns 200 if the application is ready to accept traffic.
    Returns 503 if critical services are unavailable.
    """
    # Check critical services
    redis_ok = await check_redis()
    ollama_ok = await check_ollama()
    
    if redis_ok.status == "unhealthy" or ollama_ok.status == "unhealthy":
        response.status_code = 503
        return {
            "status": "not_ready",
            "redis": redis_ok.status,
            "ollama": ollama_ok.status
        }
    
    return {"status": "ready"}


async def check_ollama() -> ServiceHealth:
    """Check Ollama service health."""
    import time
    
    try:
        start = time.time()
        
        import httpx
        settings = get_settings()
        
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{settings.llm.ollama_base_url}/api/tags",
                timeout=5.0
            )
            
            latency = (time.time() - start) * 1000
            
            if resp.status_code == 200:
                data = resp.json()
                model_count = len(data.get("models", []))
                return ServiceHealth(
                    name="ollama",
                    status="healthy",
                    latency_ms=latency,
                    message=f"{model_count} models available"
                )
            else:
                return ServiceHealth(
                    name="ollama",
                    status="unhealthy",
                    latency_ms=latency,
                    message=f"HTTP {resp.status_code}"
                )
                
    except Exception as e:
        return ServiceHealth(
            name="ollama",
            status="unhealthy",
            message=str(e)
        )


async def check_redis() -> ServiceHealth:
    """Check Redis service health."""
    import time
    
    try:
        start = time.time()
        
        from aria.adapters.redis import get_state_store
        store = await get_state_store()
        
        # Ping Redis
        await store._client.ping()
        
        latency = (time.time() - start) * 1000
        
        return ServiceHealth(
            name="redis",
            status="healthy",
            latency_ms=latency
        )
        
    except Exception as e:
        return ServiceHealth(
            name="redis",
            status="unhealthy",
            message=str(e)
        )


async def check_kafka() -> ServiceHealth:
    """Check Kafka service health."""
    import time
    
    try:
        start = time.time()
        
        from aria.adapters.kafka import check_kafka_health
        healthy = await check_kafka_health()
        
        latency = (time.time() - start) * 1000
        
        return ServiceHealth(
            name="kafka",
            status="healthy" if healthy else "unhealthy",
            latency_ms=latency
        )
        
    except Exception as e:
        return ServiceHealth(
            name="kafka",
            status="unhealthy",
            message=str(e)
        )


def check_disk() -> ServiceHealth:
    """Check disk space."""
    settings = get_settings()
    threshold = settings.observability.health.disk_threshold_percent
    
    usage = psutil.disk_usage("/")
    percent = usage.percent
    
    if percent > threshold:
        return ServiceHealth(
            name="disk",
            status="unhealthy",
            message=f"Disk usage {percent}% exceeds threshold {threshold}%"
        )
    elif percent > threshold - 10:
        return ServiceHealth(
            name="disk",
            status="degraded",
            message=f"Disk usage {percent}% approaching threshold"
        )
    else:
        return ServiceHealth(
            name="disk",
            status="healthy",
            message=f"Disk usage {percent}%"
        )


def check_memory() -> ServiceHealth:
    """Check memory usage."""
    memory = psutil.virtual_memory()
    percent = memory.percent
    
    if percent > 95:
        return ServiceHealth(
            name="memory",
            status="unhealthy",
            message=f"Memory usage {percent}%"
        )
    elif percent > 85:
        return ServiceHealth(
            name="memory",
            status="degraded",
            message=f"Memory usage {percent}%"
        )
    else:
        return ServiceHealth(
            name="memory",
            status="healthy",
            message=f"Memory usage {percent}%"
        )


_start_time = datetime.utcnow()


def get_uptime() -> float:
    """Get application uptime in seconds."""
    return (datetime.utcnow() - _start_time).total_seconds()
```
```

---

---

## گام ۶: 🆕 Latency Budget System

### توضیح

یکی از بزرگ‌ترین چالش‌های agent systems این است که **نمی‌دانیم عملیات چقدر طول می‌کشد** و چه زمانی باید تسلیم شویم.

**Latency Budget** یک سیستم است که:
1. **بودجه زمانی تعریف می‌کند** برای هر عملیات
2. **مصرف بودجه را track می‌کند** در real-time
3. **تصمیم می‌گیرد** وقتی بودجه تمام شد چه کنیم

### مدل ذهنی

```
┌─────────────────────────────────────────────────────────────┐
│                     Task: Apply to Job                       │
│            Total Budget: 60s │ Spent: 35s │ Remaining: 25s  │
├─────────────────────────────────────────────────────────────┤
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ Step 1: Navigate to job page                            │ │
│ │ Budget: 5s │ Actual: 3.2s │ ✅ Under budget             │ │
│ └─────────────────────────────────────────────────────────┘ │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ Step 2: Eye - Analyze page                              │ │
│ │ Budget: 3s │ Actual: 2.8s │ ⚠️ Near limit              │ │
│ └─────────────────────────────────────────────────────────┘ │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ Step 3: Fill form                                       │ │
│ │ Budget: 10s │ Actual: 15s │ ❌ Over budget              │ │
│ │ → Decision: Reduce remaining steps budget OR ask human  │ │
│ └─────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

### کارها
1. تعریف Latency Budget model
2. Budget tracker برای هر execution
3. Decision engine (continue, reduce, abort, ask human)
4. Dashboard API endpoint
5. Real-time WebSocket updates

### پرامپت Codex

```
Create Latency Budget System in src/aria/observability/latency/:

Reference: SRE practices for latency budgets
Reference: Circuit breaker patterns

```python
# src/aria/observability/latency/__init__.py
"""
Latency Budget System for ARIA.

Tracks time consumption and makes decisions when budgets are exceeded.
"""

from .budget import LatencyBudget, StepBudget, BudgetDecision
from .tracker import BudgetTracker, get_budget_tracker
from .config import DEFAULT_BUDGETS, load_budget_config

__all__ = [
    "LatencyBudget",
    "StepBudget", 
    "BudgetDecision",
    "BudgetTracker",
    "get_budget_tracker",
    "DEFAULT_BUDGETS",
    "load_budget_config",
]
```

```python
# src/aria/observability/latency/budget.py
"""
Latency Budget Models.
"""

from enum import Enum
from datetime import datetime, timedelta
from typing import Any
from pydantic import BaseModel, Field
from uuid import uuid4


class BudgetDecision(str, Enum):
    """Decisions when budget is exceeded."""
    CONTINUE = "continue"           # Within budget, proceed
    REDUCE_REMAINING = "reduce"     # Reduce budget for remaining steps
    EXTEND = "extend"               # Request budget extension
    ASK_HUMAN = "ask_human"         # Escalate to human
    ABORT = "abort"                 # Abort the task
    SKIP_STEP = "skip_step"         # Skip current step if optional


class BudgetStatus(str, Enum):
    """Status of budget consumption."""
    HEALTHY = "healthy"             # < 70% consumed
    WARNING = "warning"             # 70-90% consumed
    CRITICAL = "critical"           # > 90% consumed
    EXCEEDED = "exceeded"           # > 100% consumed


class StepBudget(BaseModel):
    """Budget for a single step."""
    step_id: str
    step_name: str
    capability: str
    
    # Budget
    budget_ms: int                  # Allocated time in milliseconds
    started_at: datetime | None = None
    completed_at: datetime | None = None
    
    # Tracking
    actual_ms: int | None = None
    status: BudgetStatus = BudgetStatus.HEALTHY
    
    # Decision
    decision: BudgetDecision | None = None
    decision_reason: str | None = None
    
    @property
    def elapsed_ms(self) -> int:
        """Get elapsed time in milliseconds."""
        if self.actual_ms is not None:
            return self.actual_ms
        if self.started_at is None:
            return 0
        end = self.completed_at or datetime.utcnow()
        return int((end - self.started_at).total_seconds() * 1000)
    
    @property
    def remaining_ms(self) -> int:
        """Get remaining budget in milliseconds."""
        return max(0, self.budget_ms - self.elapsed_ms)
    
    @property
    def consumption_percent(self) -> float:
        """Get budget consumption percentage."""
        if self.budget_ms == 0:
            return 100.0
        return (self.elapsed_ms / self.budget_ms) * 100
    
    def update_status(self) -> BudgetStatus:
        """Update and return status based on consumption."""
        pct = self.consumption_percent
        if pct > 100:
            self.status = BudgetStatus.EXCEEDED
        elif pct > 90:
            self.status = BudgetStatus.CRITICAL
        elif pct > 70:
            self.status = BudgetStatus.WARNING
        else:
            self.status = BudgetStatus.HEALTHY
        return self.status
    
    def start(self) -> None:
        """Mark step as started."""
        self.started_at = datetime.utcnow()
    
    def complete(self) -> None:
        """Mark step as completed."""
        self.completed_at = datetime.utcnow()
        self.actual_ms = self.elapsed_ms
        self.update_status()


class LatencyBudget(BaseModel):
    """Budget for an entire task execution."""
    
    # Identity
    budget_id: str = Field(default_factory=lambda: str(uuid4()))
    trace_id: str
    task_name: str
    domain: str
    
    # Total budget
    total_budget_ms: int
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Step budgets
    steps: list[StepBudget] = Field(default_factory=list)
    current_step_index: int = 0
    
    # Tracking
    extensions_granted: int = 0
    max_extensions: int = 2
    
    # Outcome
    final_status: BudgetStatus | None = None
    final_decision: BudgetDecision | None = None
    
    @property
    def elapsed_ms(self) -> int:
        """Total elapsed time."""
        return sum(s.elapsed_ms for s in self.steps)
    
    @property
    def remaining_ms(self) -> int:
        """Remaining total budget."""
        return max(0, self.total_budget_ms - self.elapsed_ms)
    
    @property
    def consumption_percent(self) -> float:
        """Total budget consumption percentage."""
        if self.total_budget_ms == 0:
            return 100.0
        return (self.elapsed_ms / self.total_budget_ms) * 100
    
    @property
    def current_step(self) -> StepBudget | None:
        """Get current step budget."""
        if 0 <= self.current_step_index < len(self.steps):
            return self.steps[self.current_step_index]
        return None
    
    def get_status(self) -> BudgetStatus:
        """Get overall budget status."""
        pct = self.consumption_percent
        if pct > 100:
            return BudgetStatus.EXCEEDED
        elif pct > 90:
            return BudgetStatus.CRITICAL
        elif pct > 70:
            return BudgetStatus.WARNING
        return BudgetStatus.HEALTHY
    
    def add_step(
        self,
        step_id: str,
        step_name: str,
        capability: str,
        budget_ms: int
    ) -> StepBudget:
        """Add a step with budget."""
        step = StepBudget(
            step_id=step_id,
            step_name=step_name,
            capability=capability,
            budget_ms=budget_ms
        )
        self.steps.append(step)
        return step
    
    def redistribute_budget(self) -> None:
        """
        Redistribute remaining budget among pending steps.
        
        Called when a step exceeds its budget.
        """
        remaining = self.remaining_ms
        pending_steps = [
            s for s in self.steps[self.current_step_index + 1:]
            if s.actual_ms is None
        ]
        
        if not pending_steps:
            return
        
        # Distribute equally (could be smarter)
        per_step = remaining // len(pending_steps)
        
        for step in pending_steps:
            step.budget_ms = per_step
    
    def request_extension(self, extra_ms: int) -> bool:
        """
        Request budget extension.
        
        Returns True if extension granted.
        """
        if self.extensions_granted >= self.max_extensions:
            return False
        
        self.total_budget_ms += extra_ms
        self.extensions_granted += 1
        return True
    
    def to_dashboard_dict(self) -> dict[str, Any]:
        """Convert to dashboard-friendly format."""
        return {
            "budget_id": self.budget_id,
            "trace_id": self.trace_id,
            "task_name": self.task_name,
            "domain": self.domain,
            "total_budget_ms": self.total_budget_ms,
            "elapsed_ms": self.elapsed_ms,
            "remaining_ms": self.remaining_ms,
            "consumption_percent": round(self.consumption_percent, 1),
            "status": self.get_status().value,
            "current_step_index": self.current_step_index,
            "steps": [
                {
                    "step_id": s.step_id,
                    "step_name": s.step_name,
                    "capability": s.capability,
                    "budget_ms": s.budget_ms,
                    "elapsed_ms": s.elapsed_ms,
                    "status": s.status.value,
                    "consumption_percent": round(s.consumption_percent, 1),
                }
                for s in self.steps
            ],
            "extensions_granted": self.extensions_granted,
        }
```

```python
# src/aria/observability/latency/tracker.py
"""
Budget Tracker - Tracks and manages latency budgets.
"""

import asyncio
from datetime import datetime
from typing import Callable, Awaitable
from uuid import uuid4

from aria.utils.logging import get_logger
from aria.events.bus import get_event_bus
from .budget import (
    LatencyBudget,
    StepBudget,
    BudgetStatus,
    BudgetDecision,
)
from .config import DEFAULT_BUDGETS

logger = get_logger(__name__)


# Type for decision callback
DecisionCallback = Callable[[LatencyBudget, StepBudget, BudgetDecision], Awaitable[None]]


class BudgetTracker:
    """
    Tracks latency budgets for task executions.
    
    Responsibilities:
    1. Create budgets based on task type
    2. Track step execution times
    3. Make decisions when budgets are exceeded
    4. Emit events for dashboard updates
    """
    
    def __init__(self):
        self._active_budgets: dict[str, LatencyBudget] = {}
        self._decision_callbacks: list[DecisionCallback] = []
        self._budget_configs = DEFAULT_BUDGETS.copy()
    
    async def create_budget(
        self,
        trace_id: str,
        task_name: str,
        domain: str,
        steps: list[dict]
    ) -> LatencyBudget:
        """
        Create a new latency budget for a task.
        
        Args:
            trace_id: Trace ID for correlation
            task_name: Name of the task
            domain: Domain (job_apply, desktop, etc.)
            steps: List of planned steps with capabilities
        
        Returns:
            LatencyBudget object
        """
        # Get budget config for domain
        config = self._budget_configs.get(domain, self._budget_configs["default"])
        
        # Calculate total budget
        total_budget_ms = config.get("task_budget_ms", 60000)
        
        budget = LatencyBudget(
            trace_id=trace_id,
            task_name=task_name,
            domain=domain,
            total_budget_ms=total_budget_ms,
        )
        
        # Add step budgets
        for step in steps:
            capability = step.get("capability", "unknown")
            step_budget_ms = self._get_step_budget(capability, config)
            
            budget.add_step(
                step_id=step.get("step_id", str(uuid4())),
                step_name=step.get("name", capability),
                capability=capability,
                budget_ms=step_budget_ms,
            )
        
        # Store
        self._active_budgets[trace_id] = budget
        
        # Emit event
        await self._emit_budget_event("budget_created", budget)
        
        logger.info(
            "Budget created",
            trace_id=trace_id,
            task=task_name,
            total_budget_ms=total_budget_ms,
            steps=len(steps),
        )
        
        return budget
    
    def _get_step_budget(self, capability: str, config: dict) -> int:
        """Get budget for a specific capability."""
        # Check capability-specific budgets
        capability_budgets = config.get("capabilities", {})
        
        if capability in capability_budgets:
            return capability_budgets[capability]
        
        # Check category budgets
        if capability.startswith("eye."):
            return config.get("eye_budget_ms", 3000)
        elif capability.startswith("hand.") or capability.startswith("web."):
            return config.get("hand_budget_ms", 2000)
        elif capability.startswith("brain."):
            return config.get("brain_budget_ms", 5000)
        
        return config.get("default_step_budget_ms", 5000)
    
    async def start_step(self, trace_id: str, step_id: str) -> StepBudget | None:
        """Mark a step as started."""
        budget = self._active_budgets.get(trace_id)
        if not budget:
            return None
        
        for i, step in enumerate(budget.steps):
            if step.step_id == step_id:
                step.start()
                budget.current_step_index = i
                
                await self._emit_budget_event("step_started", budget, step)
                
                logger.debug(
                    "Step started",
                    trace_id=trace_id,
                    step_id=step_id,
                    budget_ms=step.budget_ms,
                )
                
                return step
        
        return None
    
    async def complete_step(
        self,
        trace_id: str,
        step_id: str
    ) -> tuple[StepBudget | None, BudgetDecision]:
        """
        Mark a step as completed and make decision.
        
        Returns:
            Tuple of (StepBudget, BudgetDecision)
        """
        budget = self._active_budgets.get(trace_id)
        if not budget:
            return None, BudgetDecision.CONTINUE
        
        step = None
        for s in budget.steps:
            if s.step_id == step_id:
                step = s
                step.complete()
                break
        
        if not step:
            return None, BudgetDecision.CONTINUE
        
        # Make decision
        decision = await self._make_decision(budget, step)
        step.decision = decision
        
        await self._emit_budget_event("step_completed", budget, step)
        
        logger.info(
            "Step completed",
            trace_id=trace_id,
            step_id=step_id,
            actual_ms=step.actual_ms,
            budget_ms=step.budget_ms,
            status=step.status.value,
            decision=decision.value,
        )
        
        # Notify callbacks
        for callback in self._decision_callbacks:
            try:
                await callback(budget, step, decision)
            except Exception as e:
                logger.error(f"Decision callback error: {e}")
        
        return step, decision
    
    async def _make_decision(
        self,
        budget: LatencyBudget,
        step: StepBudget
    ) -> BudgetDecision:
        """
        Make decision based on budget status.
        
        Decision logic:
        1. If step and overall are healthy → CONTINUE
        2. If step exceeded but overall healthy → REDUCE_REMAINING
        3. If overall critical → ASK_HUMAN or EXTEND
        4. If overall exceeded → ABORT
        """
        step_status = step.status
        overall_status = budget.get_status()
        
        # Step was healthy
        if step_status == BudgetStatus.HEALTHY:
            return BudgetDecision.CONTINUE
        
        # Step exceeded but we have buffer
        if step_status == BudgetStatus.EXCEEDED and overall_status in [
            BudgetStatus.HEALTHY, BudgetStatus.WARNING
        ]:
            budget.redistribute_budget()
            return BudgetDecision.REDUCE_REMAINING
        
        # Overall critical - try to extend
        if overall_status == BudgetStatus.CRITICAL:
            if budget.request_extension(budget.total_budget_ms // 4):
                return BudgetDecision.EXTEND
            else:
                return BudgetDecision.ASK_HUMAN
        
        # Overall exceeded - abort
        if overall_status == BudgetStatus.EXCEEDED:
            return BudgetDecision.ABORT
        
        return BudgetDecision.CONTINUE
    
    async def _emit_budget_event(
        self,
        event_type: str,
        budget: LatencyBudget,
        step: StepBudget | None = None
    ) -> None:
        """Emit budget event for dashboard updates."""
        try:
            bus = await get_event_bus()
            
            payload = budget.to_dashboard_dict()
            if step:
                payload["current_step"] = {
                    "step_id": step.step_id,
                    "status": step.status.value,
                    "elapsed_ms": step.elapsed_ms,
                }
            
            await bus.publish(
                topic="aria.observability",
                event_type=f"latency.{event_type}",
                payload=payload,
                source="budget_tracker",
                trace_id=budget.trace_id,
            )
        except Exception as e:
            logger.warning(f"Failed to emit budget event: {e}")
    
    def get_budget(self, trace_id: str) -> LatencyBudget | None:
        """Get budget for a trace."""
        return self._active_budgets.get(trace_id)
    
    def get_all_active_budgets(self) -> list[LatencyBudget]:
        """Get all active budgets."""
        return list(self._active_budgets.values())
    
    def on_decision(self, callback: DecisionCallback) -> None:
        """Register callback for budget decisions."""
        self._decision_callbacks.append(callback)
    
    def complete_budget(self, trace_id: str) -> LatencyBudget | None:
        """Mark budget as complete and remove from active."""
        budget = self._active_budgets.pop(trace_id, None)
        if budget:
            budget.final_status = budget.get_status()
        return budget


# Singleton
_tracker: BudgetTracker | None = None


def get_budget_tracker() -> BudgetTracker:
    """Get the global budget tracker."""
    global _tracker
    if _tracker is None:
        _tracker = BudgetTracker()
    return _tracker
```

```python
# src/aria/observability/latency/config.py
"""
Default latency budget configurations.
"""

DEFAULT_BUDGETS = {
    "default": {
        "task_budget_ms": 60000,      # 60 seconds total
        "default_step_budget_ms": 5000,
        "eye_budget_ms": 3000,         # VLM analysis
        "hand_budget_ms": 2000,        # UI interactions
        "brain_budget_ms": 5000,       # Planning/reasoning
        "capabilities": {
            "eye.analyze": 3000,
            "eye.screenshot": 1000,
            "web.navigate": 5000,
            "web.click": 500,
            "web.fill": 1000,
            "desktop.click": 500,
            "desktop.type": 2000,
        }
    },
    "job_apply": {
        "task_budget_ms": 120000,      # 2 minutes for job apply
        "default_step_budget_ms": 8000,
        "eye_budget_ms": 4000,
        "hand_budget_ms": 3000,
        "brain_budget_ms": 8000,
        "capabilities": {
            "job.fill_form": 15000,
            "job.upload_resume": 10000,
            "job.answer_question": 10000,
        }
    },
    "desktop": {
        "task_budget_ms": 30000,       # 30 seconds for desktop tasks
        "default_step_budget_ms": 3000,
        "eye_budget_ms": 2000,
        "hand_budget_ms": 1000,
        "capabilities": {
            "desktop.window.find": 2000,
            "desktop.ui.click_element": 500,
            "desktop.ui.type_in_element": 1500,
        }
    }
}


def load_budget_config(config_path: str | None = None) -> dict:
    """Load budget configuration from file."""
    if config_path is None:
        return DEFAULT_BUDGETS
    
    import yaml
    
    try:
        with open(config_path) as f:
            custom = yaml.safe_load(f)
        
        # Merge with defaults
        result = DEFAULT_BUDGETS.copy()
        result.update(custom)
        return result
        
    except Exception:
        return DEFAULT_BUDGETS
```

Also create API endpoint for dashboard:

```python
# src/aria/api/routes/latency.py
"""
Latency Budget Dashboard API.
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse

from aria.observability.latency import get_budget_tracker

router = APIRouter()


@router.get("/latency/budgets")
async def get_active_budgets():
    """Get all active latency budgets."""
    tracker = get_budget_tracker()
    budgets = tracker.get_all_active_budgets()
    
    return {
        "count": len(budgets),
        "budgets": [b.to_dashboard_dict() for b in budgets]
    }


@router.get("/latency/budgets/{trace_id}")
async def get_budget(trace_id: str):
    """Get budget for specific trace."""
    tracker = get_budget_tracker()
    budget = tracker.get_budget(trace_id)
    
    if not budget:
        return JSONResponse(
            status_code=404,
            content={"error": "Budget not found"}
        )
    
    return budget.to_dashboard_dict()


@router.websocket("/latency/ws")
async def latency_websocket(websocket: WebSocket):
    """WebSocket for real-time budget updates."""
    await websocket.accept()
    
    from aria.events.bus import get_event_bus, EventEnvelope
    
    bus = await get_event_bus()
    
    async def on_budget_event(event: EventEnvelope):
        if event.event_type.startswith("latency."):
            await websocket.send_json(event.payload)
    
    handle = await bus.subscribe(
        "aria.observability",
        on_budget_event,
        filter_event_types=[
            "latency.budget_created",
            "latency.step_started",
            "latency.step_completed",
        ]
    )
    
    try:
        while True:
            # Keep connection alive
            await websocket.receive_text()
    except WebSocketDisconnect:
        await handle.unsubscribe()
```
```

---

## گام ۷: 🆕 Windows-Specific Observability Signals

### توضیح

وقتی ARIA روی Windows خراب می‌شود، باید **بدانیم چرا** — نه اینکه حدس بزنیم.
این سیگنال‌ها مخصوص چالش‌های Windows UI automation هستند.

### دسته‌بندی سیگنال‌ها

| دسته | سیگنال | چه زمانی | اهمیت |
|------|--------|----------|-------|
| **UIRef** | resolution_success | Locator موفق شد | Debug |
| **UIRef** | resolution_failed | همه locatorها fail شدند | Warning |
| **UIRef** | locator_confidence_low | Confidence < 0.5 | Warning |
| **UIRef** | fallback_to_vision | DOM locators failed → VLM | Info |
| **Window** | focus_changed | پنجره active تغییر کرد | Info |
| **Window** | window_not_found | پنجره هدف پیدا نشد | Error |
| **Window** | unexpected_dialog | Dialog/popup ظاهر شد | Warning |
| **Window** | z_order_issue | پنجره پشت پنجره دیگر است | Warning |
| **Desktop** | screen_resolution_changed | Resolution تغییر کرد | Info |
| **Desktop** | multi_monitor_detected | چند مانیتور فعال | Info |
| **Desktop** | dpi_scaling_issue | DPI scaling مشکل‌ساز | Warning |

### پرامپت Codex

```
Create Windows Observability Signals in src/aria/observability/windows/:

```python
# src/aria/observability/windows/__init__.py
"""
Windows-Specific Observability for ARIA.

Provides signals and metrics for Windows UI automation debugging.
"""

from .signals import WindowsSignal, SignalLevel, emit_signal
from .metrics import (
    UIREF_RESOLUTION_TOTAL,
    UIREF_RESOLUTION_DURATION,
    WINDOW_FOCUS_CHANGES,
    LOCATOR_CONFIDENCE,
)
from .collector import WindowsSignalCollector

__all__ = [
    "WindowsSignal",
    "SignalLevel",
    "emit_signal",
    "WindowsSignalCollector",
    "UIREF_RESOLUTION_TOTAL",
    "UIREF_RESOLUTION_DURATION",
    "WINDOW_FOCUS_CHANGES",
    "LOCATOR_CONFIDENCE",
]
```

```python
# src/aria/observability/windows/signals.py
"""
Windows Signal Definitions and Emission.
"""

from enum import Enum
from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field
from uuid import uuid4

from aria.utils.logging import get_logger
from aria.events.bus import get_event_bus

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
    """A Windows-specific observability signal."""
    
    # Identity
    signal_id: str = Field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    # Classification
    category: SignalCategory
    signal_type: str  # e.g., "resolution_failed", "window_not_found"
    level: SignalLevel
    
    # Context
    trace_id: str | None = None
    session_id: str | None = None
    step_id: str | None = None
    
    # Details
    message: str
    details: dict[str, Any] = Field(default_factory=dict)
    
    # Metadata
    window_title: str | None = None
    process_name: str | None = None
    uiref_id: str | None = None


# Signal type definitions with default levels
SIGNAL_DEFINITIONS = {
    # UIRef signals
    "uiref.resolution_success": SignalLevel.DEBUG,
    "uiref.resolution_failed": SignalLevel.WARNING,
    "uiref.locator_confidence_low": SignalLevel.WARNING,
    "uiref.fallback_to_vision": SignalLevel.INFO,
    "uiref.confidence_decay": SignalLevel.INFO,
    "uiref.all_locators_stale": SignalLevel.WARNING,
    
    # Window signals
    "window.focus_changed": SignalLevel.INFO,
    "window.not_found": SignalLevel.ERROR,
    "window.unexpected_dialog": SignalLevel.WARNING,
    "window.z_order_issue": SignalLevel.WARNING,
    "window.minimized": SignalLevel.INFO,
    "window.closed_unexpectedly": SignalLevel.ERROR,
    
    # Desktop signals
    "desktop.resolution_changed": SignalLevel.INFO,
    "desktop.multi_monitor": SignalLevel.INFO,
    "desktop.dpi_scaling_issue": SignalLevel.WARNING,
    "desktop.screen_locked": SignalLevel.ERROR,
    
    # Automation signals
    "automation.element_not_interactable": SignalLevel.WARNING,
    "automation.click_intercepted": SignalLevel.WARNING,
    "automation.type_failed": SignalLevel.WARNING,
    "automation.timeout": SignalLevel.WARNING,
}


async def emit_signal(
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
    """
    Emit a Windows observability signal.
    
    Args:
        signal_type: Signal type (e.g., "uiref.resolution_failed")
        message: Human-readable message
        details: Additional details
        trace_id: Correlation trace ID
        session_id: Session ID
        step_id: Step ID if applicable
        window_title: Windows window title
        process_name: Process name
        uiref_id: UIRef ID if applicable
        level: Override default level
    
    Returns:
        The created WindowsSignal
    """
    # Determine category from signal type
    category_str = signal_type.split(".")[0]
    try:
        category = SignalCategory(category_str)
    except ValueError:
        category = SignalCategory.AUTOMATION
    
    # Get level from definition or use provided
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
    
    # Log based on level
    log_func = getattr(logger, level.value)
    log_func(
        message,
        signal_type=signal_type,
        trace_id=trace_id,
        window=window_title,
        uiref_id=uiref_id,
        **details or {},
    )
    
    # Emit to event bus
    try:
        bus = await get_event_bus()
        await bus.publish(
            topic="aria.windows",
            event_type=f"signal.{signal_type}",
            payload=signal.model_dump(mode="json"),
            source="windows_observability",
            trace_id=trace_id,
            session_id=session_id,
        )
    except Exception as e:
        logger.warning(f"Failed to emit signal to bus: {e}")
    
    return signal


# Convenience functions for common signals

async def signal_uiref_resolution_failed(
    uiref_id: str,
    attempted_locators: list[dict],
    *,
    trace_id: str | None = None,
    step_id: str | None = None,
) -> WindowsSignal:
    """Emit UIRef resolution failure signal."""
    return await emit_signal(
        "uiref.resolution_failed",
        f"Failed to resolve UIRef {uiref_id}",
        details={
            "uiref_id": uiref_id,
            "attempted_locators": attempted_locators,
            "locator_count": len(attempted_locators),
        },
        trace_id=trace_id,
        step_id=step_id,
        uiref_id=uiref_id,
    )


async def signal_window_not_found(
    window_title: str | None = None,
    process_name: str | None = None,
    *,
    trace_id: str | None = None,
) -> WindowsSignal:
    """Emit window not found signal."""
    identifier = window_title or process_name or "unknown"
    return await emit_signal(
        "window.not_found",
        f"Window not found: {identifier}",
        details={
            "search_title": window_title,
            "search_process": process_name,
        },
        trace_id=trace_id,
        window_title=window_title,
        process_name=process_name,
    )


async def signal_unexpected_dialog(
    dialog_title: str,
    dialog_type: str = "unknown",
    *,
    trace_id: str | None = None,
    step_id: str | None = None,
) -> WindowsSignal:
    """Emit unexpected dialog signal."""
    return await emit_signal(
        "window.unexpected_dialog",
        f"Unexpected dialog appeared: {dialog_title}",
        details={
            "dialog_title": dialog_title,
            "dialog_type": dialog_type,
        },
        trace_id=trace_id,
        step_id=step_id,
        window_title=dialog_title,
    )
```

```python
# src/aria/observability/windows/metrics.py
"""
Prometheus Metrics for Windows Observability.
"""

from prometheus_client import Counter, Histogram, Gauge


# UIRef metrics
UIREF_RESOLUTION_TOTAL = Counter(
    "aria_uiref_resolution_total",
    "Total UIRef resolution attempts",
    ["status", "locator_type"]  # status: success, failed
)

UIREF_RESOLUTION_DURATION = Histogram(
    "aria_uiref_resolution_seconds",
    "UIRef resolution duration",
    ["locator_type"],
    buckets=[0.1, 0.25, 0.5, 1, 2, 5]
)

LOCATOR_CONFIDENCE = Histogram(
    "aria_locator_confidence",
    "Distribution of locator confidence scores",
    ["locator_type"],
    buckets=[0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
)

UIREF_FALLBACK_TOTAL = Counter(
    "aria_uiref_fallback_total",
    "Total UIRef fallbacks to vision",
    ["from_type"]  # which locator type failed
)

# Window metrics
WINDOW_FOCUS_CHANGES = Counter(
    "aria_window_focus_changes_total",
    "Total window focus changes during tasks"
)

WINDOW_NOT_FOUND = Counter(
    "aria_window_not_found_total",
    "Total window not found errors",
    ["search_method"]  # title, process, class
)

UNEXPECTED_DIALOGS = Counter(
    "aria_unexpected_dialogs_total",
    "Total unexpected dialogs encountered",
    ["dialog_type"]
)

# Desktop metrics
ACTIVE_MONITORS = Gauge(
    "aria_active_monitors",
    "Number of active monitors"
)

DPI_SCALING = Gauge(
    "aria_dpi_scaling_percent",
    "Current DPI scaling percentage"
)


def record_uiref_resolution(
    success: bool,
    locator_type: str,
    duration_seconds: float,
    confidence: float | None = None
) -> None:
    """Record UIRef resolution attempt."""
    status = "success" if success else "failed"
    UIREF_RESOLUTION_TOTAL.labels(
        status=status,
        locator_type=locator_type
    ).inc()
    
    UIREF_RESOLUTION_DURATION.labels(
        locator_type=locator_type
    ).observe(duration_seconds)
    
    if confidence is not None:
        LOCATOR_CONFIDENCE.labels(
            locator_type=locator_type
        ).observe(confidence)


def record_window_not_found(search_method: str) -> None:
    """Record window not found error."""
    WINDOW_NOT_FOUND.labels(search_method=search_method).inc()


def record_unexpected_dialog(dialog_type: str) -> None:
    """Record unexpected dialog."""
    UNEXPECTED_DIALOGS.labels(dialog_type=dialog_type).inc()
```

```python
# src/aria/observability/windows/collector.py
"""
Windows Signal Collector - Aggregates signals for analysis.
"""

from datetime import datetime, timedelta
from collections import defaultdict
from typing import Any

from .signals import WindowsSignal, SignalLevel, SignalCategory


class WindowsSignalCollector:
    """
    Collects and aggregates Windows signals for analysis.
    
    Useful for:
    - Post-execution analysis
    - Pattern detection
    - Debugging failed tasks
    """
    
    def __init__(self, retention_minutes: int = 60):
        self._signals: list[WindowsSignal] = []
        self._retention = timedelta(minutes=retention_minutes)
        self._by_trace: dict[str, list[WindowsSignal]] = defaultdict(list)
        self._by_category: dict[SignalCategory, list[WindowsSignal]] = defaultdict(list)
    
    def add(self, signal: WindowsSignal) -> None:
        """Add a signal to the collector."""
        self._signals.append(signal)
        
        if signal.trace_id:
            self._by_trace[signal.trace_id].append(signal)
        
        self._by_category[signal.category].append(signal)
        
        # Cleanup old signals
        self._cleanup()
    
    def _cleanup(self) -> None:
        """Remove signals older than retention period."""
        cutoff = datetime.utcnow() - self._retention
        
        self._signals = [s for s in self._signals if s.timestamp > cutoff]
        
        for trace_id in list(self._by_trace.keys()):
            self._by_trace[trace_id] = [
                s for s in self._by_trace[trace_id]
                if s.timestamp > cutoff
            ]
            if not self._by_trace[trace_id]:
                del self._by_trace[trace_id]
        
        for category in list(self._by_category.keys()):
            self._by_category[category] = [
                s for s in self._by_category[category]
                if s.timestamp > cutoff
            ]
    
    def get_for_trace(self, trace_id: str) -> list[WindowsSignal]:
        """Get all signals for a trace."""
        return self._by_trace.get(trace_id, [])
    
    def get_by_level(self, level: SignalLevel) -> list[WindowsSignal]:
        """Get signals by level."""
        return [s for s in self._signals if s.level == level]
    
    def get_errors(self) -> list[WindowsSignal]:
        """Get all error signals."""
        return self.get_by_level(SignalLevel.ERROR)
    
    def get_warnings(self) -> list[WindowsSignal]:
        """Get all warning signals."""
        return self.get_by_level(SignalLevel.WARNING)
    
    def get_summary(self) -> dict[str, Any]:
        """Get summary of collected signals."""
        by_type = defaultdict(int)
        by_level = defaultdict(int)
        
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
        """Analyze signals for a specific trace."""
        signals = self.get_for_trace(trace_id)
        
        if not signals:
            return {"trace_id": trace_id, "signals": [], "analysis": "No signals found"}
        
        # Group by type
        by_type = defaultdict(list)
        for s in signals:
            by_type[s.signal_type].append(s)
        
        # Find patterns
        issues = []
        
        # Check for UIRef problems
        uiref_failures = by_type.get("uiref.resolution_failed", [])
        if len(uiref_failures) > 2:
            issues.append({
                "type": "repeated_uiref_failure",
                "count": len(uiref_failures),
                "recommendation": "Consider updating UIRef locators or using vision fallback"
            })
        
        # Check for window problems
        window_not_found = by_type.get("window.not_found", [])
        if window_not_found:
            issues.append({
                "type": "window_not_found",
                "count": len(window_not_found),
                "windows": [s.window_title for s in window_not_found],
                "recommendation": "Verify window titles and process names"
            })
        
        # Check for unexpected dialogs
        dialogs = by_type.get("window.unexpected_dialog", [])
        if dialogs:
            issues.append({
                "type": "unexpected_dialogs",
                "count": len(dialogs),
                "dialogs": [s.details.get("dialog_title") for s in dialogs],
                "recommendation": "Add dialog handlers or update expected flow"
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
            ]
        }
```
```

---

## گام ۸: 🆕 SLO-First Latency Budget Management

### چرا SLO-First مهم است؟

> **مشکل معمول:** توسعه‌دهندگان اول کد می‌نویسند، بعد می‌بینند latency چقدر شد.
>
> **رویکرد SLO-First:** اول SLO تعریف می‌کنیم، بعد کد را طوری می‌نویسیم که SLO را رعایت کند.

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    SLO-First Development Flow                            │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│   Traditional Approach:                                                   │
│   ┌────────┐    ┌────────┐    ┌────────┐    ┌────────┐                  │
│   │ Design │───▶│  Code  │───▶│  Test  │───▶│Measure │ ← "چقدر شد؟"    │
│   └────────┘    └────────┘    └────────┘    └────────┘                  │
│                                                                           │
│   SLO-First Approach:                                                     │
│   ┌────────┐    ┌────────┐    ┌────────┐    ┌────────┐                  │
│   │Define  │───▶│Allocate│───▶│  Code  │───▶│Enforce │ ← "رعایت شد؟"   │
│   │  SLO   │    │ Budget │    │to Budget│   │  SLO   │                  │
│   └────────┘    └────────┘    └────────┘    └────────┘                  │
│                                                                           │
└─────────────────────────────────────────────────────────────────────────┘
```

### مفاهیم کلیدی

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         SLO Hierarchy                                    │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│   User-Facing SLO (What user experiences)                                │
│   ├── "Apply to job" ≤ 2 minutes (p95)                                  │
│   │                                                                       │
│   │   Service SLOs (Internal breakdown)                                  │
│   │   ├── Brain planning: ≤ 10s (p95)                                   │
│   │   ├── Eye analysis: ≤ 3s per screen (p95)                           │
│   │   ├── Hand action: ≤ 500ms per click (p95)                          │
│   │   └── Network/IO: ≤ 2s per request (p95)                            │
│   │                                                                       │
│   │   Component Budgets (Allocated from Service SLOs)                    │
│   │   ├── LLM inference: ≤ 5s                                           │
│   │   ├── VLM inference: ≤ 2s                                           │
│   │   ├── UIRef resolution: ≤ 200ms                                     │
│   │   └── Database query: ≤ 50ms                                        │
│                                                                           │
└─────────────────────────────────────────────────────────────────────────┘
```

### پیاده‌سازی: SLO Definition and Enforcement

```python
# src/aria/observability/slo/__init__.py
"""
SLO (Service Level Objective) Management for ARIA.

Provides SLO definition, budget allocation, and enforcement.
"""

from .definition import (
    SLO,
    SLOType,
    SLOTarget,
    SLOBudget,
    UserFacingSLO,
    ServiceSLO,
)
from .allocator import BudgetAllocator, AllocationStrategy
from .enforcer import SLOEnforcer, ViolationHandler
from .tracker import SLOTracker, get_slo_tracker

__all__ = [
    "SLO",
    "SLOType",
    "SLOTarget",
    "SLOBudget",
    "UserFacingSLO",
    "ServiceSLO",
    "BudgetAllocator",
    "AllocationStrategy",
    "SLOEnforcer",
    "ViolationHandler",
    "SLOTracker",
    "get_slo_tracker",
]
```

```python
# src/aria/observability/slo/definition.py
"""
SLO Definition Models.

Defines the structure of Service Level Objectives.
"""

from enum import Enum
from datetime import datetime, timedelta
from typing import Any
from pydantic import BaseModel, Field


class SLOType(str, Enum):
    """Types of SLOs."""
    LATENCY = "latency"           # Response time
    AVAILABILITY = "availability"  # Uptime percentage
    ERROR_RATE = "error_rate"     # Error percentage
    THROUGHPUT = "throughput"     # Requests per second


class Percentile(str, Enum):
    """Percentile targets."""
    P50 = "p50"   # Median
    P90 = "p90"   # 90th percentile
    P95 = "p95"   # 95th percentile (common SLO target)
    P99 = "p99"   # 99th percentile


class SLOTarget(BaseModel):
    """
    A specific SLO target.
    
    Example: p95 latency ≤ 2000ms
    """
    percentile: Percentile
    threshold_ms: int             # For latency
    threshold_percent: float | None = None  # For availability/error_rate
    
    def check(self, value: float) -> bool:
        """Check if value meets target."""
        if self.threshold_ms:
            return value <= self.threshold_ms
        if self.threshold_percent is not None:
            return value <= self.threshold_percent
        return True


class SLOBudget(BaseModel):
    """
    Time budget allocated for a component.
    
    Derived from parent SLO.
    """
    component: str
    allocated_ms: int
    consumed_ms: int = 0
    
    # Budget breakdown
    sub_budgets: dict[str, int] = Field(default_factory=dict)
    
    @property
    def remaining_ms(self) -> int:
        return max(0, self.allocated_ms - self.consumed_ms)
    
    @property
    def consumption_percent(self) -> float:
        if self.allocated_ms == 0:
            return 100.0
        return (self.consumed_ms / self.allocated_ms) * 100
    
    def consume(self, ms: int) -> bool:
        """
        Consume budget.
        
        Returns True if within budget, False if exceeded.
        """
        self.consumed_ms += ms
        return self.consumed_ms <= self.allocated_ms
    
    def can_afford(self, ms: int) -> bool:
        """Check if we can afford this operation."""
        return self.remaining_ms >= ms


class ServiceSLO(BaseModel):
    """
    SLO for an internal service/component.
    """
    service_name: str
    slo_type: SLOType = SLOType.LATENCY
    
    # Targets
    targets: list[SLOTarget] = Field(default_factory=list)
    
    # Budget allocation
    budget_percent: float = 100.0  # Percentage of parent SLO
    fixed_budget_ms: int | None = None  # Or fixed budget
    
    # Metadata
    owner: str | None = None
    description: str | None = None
    
    def get_budget(self, parent_budget_ms: int) -> int:
        """Calculate budget from parent."""
        if self.fixed_budget_ms is not None:
            return self.fixed_budget_ms
        return int(parent_budget_ms * self.budget_percent / 100)


class UserFacingSLO(BaseModel):
    """
    User-facing SLO that drives internal budgets.
    
    Example: "Apply to job" should complete in ≤ 2 minutes (p95)
    """
    slo_id: str
    name: str
    description: str
    
    # Primary target
    slo_type: SLOType = SLOType.LATENCY
    primary_target: SLOTarget
    
    # Secondary targets (nice-to-have)
    secondary_targets: list[SLOTarget] = Field(default_factory=list)
    
    # Business impact
    business_impact: str = "medium"  # low, medium, high, critical
    
    # Child service SLOs
    service_slos: list[ServiceSLO] = Field(default_factory=list)
    
    # Total budget derived from target
    @property
    def total_budget_ms(self) -> int:
        return self.primary_target.threshold_ms
    
    def allocate_budgets(self) -> dict[str, SLOBudget]:
        """
        Allocate budgets to child services.
        
        Returns dict of service_name → SLOBudget
        """
        budgets = {}
        total = self.total_budget_ms
        
        for slo in self.service_slos:
            budget_ms = slo.get_budget(total)
            budgets[slo.service_name] = SLOBudget(
                component=slo.service_name,
                allocated_ms=budget_ms,
            )
        
        return budgets


# Pre-defined SLOs for ARIA
ARIA_SLOS = {
    "job_apply": UserFacingSLO(
        slo_id="job_apply",
        name="Apply to Job",
        description="Complete job application flow",
        primary_target=SLOTarget(percentile=Percentile.P95, threshold_ms=120000),
        secondary_targets=[
            SLOTarget(percentile=Percentile.P50, threshold_ms=60000),
        ],
        business_impact="high",
        service_slos=[
            ServiceSLO(
                service_name="brain",
                budget_percent=15,  # 18s of 120s
                targets=[SLOTarget(percentile=Percentile.P95, threshold_ms=18000)],
            ),
            ServiceSLO(
                service_name="eye",
                budget_percent=25,  # 30s of 120s
                targets=[SLOTarget(percentile=Percentile.P95, threshold_ms=30000)],
            ),
            ServiceSLO(
                service_name="hand",
                budget_percent=40,  # 48s of 120s
                targets=[SLOTarget(percentile=Percentile.P95, threshold_ms=48000)],
            ),
            ServiceSLO(
                service_name="network",
                budget_percent=15,  # 18s of 120s
                targets=[SLOTarget(percentile=Percentile.P95, threshold_ms=18000)],
            ),
            ServiceSLO(
                service_name="buffer",
                budget_percent=5,   # 6s buffer
                targets=[],
            ),
        ],
    ),
    
    "desktop_task": UserFacingSLO(
        slo_id="desktop_task",
        name="Desktop Automation Task",
        description="Complete a desktop automation task",
        primary_target=SLOTarget(percentile=Percentile.P95, threshold_ms=30000),
        business_impact="medium",
        service_slos=[
            ServiceSLO(
                service_name="brain",
                budget_percent=20,
                targets=[SLOTarget(percentile=Percentile.P95, threshold_ms=6000)],
            ),
            ServiceSLO(
                service_name="eye",
                budget_percent=30,
                targets=[SLOTarget(percentile=Percentile.P95, threshold_ms=9000)],
            ),
            ServiceSLO(
                service_name="hand",
                budget_percent=40,
                targets=[SLOTarget(percentile=Percentile.P95, threshold_ms=12000)],
            ),
            ServiceSLO(
                service_name="buffer",
                budget_percent=10,
                targets=[],
            ),
        ],
    ),
}
```

```python
# src/aria/observability/slo/allocator.py
"""
Budget Allocator - Distributes SLO budget across operations.
"""

from enum import Enum
from typing import Any
from pydantic import BaseModel

from aria.utils.logging import get_logger
from .definition import UserFacingSLO, SLOBudget, ARIA_SLOS

logger = get_logger(__name__)


class AllocationStrategy(str, Enum):
    """Budget allocation strategies."""
    FIXED = "fixed"               # Pre-defined fixed allocation
    PROPORTIONAL = "proportional" # Proportional to expected work
    ADAPTIVE = "adaptive"         # Adapts based on historical data
    PRIORITY = "priority"         # Priority-based allocation


class BudgetAllocator:
    """
    Allocates SLO budgets to operations.
    
    Responsibilities:
    1. Load SLO definitions
    2. Calculate budgets for each service
    3. Track budget consumption
    4. Rebalance when needed
    """
    
    def __init__(self, strategy: AllocationStrategy = AllocationStrategy.FIXED):
        self._strategy = strategy
        self._slos = ARIA_SLOS.copy()
        self._active_allocations: dict[str, dict[str, SLOBudget]] = {}
        
        # Historical data for adaptive allocation
        self._historical_latencies: dict[str, list[int]] = {}
    
    def allocate_for_task(
        self,
        trace_id: str,
        task_type: str,
        steps: list[dict] | None = None,
    ) -> dict[str, SLOBudget]:
        """
        Allocate budgets for a task.
        
        Args:
            trace_id: Trace ID for tracking
            task_type: Type of task (e.g., "job_apply", "desktop_task")
            steps: Optional list of planned steps
        
        Returns:
            Dict of service_name → SLOBudget
        """
        # Get SLO definition
        slo = self._slos.get(task_type)
        if not slo:
            slo = self._slos.get("desktop_task")  # Default
        
        # Allocate based on strategy
        if self._strategy == AllocationStrategy.FIXED:
            budgets = slo.allocate_budgets()
        elif self._strategy == AllocationStrategy.ADAPTIVE:
            budgets = self._adaptive_allocate(slo, task_type)
        else:
            budgets = slo.allocate_budgets()
        
        # Store allocation
        self._active_allocations[trace_id] = budgets
        
        logger.info(
            "Budget allocated",
            trace_id=trace_id,
            task_type=task_type,
            total_budget_ms=slo.total_budget_ms,
            services=list(budgets.keys()),
        )
        
        return budgets
    
    def _adaptive_allocate(
        self,
        slo: UserFacingSLO,
        task_type: str,
    ) -> dict[str, SLOBudget]:
        """
        Adaptive allocation based on historical data.
        
        Gives more budget to services that historically use more.
        """
        base_budgets = slo.allocate_budgets()
        
        # Get historical data
        history = self._historical_latencies.get(task_type, [])
        if len(history) < 10:
            # Not enough data, use fixed allocation
            return base_budgets
        
        # TODO: Implement adaptive logic based on historical patterns
        # For now, return base budgets
        return base_budgets
    
    def consume_budget(
        self,
        trace_id: str,
        service: str,
        consumed_ms: int,
    ) -> tuple[bool, SLOBudget | None]:
        """
        Record budget consumption.
        
        Returns:
            Tuple of (within_budget, budget)
        """
        allocations = self._active_allocations.get(trace_id)
        if not allocations:
            return True, None
        
        budget = allocations.get(service)
        if not budget:
            return True, None
        
        within_budget = budget.consume(consumed_ms)
        
        if not within_budget:
            logger.warning(
                "Budget exceeded",
                trace_id=trace_id,
                service=service,
                consumed_ms=budget.consumed_ms,
                allocated_ms=budget.allocated_ms,
            )
        
        return within_budget, budget
    
    def get_remaining_budget(
        self,
        trace_id: str,
        service: str,
    ) -> int:
        """Get remaining budget for a service."""
        allocations = self._active_allocations.get(trace_id)
        if not allocations:
            return 0
        
        budget = allocations.get(service)
        if not budget:
            return 0
        
        return budget.remaining_ms
    
    def can_afford_operation(
        self,
        trace_id: str,
        service: str,
        estimated_ms: int,
    ) -> bool:
        """Check if we can afford an operation within budget."""
        remaining = self.get_remaining_budget(trace_id, service)
        return remaining >= estimated_ms
    
    def rebalance(self, trace_id: str) -> None:
        """
        Rebalance budgets based on current consumption.
        
        Takes unused budget from one service and gives to another.
        """
        allocations = self._active_allocations.get(trace_id)
        if not allocations:
            return
        
        # Find services with unused budget
        unused_total = 0
        needy_services = []
        
        for service, budget in allocations.items():
            if budget.consumption_percent < 50:
                # Service has lots of unused budget
                unused = budget.remaining_ms // 2
                unused_total += unused
                budget.allocated_ms -= unused
            elif budget.consumption_percent > 90:
                # Service needs more budget
                needy_services.append(service)
        
        # Distribute unused budget to needy services
        if needy_services and unused_total > 0:
            per_service = unused_total // len(needy_services)
            for service in needy_services:
                allocations[service].allocated_ms += per_service
        
        logger.info(
            "Budget rebalanced",
            trace_id=trace_id,
            redistributed_ms=unused_total,
            needy_services=needy_services,
        )
    
    def complete_allocation(self, trace_id: str) -> dict[str, Any] | None:
        """
        Complete allocation and record for historical analysis.
        
        Returns final budget status.
        """
        allocations = self._active_allocations.pop(trace_id, None)
        if not allocations:
            return None
        
        # Record for adaptive allocation
        total_consumed = sum(b.consumed_ms for b in allocations.values())
        # Would store in _historical_latencies
        
        return {
            "trace_id": trace_id,
            "allocations": {
                name: {
                    "allocated_ms": budget.allocated_ms,
                    "consumed_ms": budget.consumed_ms,
                    "remaining_ms": budget.remaining_ms,
                    "consumption_percent": budget.consumption_percent,
                }
                for name, budget in allocations.items()
            },
            "total_consumed_ms": total_consumed,
        }
```

```python
# src/aria/observability/slo/enforcer.py
"""
SLO Enforcer - Enforces SLO compliance during execution.
"""

from enum import Enum
from typing import Callable, Awaitable, Any
from datetime import datetime
from pydantic import BaseModel, Field

from aria.utils.logging import get_logger
from aria.utils.events import emit_event
from .definition import SLOTarget, Percentile

logger = get_logger(__name__)


class ViolationType(str, Enum):
    """Types of SLO violations."""
    BUDGET_EXCEEDED = "budget_exceeded"
    LATENCY_EXCEEDED = "latency_exceeded"
    ERROR_RATE_EXCEEDED = "error_rate_exceeded"


class Violation(BaseModel):
    """An SLO violation event."""
    violation_id: str = Field(default_factory=lambda: f"viol-{datetime.utcnow().timestamp()}")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    violation_type: ViolationType
    slo_id: str
    service: str
    
    # What happened
    threshold_ms: int
    actual_ms: int
    overage_ms: int
    overage_percent: float
    
    # Context
    trace_id: str | None = None
    step_id: str | None = None
    
    # Impact assessment
    business_impact: str = "medium"
    user_visible: bool = True


class ViolationHandler:
    """
    Handles SLO violations.
    
    Strategies:
    1. Log and continue
    2. Alert
    3. Degrade gracefully
    4. Abort
    """
    
    def __init__(self):
        self._handlers: dict[str, Callable[[Violation], Awaitable[None]]] = {}
        self._violation_counts: dict[str, int] = {}
    
    async def handle(self, violation: Violation) -> str:
        """
        Handle a violation.
        
        Returns action taken.
        """
        # Count violations
        key = f"{violation.slo_id}:{violation.service}"
        self._violation_counts[key] = self._violation_counts.get(key, 0) + 1
        
        # Log
        logger.warning(
            "SLO violation",
            slo_id=violation.slo_id,
            service=violation.service,
            threshold_ms=violation.threshold_ms,
            actual_ms=violation.actual_ms,
            overage_percent=violation.overage_percent,
        )
        
        # Emit event
        await emit_event(
            "slo.violation",
            violation.model_dump(mode="json"),
        )
        
        # Determine action based on severity
        if violation.overage_percent > 100:
            # More than double the budget - critical
            return "alert_critical"
        elif violation.overage_percent > 50:
            # Significant overage
            return "alert_warning"
        else:
            # Minor overage
            return "log_only"
    
    def get_violation_count(self, slo_id: str, service: str) -> int:
        """Get violation count for an SLO/service."""
        key = f"{slo_id}:{service}"
        return self._violation_counts.get(key, 0)


class SLOEnforcer:
    """
    Enforces SLO compliance during task execution.
    
    Usage:
        enforcer = SLOEnforcer()
        
        # Before operation
        if not enforcer.can_proceed(trace_id, "eye", estimated_ms=2000):
            # Skip or degrade
            pass
        
        # After operation
        violation = await enforcer.check(trace_id, "eye", actual_ms=2500)
        if violation:
            # Handle violation
            pass
    """
    
    def __init__(self):
        from .allocator import BudgetAllocator
        
        self._allocator = BudgetAllocator()
        self._handler = ViolationHandler()
        
        # Track operations for percentile calculation
        self._operation_latencies: dict[str, list[int]] = {}
    
    def start_task(
        self,
        trace_id: str,
        task_type: str,
        steps: list[dict] | None = None,
    ) -> dict[str, Any]:
        """
        Start enforcing SLOs for a task.
        
        Returns allocated budgets.
        """
        budgets = self._allocator.allocate_for_task(trace_id, task_type, steps)
        
        return {
            service: {
                "allocated_ms": budget.allocated_ms,
                "remaining_ms": budget.remaining_ms,
            }
            for service, budget in budgets.items()
        }
    
    def can_proceed(
        self,
        trace_id: str,
        service: str,
        estimated_ms: int,
    ) -> tuple[bool, int]:
        """
        Check if we can proceed with an operation.
        
        Returns:
            Tuple of (can_proceed, remaining_budget_ms)
        """
        can_afford = self._allocator.can_afford_operation(
            trace_id, service, estimated_ms
        )
        remaining = self._allocator.get_remaining_budget(trace_id, service)
        
        if not can_afford:
            logger.info(
                "Operation may exceed budget",
                trace_id=trace_id,
                service=service,
                estimated_ms=estimated_ms,
                remaining_ms=remaining,
            )
        
        return can_afford, remaining
    
    async def record_operation(
        self,
        trace_id: str,
        service: str,
        actual_ms: int,
        slo_id: str = "default",
    ) -> Violation | None:
        """
        Record an operation and check for violations.
        
        Returns Violation if SLO was violated.
        """
        # Consume budget
        within_budget, budget = self._allocator.consume_budget(
            trace_id, service, actual_ms
        )
        
        if not budget:
            return None
        
        # Track for percentile calculation
        key = f"{slo_id}:{service}"
        if key not in self._operation_latencies:
            self._operation_latencies[key] = []
        self._operation_latencies[key].append(actual_ms)
        
        # Check for violation
        if not within_budget:
            violation = Violation(
                violation_type=ViolationType.BUDGET_EXCEEDED,
                slo_id=slo_id,
                service=service,
                threshold_ms=budget.allocated_ms,
                actual_ms=budget.consumed_ms,
                overage_ms=budget.consumed_ms - budget.allocated_ms,
                overage_percent=(budget.consumed_ms - budget.allocated_ms) / budget.allocated_ms * 100,
                trace_id=trace_id,
            )
            
            await self._handler.handle(violation)
            return violation
        
        return None
    
    def request_rebalance(self, trace_id: str) -> None:
        """Request budget rebalancing."""
        self._allocator.rebalance(trace_id)
    
    def complete_task(self, trace_id: str) -> dict[str, Any] | None:
        """Complete task and get final SLO status."""
        return self._allocator.complete_allocation(trace_id)
    
    def get_percentile_latency(
        self,
        slo_id: str,
        service: str,
        percentile: Percentile,
    ) -> int | None:
        """Get percentile latency for an SLO/service."""
        key = f"{slo_id}:{service}"
        latencies = self._operation_latencies.get(key, [])
        
        if not latencies:
            return None
        
        sorted_latencies = sorted(latencies)
        
        percentile_map = {
            Percentile.P50: 0.5,
            Percentile.P90: 0.9,
            Percentile.P95: 0.95,
            Percentile.P99: 0.99,
        }
        
        p = percentile_map.get(percentile, 0.95)
        index = int(len(sorted_latencies) * p)
        
        return sorted_latencies[min(index, len(sorted_latencies) - 1)]
```

### فایل Config برای SLO

```yaml
# config/slo.yaml
slo:
  # Global settings
  global:
    default_percentile: p95
    violation_alert_threshold_percent: 50
    rebalance_threshold_percent: 80
  
  # User-facing SLOs
  user_facing:
    job_apply:
      name: "Apply to Job"
      target_ms: 120000  # 2 minutes
      percentile: p95
      business_impact: high
      service_budgets:
        brain: 15%
        eye: 25%
        hand: 40%
        network: 15%
        buffer: 5%
    
    desktop_task:
      name: "Desktop Task"
      target_ms: 30000  # 30 seconds
      percentile: p95
      business_impact: medium
      service_budgets:
        brain: 20%
        eye: 30%
        hand: 40%
        buffer: 10%
    
    quick_action:
      name: "Quick Action"
      target_ms: 5000  # 5 seconds
      percentile: p95
      business_impact: low
      service_budgets:
        brain: 20%
        hand: 60%
        buffer: 20%
  
  # Service-level SLOs
  service:
    brain:
      latency_p95_ms: 10000
      latency_p50_ms: 5000
    
    eye:
      latency_p95_ms: 3000
      latency_p50_ms: 1500
    
    hand:
      latency_p95_ms: 500
      latency_p50_ms: 200
    
    llm:
      latency_p95_ms: 5000
      latency_p50_ms: 2000
    
    vlm:
      latency_p95_ms: 2000
      latency_p50_ms: 1000
```

### Integration با Brain و Hand

```python
# Example: Using SLO Enforcer in Hand Executor

from aria.observability.slo import SLOEnforcer

class HandExecutor:
    def __init__(self):
        self._slo_enforcer = SLOEnforcer()
    
    async def execute(self, call: CapabilityCall) -> ExecutionResult:
        trace_id = call.context.trace_id
        
        # Check if we can proceed
        can_proceed, remaining = self._slo_enforcer.can_proceed(
            trace_id,
            service="hand",
            estimated_ms=self._estimate_latency(call.capability),
        )
        
        if not can_proceed and remaining < 100:
            # Very little budget left - skip or ask human
            return ExecutionResult(
                call_id=call.call_id,
                success=False,
                status="budget_exceeded",
                error=ExecutionError(
                    category=ErrorCategory.BUDGET_EXCEEDED,
                    message="Insufficient latency budget",
                ),
            )
        
        # Execute
        start = time.time()
        result = await self._do_execute(call)
        actual_ms = int((time.time() - start) * 1000)
        
        # Record and check for violation
        violation = await self._slo_enforcer.record_operation(
            trace_id,
            service="hand",
            actual_ms=actual_ms,
        )
        
        if violation:
            result.metadata["slo_violation"] = True
            result.metadata["overage_percent"] = violation.overage_percent
        
        return result
    
    def _estimate_latency(self, capability: str) -> int:
        """Estimate latency for a capability."""
        estimates = {
            "click": 200,
            "type": 500,
            "scroll": 300,
            "wait": 1000,
        }
        
        for key, estimate in estimates.items():
            if key in capability:
                return estimate
        
        return 500  # Default
```

---

## ✅ چک‌لیست تکمیل فاز ۱۳ (به‌روزرسانی شده)

### Observability پایه
- [ ] `/metrics` endpoint با فرمت Prometheus کار می‌کند
- [ ] Custom metrics (tasks, steps, models) ثبت می‌شوند
- [ ] CorrelationMiddleware trace_id و session_id را propagate می‌کند
- [ ] Headers در response اضافه می‌شوند
- [ ] OpenTelemetry FastAPI instrumented است
- [ ] Spans برای requests ایجاد می‌شوند
- [ ] Startup events logging و tracing را configure می‌کنند
- [ ] Health checks همه سرویس‌ها را بررسی می‌کنند
- [ ] `/health/live` و `/health/ready` کار می‌کنند

### 🆕 Latency Budget
- [ ] LatencyBudget و StepBudget models تعریف شده
- [ ] BudgetTracker بودجه‌ها را track می‌کند
- [ ] Decision engine تصمیم می‌گیرد (continue, abort, ask human)
- [ ] `/latency/budgets` endpoint کار می‌کند
- [ ] WebSocket برای real-time updates کار می‌کند
- [ ] Budget events به event bus emit می‌شوند

### 🆕 Windows Signals
- [ ] WindowsSignal model تعریف شده
- [ ] Signal types برای UIRef، Window، Desktop تعریف شده
- [ ] emit_signal() سیگنال‌ها را log و emit می‌کند
- [ ] Prometheus metrics برای Windows signals تعریف شده
- [ ] WindowsSignalCollector برای تحلیل کار می‌کند

### 🆕 SLO-First Latency Management
- [ ] `UserFacingSLO` و `ServiceSLO` models تعریف شده
- [ ] `SLOTarget` با percentile targets (p50, p90, p95, p99)
- [ ] `BudgetAllocator` با استراتژی‌های مختلف (fixed, adaptive, priority)
- [ ] `SLOEnforcer` برای enforce کردن SLO در runtime
- [ ] `ViolationHandler` برای handle کردن violations
- [ ] ARIA_SLOS با pre-defined SLOs (job_apply, desktop_task)
- [ ] Integration با Brain و Hand executors
- [ ] `can_proceed()` قبل از هر operation
- [ ] `record_operation()` بعد از هر operation
- [ ] تست‌ها پاس می‌شوند

---

## 📎 خروجی‌های فاز

```
src/aria/
├── api/
│   ├── main.py                     # + lifespan, middleware
│   ├── middleware/
│   │   ├── __init__.py
│   │   └── correlation.py          # جدید
│   └── routes/
│       ├── health.py               # به‌روز شده
│       ├── metrics.py              # جدید
│       └── latency.py              # 🆕 Latency Budget API
├── observability/                   # 🆕 جدید
│   ├── latency/
│   │   ├── __init__.py
│   │   ├── budget.py               # LatencyBudget, StepBudget
│   │   ├── tracker.py              # BudgetTracker
│   │   └── config.py               # DEFAULT_BUDGETS
│   ├── slo/                        # 🆕 SLO-First Management
│   │   ├── __init__.py
│   │   ├── definition.py           # UserFacingSLO, ServiceSLO, SLOTarget
│   │   ├── allocator.py            # BudgetAllocator, AllocationStrategy
│   │   ├── enforcer.py             # SLOEnforcer, ViolationHandler
│   │   └── tracker.py              # SLOTracker
│   └── windows/
│       ├── __init__.py
│       ├── signals.py              # WindowsSignal, emit_signal
│       ├── metrics.py              # Prometheus metrics
│       └── collector.py            # WindowsSignalCollector
└── utils/
    ├── logging.py                  # به‌روز شده
    └── tracing.py                  # به‌روز شده

config/
├── observability.yaml              # جدید
└── slo.yaml                        # 🆕 SLO definitions
```

---

## 🔗 وابستگی‌ها

| این فاز | نیاز دارد به | فعال می‌کند |
|---------|-------------|------------|
| Phase 13 | Phase 12 (Event Bus) | Phase 14 (Artifacts) |
| | | Phase 32 (Observability Completion) |

---

## ➡️ فاز بعدی

[Phase 14: Artifacts + Replay/Failure Schemas](phase-14-artifacts.md)

---

## Reality Findings (Phase 0 Sync - 2026-02-21)

- Observability برای event reliability اکنون به contract runtime وابسته است، نه فقط logging.
- کدهای log برای envelope failures اضافه شده‌اند: `ENVELOPE_VALIDATION_FAILED`, `ENVELOPE_TRACE_CONTEXT_MISSING`.
- Correlation continuity از `trace_context` در headers + payload enforce می‌شود.

## What changed in Phase 0

- Event validation layer و trace propagation:
  - `src/aria/core/events/envelope_contract.py`
  - `src/aria/adapters/kafka/event_bus.py`
  - `src/aria/adapters/kafka/consumer.py`
- Config policy برای governance:
  - `src/aria/config/kafka.py`
  - `src/aria/config/settings.py`
- Contracts و governance docs:
  - `contracts/event_envelope/**`
  - `contracts/kafka/**`
  - `docs/schema-governance.md`
  - `docs/topic-ownership.md`
- CI observability-evidence gate:
  - `.github/workflows/phase0_release_gates.yml`
  - `scripts/ci/check_report_evidence.py`

## Reality Findings (Phase 1 Sync - 2026-02-21)

- observability در timeout worker از event-only به counter-based هم گسترش یافت.
- سنجه‌های lock/recovery/cas در snapshot worker اضافه شده‌اند تا failure modeهای concurrency قابل تفکیک باشند.

## What changed in Phase 1

- `src/aria/hitl/timeout_worker.py`:
  - metrics snapshot fields:
    - `lock_acquire_success_count`
    - `lock_acquire_fail_count`
    - `cas_conflict_retries`
    - `transition_dedup_hits`
    - `recovery_sweep_scanned`
    - `recovery_sweep_quarantined`
  - log context شامل `leader_fencing_token` شد.
- `scripts/redis_failover_drill.py` برای evidence عملی terminal-once افزوده شد.

## New Risks / Mitigations

- ریسک: افزایش حجم telemetry.
  - Mitigation: شمارنده‌ها aggregated هستند و payload eventها محدود مانده‌اند.
- ریسک: interpretation اشتباه از skipped metrics.
  - Mitigation: reason-code در outcome (`already_resolved`, `stale_fencing`, `transition_duplicate`) برای تفکیک علت‌ها استفاده می‌شود.

---

## Reality Findings (Phase 2 Reliability)
- مسیر worker Kafka اکنون reliability semantics کامل برای run/step/action دارد: src/aria/adapters/kafka/consumer.py.
- idempotency توزیع‌شده با stateهای IN_PROGRESS/COMPLETE/EXPIRED در src/aria/core/reliability/idempotency.py اعمال شده و duplicate delivery را no-op می‌کند.
- retry policy bounded و jittered از config/retry_policy.yml توسط src/aria/core/reliability/retry_policy.py enforce می‌شود.

## What changed in Phase 2
- افزودن هسته reliability: src/aria/core/reliability/{idempotency.py,retry_policy.py,circuit_bulkhead.py,backpressure.py,dlq_router.py}.
- افزودن کانفیگ‌ها: config/retry_policy.yml, config/rate_limits.yml.
- مسیر DLQ/replay: scripts/replay_cli.py + ساختار DLQ enriched در uild_dlq_event.

## Evidence
- 	ests/integration/test_slice_brain_kafka_worker_redis_idempotent.py (جلوگیری از side-effect تکراری)
- 	ests/integration/test_slice_dlq_replay_no_double_effect.py (DLQ + replay بدون duplicate effect)
- 	ests/integration/test_slice_backpressure_pause_resume.py (pause/resume under saturation)

## Reality Findings — Phase 2.5 Reliability Add-On (1404-12-02 15:42:57 +03:30)
- استاندارد telemetry برای reliability تکمیل شد: dedupe hit، in-progress age، DLQ rate، replay rate، breaker/bulkhead، pause/resume.
- producer/consumer Kafka روی مسیر send/receive/process با helper مشترک OTel instrument شدند.

## What Changed in Phase 2.5
- مسیرهای کد: src/aria/core/reliability/metrics.py, src/aria/core/reliability/otel_messaging.py, src/aria/adapters/kafka/consumer.py, src/aria/adapters/kafka/event_bus.py
- تست شواهد: 	ests/integration/test_kafka_trace_context_policy.py

## Risks / Recommendations
- cardinality reason_code/failure_class پایین نگه داشته شود.
- dashboardهای ops باید metricهای Phase 2.5 را mandatory ingest کنند.

## Reality Findings — Phase 2.5 A+ Polish (1404-12-02 16:26:58 +03:30)
- برای OTel messaging یک کنترل صریح پایداری semconv اضافه شد:
  - env: OTEL_SEMCONV_STABILITY_OPT_IN
  - modes: messaging (default), messaging/dup, empty.
- روی مسیر consume/subscribe، span-link per-message از creation context اضافه شد.
- مسیر کد: src/aria/core/reliability/otel_messaging.py, src/aria/adapters/kafka/{consumer.py,event_bus.py}.

## Reality Findings - Phase 3 Observability
- telemetry انتقال breaker state (`CLOSED->OPEN`, `OPEN->HALF_OPEN`, `HALF_OPEN->CLOSED`) اضافه شد.
- metricهای breaker/bulkhead/retry در runtime consumer تکمیل شدند.
- مسیر: `src/aria/adapters/kafka/consumer.py`, `src/aria/core/reliability/metrics.py`.

## What Changed in Phase 3
- measured open-duration برای breaker با `breaker_open_duration_seconds` ثبت می‌شود.
- event codeهای transition در log ساختاری emit می‌شوند.
- تست: `tests/unit/core/reliability/test_breaker_transition_events.py`, `tests/integration/test_phase3_breaker_telemetry_events.py`.

## New Risks / Mitigations
- ریسک: cardinality بالا در tags telemetry.
- کاهش ریسک: dependency/state labels محدود و reason-codeهای low-cardinality.

## Reality Findings (Phase 4)
- telemetry تصمیمات policy به خروجی execution ضمیمه می‌شود و در audit مسیر MCP نیز ثبت می‌شود.
- security gates گزارش ساختاریافته pass/fail تولید می‌کنند.

## What Changed in Phase 4
- مسیرهای کد: `src/aria/api/routes/mcp.py`, `src/aria/core/hand/executor.py`, `scripts/ci/check_phase4_security_gates.py`.
- workflow: `.github/workflows/phase4_security_wall_gates.yml`.

## Risks / Mitigations
- ریسک: drift در required check names.
- کنترل: هم‌ترازسازی با `Docs/ci-required-checks.md` و parity checks.

## Reality Findings (Phase 5)
- برای مرز Hand/security telemetry codeهای جدید runtime فعال شدند:
  - `HAND_SANDBOX_BLOCKED`
  - `HAND_TRUST_SCORE_BLOCKED`
  - `HAND_REMOTE_RUNNER_DELEGATED`
  - `HAND_EVIDENCE_PACK_MISSING`
- نتیجه policy/sandbox/trust در payload evidence pack و execution result قابل مشاهده و audit شد.

## What changed in Phase 5
- مسیرهای کد:
  - `src/aria/core/hand/telemetry.py`
  - `src/aria/core/hand/executor.py`
  - `src/aria/core/hand/evidence_pack.py`
  - `src/aria/core/hand/remote_runner.py`
- artifactهای observability/security:
  - `outputs/security/sbom.json`
  - `outputs/security/provenance.json`

## Risks / Mitigations (Phase 5)
- ریسک: حجم بالای event/evidence در execution-heavy سناریوها.
  - کنترل: hash/digest-based evidence و artifact referenceها به‌جای payload حجیم.
- ریسک: تفسیر اشتباه block reasons در عملیات.
  - کنترل: reason_code کم‌کاردینال + mapping مستند در report Phase5.

## Evidence
- Gate script: `scripts/ci/check_phase5_tooling_gates.py`
- Red-team corpus runner: `scripts/security/run_redteam_corpus.py`
- نمونه PASS/FAIL strict signing در `PHASE5_TOOLING_SANDBOX_EVIDENCE_REPORT.md`

## Reality Findings (Phase 6)
- observability برای lifecycle یادگیری کامل شد: rollout events، reason_code، metrics snapshot و audit summary.
- shadow/canary/rollback رویدادهای مرحله‌ای در `artifacts/rollouts/*_events.jsonl` ثبت می‌شوند.

## What changed in Phase 6
- `src/aria/core/learning_artifacts/registry.py` (`_write_rollout_event`)
- `src/aria/core/learning_artifacts/promotion.py` (state transitions + rollback evaluation)
- `outputs/master_pipeline_evidence/phase6_disaster_drill.json`

## Risks / Mitigations
- ریسک: cardinality بالا در metrics snapshot.
  - کنترل: نگه‌داری reason_code کم‌کاردینال و digest/context hash به‌جای payload کامل.

## Reality Findings (Phase 6.1)
- rollout events برای triage اکنون attribution کامل دارند و legacy gaps با backfill utility بسته شدند.
- خروجی soak/threshold/rollout برای observability در `outputs/master_pipeline_evidence` تولید می‌شود.

## What changed in Phase 6.1
- کد/اسکریپت:
  - `scripts/learning/backfill_rollout_attribution.py`
  - `scripts/ci/check_phase6_1_learning_prod_hardening.py`
- artifacts:
  - `outputs/master_pipeline_evidence/phase6_1_threshold_proposal.json`
  - `outputs/master_pipeline_evidence/phase6_1_threshold_patch.yaml`
  - `outputs/master_pipeline_evidence/phase6_1_soak_canary_report.json`

## Risks / Mitigations (Phase 6.1)
- ریسک: event quality پایین و attribution ناقص در migrationهای قدیمی.
  - کنترل: strict gate + backfill script + unit/integration evidence.

## Evidence (Phase 6.1)
- `tests/integration/test_phase6_1_rollout_attribution_payload.py`
- `tests/unit/scripts/test_phase6_1_backfill_rollout_attribution.py`

## Reality Findings (Phase 7)
- هر run ارزیابی اکنون trace manifest مستقل تولید می‌کند (`scenario_id -> run_id -> trace_id`).
- replay proof و trace manifest به‌عنوان artifact رسمی در `evals/results/` و `outputs/master_pipeline_evidence/` ثبت می‌شوند.

## What changed in Phase 7
- `src/aria/eval_harness/trace_manifest.py`
- `src/aria/eval_harness/runner.py` (wiring گزارش، replay proof، trace manifest)
- `scripts/ci/check_phase7_deterministic_replay.py` (diff artifact)
- artifactها:
  - `evals/results/*.trace_manifest.json`
  - `evals/results/*.replay_proof.json`
  - `outputs/master_pipeline_evidence/phase7_replay_diff.json`

## Risks / Mitigations (Phase 7)
- ریسک: replay mismatch بدون سیگنال واضح در CI.
  - کنترل: deterministic replay gate با خروجی diff artifact و fail-fast.
- ریسک: trace linkage ناقص برای triage post-incident.
  - کنترل: manifest اجباری per-run و نگاشت scenario-level.

## Evidence (Phase 7)
- `scripts/ci/check_phase7_deterministic_replay.py --repo-root . --manifest evals/golden/baseline_manifest.json --diff-out outputs/master_pipeline_evidence/phase7_replay_diff.json` => PASS.
- `tests/unit/eval_harness/test_trace_manifest.py` => PASS.

## Reality Findings (Phase 8)
- بسته‌ی observability فاز ۸ به‌صورت evidence-driven روی کد و عملیات کامل شد: telemetry contract، داشبوردهای عملیاتی، alertهای symptom-first، runbookهای triage و soak plan.
- همبستگی trace/metric/log در مرز API->Kafka->Redis/HITL->Teacher/Judge با قرارداد مستند و gate CI بررسی می‌شود.

## What changed in Phase 8
- اسناد:
  - Docs/observability/telemetry-contract.md
  - Docs/observability/dashboards.md
  - Docs/ops/{slo.md,alerting.md,run-debugging-playbook.md,quarantine-and-replay.md,incident-template.md,soak-plan.md}
  - Docs/ops/runbooks/*.md
- داشبوردها:
  - observability/dashboards/aria-*.json (6 داشبورد)
- Alert rules:
  - observability/alerts/phase8_alerts.yml
- Evidence:
  - observability/evidence/phase8/*
- کد instrumentation:
  - src/aria/core/reliability/metrics.py
  - src/aria/adapters/kafka/consumer.py
  - src/aria/core/reliability/ordered_retry.py
  - src/aria/core/teacher_judge/pipeline.py

## Risks / Mitigations (Phase 8)
- ریسک: نبود promtool در محیط local.
  - کنترل: lint ساختاری alert/rule linkage در scripts/ci/check_phase8_ops_gates.py + پیشنهاد افزودن promtool به image CI.
- ریسک: وابستگی alertها به exporter metricهای deployment.
  - کنترل: runbook deployment checklist و gate لینک runbook/dashboard.

## Evidence (Phase 8)
- 	ests/unit/scripts/test_phase8_ops_gate_scripts.py => PASS
- 	ests/unit/core/reliability/test_phase8_metrics.py => PASS
- 	ests/integration/test_phase8_trace_context_kafka_boundary.py => PASS
- 	ests/integration/test_phase8_metric_emission_sanity.py => PASS
- scripts/ci/check_telemetry_contract.py --repo-root . => PASS
- scripts/ci/check_phase8_ops_gates.py --repo-root . => PASS

## به‌روزرسانی هم‌راستا با Phase 9 (Journey/Perf/Attribution)
### Reality Findings
- قرارداد telemetry برای golden path با `journey_id`, `rollout_cohort`, `flag_set_version` اضافه شد.
- بودجه‌های perf و snapshot baseline به observability اضافه شد.

### What changed in Phase 9
- `Docs/product/golden_path_telemetry.md`
- `observability/perf/perf_budgets.json`
- `observability/perf/baseline_perf_snapshot.json`
- `scripts/ci/check_phase9_perf_budgets.py`

### Risks / Mitigations
- Risk: baseline فعلی contract-seeded است.
- Mitigation: برنامه جایگزینی با RUM/Lighthouse واقعی قبل launch.

### Code/Test References
- `evidence/phase9/perf_gate_result.json`
- `evidence/phase9/phase9_exec_04.log`

### Recommendations
- baseline perf را از حالت seeded به snapshot واقعی CI (Lighthouse/RUM) منتقل کنید و drift budget را به release blocker تبدیل کنید.
- attribution فاز 9 (`journey_id`, `rollout_cohort`, `flag_set_version`) را به dashboard مرکزی rollout health وصل کنید.

## به‌روزرسانی هم‌راستا با Phase 10 (Load/Soak Observability Pack)
### Reality Findings
- D1 observability baseline برای metrics/checksums/alert lint به evidence فاز10 اضافه شد.
- خروجی‌های Kafka/Redis/worker/load برای launch-readiness در `evidence/phase10/D1..D6` ثبت شدند.
- manifest checksum برای evidence فاز10 تولید شد.

### What changed in Phase 10
- `scripts/phase10/collect_observability_baseline.py`
- `scripts/phase10/run_phase10_profiles.py`
- `evidence/phase10/D1_metrics_snapshot.json`
- `evidence/phase10/D1_dashboards_checksums.json`
- `evidence/phase10/D1_alert_lint.json`
- `evidence/phase10/evidence_manifest.json`

### Risks / Mitigations
- Risk: داده‌های D3/D4 در این pass محلی، synthetic-safe هستند.
- Mitigation: همان schema خروجی برای اجرای staging با ابزار واقعی Kafka/Redis حفظ شد تا migration evidence بدون تغییر parser ممکن باشد.

### Recommendations
- برای production readiness نهایی، نمودارهای D3/D4 را به داشبوردهای موجود phase8 attach کنید.

### Code/Test References
- `evidence/phase10/D3_kafka_lag_timeseries.json`
- `evidence/phase10/D4_redis_latency_histogram.json`
- `evidence/phase10/phase10_gate_result.json`
