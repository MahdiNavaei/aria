"""ARIA FastAPI application."""

from __future__ import annotations

import asyncio
import os
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Any

from fastapi import Depends, FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware

from aria import __version__
from aria.api.auth import require_admin_principal, require_principal
from aria.api.middleware import CorrelationMiddleware
from aria.api.middleware.metrics import MetricsMiddleware
from aria.api.routes import (
    alerts,
    auth,
    analytics,
    artifacts,
    audit,
    features,
    health,
    hitl,
    jobs,
    mcp,
    metrics,
    outcomes,
    profiles,
    stt,
    tasks,
    user_context,
    warmup,
)
from aria.api.routes import data_governance as data_governance_routes
from aria.api.routes import dev_tools as dev_tools_routes
from aria.api.routes import failures as failure_routes
from aria.api.routes import inspector as inspector_routes
from aria.api.routes import integrations as integration_routes
from aria.api.routes import latency as latency_routes
from aria.api.routes import replay as replay_routes
from aria.api.routes import shadow_admissions as shadow_admission_routes
from aria.api.routes import teacher as teacher_routes
from aria.api.websocket.server import app as ws_app
from aria.config import get_settings
from aria.core.hand.remote_runner import enforce_remote_runner_startup_policy
from aria.core.learning_artifacts.sandbox_probe import run_sandbox_enforcement_probe
from aria.hitl.timeout_worker import start_hitl_timeout_worker, stop_hitl_timeout_worker
from aria.observability.prometheus import generate_metrics, setup_info
from aria.utils.logging import get_logger

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

logger = get_logger(__name__)

_root_settings = get_settings()
settings = _root_settings.api


def _build_cors_runtime_config(*, env_name: str, cors_settings: Any) -> dict[str, Any]:  # noqa: ANN401
    """Build CORS runtime config with safe defaults and misconfiguration guardrails."""
    origins = list(cors_settings.origins or ["*"])
    allow_credentials = bool(getattr(cors_settings, "allow_credentials", True))
    allow_methods = list(getattr(cors_settings, "allow_methods", ["*"]) or ["*"])
    allow_headers = list(getattr(cors_settings, "allow_headers", ["*"]) or ["*"])
    origin_regex = getattr(cors_settings, "origin_regex", None)
    unsafe_policy_mode = str(
        getattr(cors_settings, "unsafe_policy_mode", "prod_fail_dev_safe") or "prod_fail_dev_safe",
    ).strip().lower()

    has_wildcard_origin = any(str(origin).strip() == "*" for origin in origins)
    if has_wildcard_origin and allow_credentials:
        if unsafe_policy_mode == "always_fail":
            msg = "Unsafe CORS config: wildcard origin cannot be combined with credentials."
            raise RuntimeError(msg)
        if (
            unsafe_policy_mode == "prod_fail_dev_safe"
            and str(env_name).strip().lower() == "production"
        ):
            msg = "Unsafe CORS config in production: wildcard origin with credentials is forbidden."
            raise RuntimeError(msg)

        allow_credentials = False
        logger.warning(
            "Unsafe CORS config auto-corrected",
            reason="wildcard_origin_with_credentials",
            env=env_name,
            unsafe_policy_mode=unsafe_policy_mode,
        )

    return {
        "allow_origins": origins,
        "allow_origin_regex": origin_regex,
        "allow_credentials": allow_credentials,
        "allow_methods": allow_methods,
        "allow_headers": allow_headers,
    }


def _run_phase6_1_startup_hardening_checks() -> None:
    """Run startup hardening checks that must fail closed in staging/production."""
    enforce_remote_runner_startup_policy(settings_obj=_root_settings)
    probe = run_sandbox_enforcement_probe(environment=_root_settings.env)
    if not probe.passed:
        enforce_envs = {
            item.strip().lower()
            for item in _root_settings.learning_artifacts.sandbox_probe.enforce_in_envs
            if str(item).strip()
        }
        if str(_root_settings.env or "").strip().lower() in enforce_envs:
            msg = (
                "Phase6.1 startup hardening failed: sandbox probe did not pass. "
                f"reason={probe.reason_code}"
            )
            raise RuntimeError(msg)
    logger.info(
        "Phase6.1 startup hardening checks completed",
        sandbox_probe_reason=probe.reason_code,
        sandbox_probe_passed=probe.passed,
    )


