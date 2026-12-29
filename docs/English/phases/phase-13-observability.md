---
title: "Phase 13: API & Observability"
version: v1
date: "2026-02-04"
status: pending
priority: medium
---

# Phase 13: API & Observability (Monitoring Completion)

## 🎯 Phase Goal

Complete missing API and Observability parts:
- **Prometheus Metrics Endpoint** (`/metrics`) in standard format
- **Correlation ID Middleware** for request tracking
- **OpenTelemetry FastAPI Instrumentation**
- **Startup Configuration** for logging and tracing
- **Health Check Enhancement**

> ⚠️ **Current Status:** Logging and tracing are set up but integration is incomplete.

## 📋 Prerequisites and Setup

### Required Python Packages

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

### Required config files

```yaml
# config/observability.yaml
observability:
  # Logging
  logging:
    level: info
    format: json  # json or console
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
# Add to .env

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

### Files that change

```
WorkFinder/
├── src/aria/
│   ├── api/
│   │   ├── main.py             # + startup events, middleware
│   │   ├── middleware/         # ← new
│   │   │   ├── __init__.py
│   │   │   ├── correlation.py  # Correlation ID middleware
│   │   │   └── metrics.py      # Metrics middleware
│   │   └── routes/
│   │       └── metrics.py      # ← new (Prometheus endpoint)
│   └── utils/
│       ├── logging.py          # updated
│       └── tracing.py          # updated
├── config/
│   └── observability.yaml      # ← new
└── .env
```

## 🔗 Reference Projects for This Phase

| Project | Type | Purpose |
|-------|-----|--------|
| **prometheus-client** | 📥 pip install | Prometheus metrics library |
| **prometheus-fastapi-instrumentator** | 📥 pip install | Auto-instrument FastAPI |
| **OpenTelemetry** | 📥 pip install | Distributed tracing |

---

## Step 1: Prometheus Metrics Endpoint

### Description
Add `/metrics` endpoint with Prometheus format.

### Tasks
1. Create custom metrics
2. Endpoint for scrape
3. Auto-instrumentation

### Codex Prompt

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

## Step ۲: Correlation ID Middleware

### Description
Middleware for tracking requests with correlation ID.

### Tasks
1. Extract/Generate correlation ID
2. Propagate to context
3. Add to responses

### Codex Prompt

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

## Step 3: OpenTelemetry Instrumentation

### Description
Full OpenTelemetry integration with FastAPI.

### Tasks
1. Auto-instrument FastAPI
2. Custom spans
3. Context propagation

### Codex Prompt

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

## Step 4: Update API Main with Startup Events

### Description
Add startup events to initialize logging and tracing.

### Tasks
1. Startup event handler
2. Middleware registration
3. Router mounting

### Codex Prompt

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

## Step 5: Enhanced Health Checks

### Description
Improve health checks by verifying all services.

### Tasks
1. Liveness probe
2. Readiness probe
3. Detailed health endpoint

### Codex Prompt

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

## ✅ Phase 13 Completion Checklist

- [ ] `/metrics` endpoint works with Prometheus format
- [ ] Custom metrics (tasks, steps, models) recorded
- [ ] CorrelationMiddleware propagates trace_id and session_id
- [ ] Headers added to response
- [ ] OpenTelemetry FastAPI instrumented
- [ ] Spans created for requests
- [ ] Startup events configure logging and tracing
- [ ] Health checks verify all services
- [ ] `/health/live` and `/health/ready` work
- [ ] Tests pass

---

## 📎 Phase Outputs

```
src/aria/api/
├── main.py                     # + lifespan, middleware
├── middleware/
│   ├── __init__.py
│   └── correlation.py          # new
└── routes/
    ├── health.py               # updated
    └── metrics.py              # new

src/aria/utils/
├── logging.py                  # updated
└── tracing.py                  # updated

config/
└── observability.yaml          # new
```

---

## ➡️ Next Phase

[Phase 14: Artifact Store & Schemas](phase-14-artifacts.md)