def _should_run_startup_llm_warmup() -> bool:
    if os.getenv("PYTEST_CURRENT_TEST"):
        return False
    try:
        from aria.core.llm.warmup import should_run_startup_warmup  # noqa: PLC0415

        return should_run_startup_warmup(env_name=_root_settings.env)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Startup LLM warmup gating check failed", error=str(exc))
        return False


async def _run_startup_llm_warmup() -> None:
    try:
        from aria.core.llm.warmup import warmup_from_settings  # noqa: PLC0415

        await warmup_from_settings()
    except Exception as exc:  # noqa: BLE001
        logger.warning("Startup LLM warmup failed", error=str(exc))


@asynccontextmanager
async def _lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Manage startup and shutdown of background workers."""
    _run_phase6_1_startup_hardening_checks()
    worker_task = start_hitl_timeout_worker(run_mode="api")
    warmup_task: asyncio.Task[Any] | None = None
    if _should_run_startup_llm_warmup():
        startup_warmup = _root_settings.llm.ollama.startup_warmup
        logger.info(
            "Startup LLM warmup scheduled",
            block_startup=startup_warmup.block_startup,
            include_embedding=startup_warmup.include_embedding,
            include_stt=startup_warmup.include_stt,
        )
        if startup_warmup.block_startup:
            await _run_startup_llm_warmup()
        else:
            warmup_task = asyncio.create_task(_run_startup_llm_warmup())
    try:
        yield
    finally:
        stop_hitl_timeout_worker()
        if warmup_task is not None and not warmup_task.done():
            warmup_task.cancel()
            try:
                await warmup_task
            except asyncio.CancelledError:
                pass
            except Exception as exc:  # noqa: BLE001
                logger.warning("Startup LLM warmup cancellation failed", error=str(exc))
        if worker_task is not None and not worker_task.done():
            worker_task.cancel()
            try:
                await worker_task
            except asyncio.CancelledError:
                pass
            except Exception as exc:  # noqa: BLE001
                logger.warning("HITL timeout worker cancellation failed", error=str(exc))


app = FastAPI(
    title="ARIA API",
    description="Adaptive Reasoning & Intelligent Automation API",
    version=__version__,
    lifespan=_lifespan,
)

# ---------------------------------------------------------------------------
# Middleware
# ---------------------------------------------------------------------------

if settings.cors.enabled:
    cors_runtime = _build_cors_runtime_config(
        env_name=_root_settings.env,
        cors_settings=settings.cors,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_runtime["allow_origins"],
        allow_origin_regex=cors_runtime["allow_origin_regex"],
        allow_credentials=cors_runtime["allow_credentials"],
        allow_methods=cors_runtime["allow_methods"],
        allow_headers=cors_runtime["allow_headers"],
    )

app.add_middleware(CorrelationMiddleware)
app.add_middleware(MetricsMiddleware)

# ---------------------------------------------------------------------------
# OpenTelemetry
# ---------------------------------------------------------------------------

try:
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
except ImportError as exc:
    logger.info(
        "OpenTelemetry instrumentation disabled",
        reason="dependency_missing",
        error=str(exc),
    )
else:
    try:
        FastAPIInstrumentor.instrument_app(app)
        logger.info("OpenTelemetry FastAPI instrumentation enabled")
    except Exception as exc:  # noqa: BLE001
        logger.warning("OpenTelemetry instrumentation failed", error=str(exc))

# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

app.include_router(health.router, prefix="/health", tags=["Health"])
app.include_router(tasks.router, prefix="/api/tasks", tags=["Tasks"], dependencies=[Depends(require_principal)])
app.include_router(profiles.router, prefix="/api/profiles", tags=["Profiles"], dependencies=[Depends(require_principal)])
app.include_router(jobs.router, prefix="/api/jobs", tags=["Jobs"], dependencies=[Depends(require_principal)])
app.include_router(metrics.router, prefix="/api/metrics", tags=["Metrics"], dependencies=[Depends(require_principal), Depends(require_admin_principal)])
app.include_router(features.router, prefix="/api", tags=["Feature Flags"], dependencies=[Depends(require_principal), Depends(require_admin_principal)])
app.include_router(analytics.router, prefix="/api/analytics", tags=["Analytics"], dependencies=[Depends(require_principal), Depends(require_admin_principal)])
app.include_router(alerts.router, prefix="/api", tags=["Alerts"], dependencies=[Depends(require_principal), Depends(require_admin_principal)])
app.include_router(data_governance_routes.router, prefix="/api", tags=["Data Governance"], dependencies=[Depends(require_principal), Depends(require_admin_principal)])
app.include_router(latency_routes.router, prefix="/api", tags=["Latency Budget"], dependencies=[Depends(require_principal), Depends(require_admin_principal)])
app.include_router(inspector_routes.router, prefix="/api", tags=["Why NOT Inspector"], dependencies=[Depends(require_principal), Depends(require_admin_principal)])
app.include_router(replay_routes.router, prefix="/api", tags=["Replay"], dependencies=[Depends(require_principal), Depends(require_admin_principal)])
app.include_router(shadow_admission_routes.router, prefix="/api", tags=["Shadow Admissions"], dependencies=[Depends(require_principal), Depends(require_admin_principal)])
app.include_router(failure_routes.router, prefix="/api", tags=["Failures"], dependencies=[Depends(require_principal), Depends(require_admin_principal)])
app.include_router(artifacts.router, prefix="/api", tags=["Artifacts"], dependencies=[Depends(require_principal), Depends(require_admin_principal)])
app.include_router(audit.router, prefix="/api", tags=["Audit Trail"], dependencies=[Depends(require_principal), Depends(require_admin_principal)])
app.include_router(outcomes.router, prefix="/api", tags=["Outcomes"], dependencies=[Depends(require_principal), Depends(require_admin_principal)])
app.include_router(user_context.router, prefix="/api", tags=["User Context"], dependencies=[Depends(require_principal)])
app.include_router(teacher_routes.router, prefix="/api", tags=["Teacher"], dependencies=[Depends(require_principal), Depends(require_admin_principal)])
app.include_router(stt.router, prefix="/api", tags=["STT"], dependencies=[Depends(require_principal)])
app.include_router(mcp.router, prefix="/api", tags=["MCP"], dependencies=[Depends(require_principal), Depends(require_admin_principal)])
app.include_router(integration_routes.router, prefix="/api", tags=["Integrations"], dependencies=[Depends(require_principal), Depends(require_admin_principal)])
app.include_router(dev_tools_routes.router, prefix="/api", tags=["Dev Tools"], dependencies=[Depends(require_principal), Depends(require_admin_principal)])
app.include_router(warmup.router, prefix="/api/warmup", tags=["Warmup"], dependencies=[Depends(require_principal), Depends(require_admin_principal)])
app.include_router(hitl.router, prefix="/api/hitl", tags=["HITL"], dependencies=[Depends(require_principal)])
app.include_router(auth.router, prefix="/api/auth", tags=["Auth"], dependencies=[Depends(require_principal)])

app.mount("/ws", ws_app)


# ---------------------------------------------------------------------------
# Prometheus /metrics endpoint
# ---------------------------------------------------------------------------


@app.get("/metrics", include_in_schema=False, dependencies=[Depends(require_principal), Depends(require_admin_principal)])
async def prometheus_metrics() -> Response:
    """Prometheus scrape endpoint."""
    body, content_type = generate_metrics()
    return Response(content=body, media_type=content_type)


# ---------------------------------------------------------------------------
# Root
# ---------------------------------------------------------------------------


@app.get("/")
async def root() -> dict[str, str]:
    """Root endpoint."""
    return {"name": "ARIA API", "version": __version__}


# ---------------------------------------------------------------------------
# Startup hook (called when the module is first loaded)
# ---------------------------------------------------------------------------

setup_info()
