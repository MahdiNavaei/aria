"""Metrics endpoints for dashboard."""

from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel

from aria.adapters.redis import get_state_store
from aria.api.task_history import read_task_history_state
from aria.config import get_settings
from aria.core.mcp.endpoint import MCPResolveError, resolve_mcp_endpoint
from aria.core.resilience.checks import check_kafka, check_ollama
from aria.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter()
_last_mcp_health_status: str | None = None


class DashboardMetrics(BaseModel):
    """Dashboard metrics response."""

    tasks_today: int = 0
    tasks_delta: int = 0
    success_rate: float = 0.0
    success_delta: float = 0.0
    hitl_rate: float = 0.0
    hitl_delta: float = 0.0
    jobs_applied: int = 0
    jobs_delta: int = 0
    time_saved_minutes: int = 0


class WebVitalPayload(BaseModel):
    """Frontend web-vitals payload."""

    name: str
    value: float
    label: str | None = None
    id: str | None = None
    url: str | None = None
    timestamp: int | None = None


class SystemHealth(BaseModel):
    """System health status."""

    redis: str = "unknown"
    kafka: str = "unknown"
    qdrant: str = "unknown"
    api: str = "healthy"
    ollama: str = "unknown"
    mcp: str = "unknown"
    mcp_details: dict[str, Any] | None = None
    llm_brain: str = "unknown"
    llm_eye: str = "unknown"
    llm_coder: str = "unknown"
    ollama_missing_models: list[str] = []
    llm_adaptive_routing: str = "unknown"
    qlora_background_worker: str = "unknown"
    qlora_pending_runs: int = 0
    qlora_running_runs: int = 0


@router.get("/", response_model=DashboardMetrics)
async def get_metrics() -> DashboardMetrics:
    """Get dashboard metrics."""
    store = await _safe_state_store()

    # Try to get metrics from state store
    if store:
        metrics = await _store_cache_get(store, "metrics:dashboard")
        if isinstance(metrics, dict):
            return DashboardMetrics(**metrics)

    task_history = await read_task_history_state(store)

    # Calculate metrics from authoritative task history when available.
    history_total = len(task_history)
    tasks_today = 0
    successful = 0
    hitl_required = 0
    if history_total > 0:
        for task in task_history:
            timestamp = _task_history_timestamp(task)
            if timestamp and _is_today(timestamp):
                tasks_today += 1

            status = str(task.get("status", "")).strip().lower()
            if status in {"completed", "applied", "interview", "success"}:
                successful += 1

            if bool(task.get("hitl_pending")) or _has_hitl_response(task.get("hitl_response")):
                hitl_required += 1

        success_rate = successful / history_total * 100
        hitl_rate = hitl_required / history_total * 100
    else:
        success_rate = 0.0
        hitl_rate = 0.0

    # Calculate legacy job metrics as fallback and for job-specific cards.
    jobs_dir = Path(get_settings().job_apply.jobs_dir)
    jobs_applied = 0
    job_successful = 0
    job_hitl_required = 0

    if jobs_dir.exists():
        job_files = list(jobs_dir.glob("*.json"))
        jobs_applied = len(job_files)

        # Count by status and HITL requirement
        for job_file in job_files:
            data = _load_json_object(job_file)
            if data is None:
                continue
            status = data.get("status", "")
            if status in ("applied", "interview"):
                job_successful += 1
            # Check if HITL was required for this job
            if data.get("hitl_required") or data.get("hitl_count", 0) > 0:
                job_hitl_required += 1

    if history_total == 0:
        tasks_today = jobs_applied
        success_rate = (job_successful / jobs_applied * 100) if jobs_applied > 0 else 0
        hitl_rate = (job_hitl_required / jobs_applied * 100) if jobs_applied > 0 else 0

    # Try to get historical data for deltas
    tasks_delta = 0
    success_delta = 0.0
    hitl_delta = 0.0
    jobs_delta = 0

    if store:
        yesterday = await _store_cache_get(store, "metrics:yesterday")
        if isinstance(yesterday, dict):
            tasks_delta = tasks_today - _to_int(
                yesterday.get("tasks_today"),
                tasks_today,
                field_name="tasks_today",
            )
            success_delta = round(
                success_rate - _to_float(
                    yesterday.get("success_rate"),
                    success_rate,
                    field_name="success_rate",
                ),
                1,
            )
            hitl_delta = round(
                hitl_rate - _to_float(
                    yesterday.get("hitl_rate"),
                    hitl_rate,
                    field_name="hitl_rate",
                ),
                1,
            )
            jobs_delta = jobs_applied - _to_int(
                yesterday.get("jobs_applied"),
                jobs_applied,
                field_name="jobs_applied",
            )

    return DashboardMetrics(
        tasks_today=tasks_today,
        tasks_delta=tasks_delta,
        success_rate=round(success_rate, 1),
        success_delta=success_delta,
        hitl_rate=round(hitl_rate, 1),
        hitl_delta=hitl_delta,
        jobs_applied=jobs_applied,
        jobs_delta=jobs_delta,
        time_saved_minutes=jobs_applied * 15,  # Estimate 15 min per job
    )


@router.get("/health", response_model=SystemHealth)
async def get_system_health() -> SystemHealth:
    """Get system component health status."""
    health = SystemHealth()
    llm_settings = get_settings().llm.ollama.models

    # Check Redis
    try:
        store = await asyncio.wait_for(get_state_store(), timeout=1.0)
        if store:
            await asyncio.wait_for(store._execute("ping", retries=1), timeout=0.4)  # noqa: SLF001
            health.redis = "healthy"
    except Exception:  # noqa: BLE001
        health.redis = "unhealthy"

    # Check Kafka (lightweight socket-based health check)
    try:
        kafka_result = await asyncio.wait_for(check_kafka(), timeout=3.0)
        health.kafka = kafka_result.status.value
    except Exception:  # noqa: BLE001
        health.kafka = "unhealthy"

    # Check Qdrant
    try:
        from aria.adapters.qdrant import get_vector_store

        vs = await asyncio.wait_for(get_vector_store(), timeout=1.0)
        if vs:
            health.qdrant = "healthy"
    except Exception:  # noqa: BLE001
        health.qdrant = "unhealthy"

    # Check Ollama + runtime model probes
    try:
        ollama_result = await asyncio.wait_for(check_ollama(fast=True), timeout=4.0)
        health.ollama = ollama_result.status.value
        details = ollama_result.details or {}
        probe_results = details.get("probe_results", {}) if isinstance(details, dict) else {}
        if isinstance(probe_results, dict):
            if llm_settings.brain:
                health.llm_brain = str(probe_results.get(llm_settings.brain, "unknown"))
            if llm_settings.eye:
                health.llm_eye = str(probe_results.get(llm_settings.eye, "unknown"))
            if llm_settings.coder:
                health.llm_coder = str(probe_results.get(llm_settings.coder, "unknown"))
        missing = details.get("missing_models", []) if isinstance(details, dict) else []
        if isinstance(missing, list):
            health.ollama_missing_models = [str(item) for item in missing]
    except asyncio.TimeoutError:
        # Keep API responsive even when model probes are cold-starting.
        health.ollama = "degraded"
    except Exception:  # noqa: BLE001
        health.ollama = "unhealthy"

    # MCP connectivity
    try:
        from aria.core.mcp.client import get_mcp_client  # noqa: PLC0415

        mcp_client = get_mcp_client()
        mcp_snapshot = mcp_client.get_health_snapshot()
        health.mcp = str(mcp_snapshot.get("status", "unknown"))
        health.mcp_details = mcp_snapshot
        _log_mcp_transition(mcp_snapshot)
    except Exception:  # noqa: BLE001
        try:
            resolved = resolve_mcp_endpoint(settings=get_settings())
            endpoint = resolved.endpoint
            start_hint = resolved.start_command_hint
        except MCPResolveError as resolve_exc:
            endpoint = "stdio://cursor-mcp-server"
            start_hint = resolve_exc.hint
        health.mcp = "unhealthy"
        health.mcp_details = {
            "status": "disconnected",
            "last_check_timestamp": _now_iso(),
            "last_error_code": "MCP_PORT_CLOSED",
            "last_error_message": "MCP health check failed in backend.",
            "endpoint": endpoint,
            "resolved_endpoint": endpoint,
            "configured_endpoint": endpoint,
            "retry_hint": "Start MCP server and retry.",
            "start_command_hint": start_hint,
            "transport": "stdio",
            "last_mcp_tool_failure": None,
        }

    # Adaptive routing health
    try:
        adaptive_enabled = bool(get_settings().llm.adaptive_routing.enabled)
        health.llm_adaptive_routing = "enabled" if adaptive_enabled else "disabled"
    except Exception:  # noqa: BLE001
        health.llm_adaptive_routing = "unknown"

    # QLoRA worker and queue state
    qlora_state = _load_qlora_state()
    health.qlora_background_worker = qlora_state["worker_status"]
    health.qlora_pending_runs = qlora_state["pending_runs"]
    health.qlora_running_runs = qlora_state["running_runs"]

    return health


@router.post("/web-vitals")
async def post_web_vitals(payload: WebVitalPayload) -> dict[str, str]:
    """Ingest frontend web-vitals data (best-effort)."""
    logger.debug(
        "Web vital received",
        name=payload.name,
        value=payload.value,
        label=payload.label,
        page=payload.url,
    )
    return {"status": "ok"}


@router.get("/recent-tasks")
async def get_recent_tasks(limit: int = 10) -> list[dict[str, Any]]:
    """Get recent task executions."""
    store = await _safe_state_store()

    if store:
        sessions = await _store_cache_get(store, "sessions:recent")
        if isinstance(sessions, list):
            return [item for item in sessions if isinstance(item, dict)][:limit]

    task_history = await read_task_history_state(store)
    return [_task_history_recent_task(item) for item in task_history[:limit]]


async def _safe_state_store() -> Any | None:
    """Safely get state store with timeout."""
    try:
        return await asyncio.wait_for(get_state_store(), timeout=0.5)
    except Exception:  # noqa: BLE001
        return None


async def _store_cache_get(store: Any, key: str) -> Any | None:  # noqa: ANN401
    """Read from state store cache with backward-compatible fallback."""
    try:
        cache_get = getattr(store, "cache_get", None)
        if callable(cache_get):
            return await asyncio.wait_for(cache_get(key), timeout=0.3)

        legacy_get = getattr(store, "get", None)
        if callable(legacy_get):
            return await asyncio.wait_for(legacy_get(key), timeout=0.3)
    except Exception:  # noqa: BLE001
        return None
    return None




def _load_qlora_state() -> dict[str, Any]:
    """Best-effort QLoRA background state from config and runs file."""
    config_path = Path("config/qlora.yaml")
    worker_status = "unknown"
    worker_enabled: bool | None = None
    pending_runs = 0
    running_runs = 0

    try:
        import yaml  # noqa: PLC0415

        payload = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
        bg = payload.get("qlora", {}).get("background", {})
        if isinstance(bg, dict):
            worker_enabled = bool(bg.get("enabled", False))
            worker_status = "enabled" if worker_enabled else "disabled"
    except Exception:  # noqa: BLE001
        worker_status = "unknown"

    runs_path = Path("data/qlora/runs.json")
    try:
        if runs_path.exists():
            payload = json.loads(runs_path.read_text(encoding="utf-8"))
            if isinstance(payload, list):
                for item in payload:
                    if not isinstance(item, dict):
                        continue
                    status = str(item.get("status", "")).strip().lower()
                    if status in {"planned", "failed"}:
                        pending_runs += 1
                    elif status == "running":
                        running_runs += 1
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to load qlora runs state", path=str(runs_path), error=str(exc))

    runtime_worker = _detect_qlora_worker_process()
    if worker_enabled is True:
        if runtime_worker is True or running_runs > 0:
            worker_status = "running"
        elif pending_runs > 0 or runtime_worker is False:
            worker_status = "idle"
        else:
            worker_status = "enabled"
    elif worker_enabled is False:
        worker_status = "disabled"
    elif runtime_worker is True:
        worker_status = "running"

    return {
        "worker_status": worker_status,
        "pending_runs": pending_runs,
        "running_runs": running_runs,
    }


def _detect_qlora_worker_process() -> bool | None:
    """Best-effort detection of active QLoRA background worker process.

    Returns:
        True: worker process detected
        False: psutil available but no worker detected
        None: runtime detection unavailable
    """

    try:
        import psutil  # noqa: PLC0415
    except Exception:
        return None

    marker = "qlora_background_worker.py"
    try:
        for proc in psutil.process_iter(["cmdline"]):
            try:
                cmdline = proc.info.get("cmdline") or []
                if not cmdline:
                    continue
                joined = " ".join(str(item) for item in cmdline).lower()
                if marker in joined:
                    return True
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
            except Exception:
                continue
    except Exception:
        return None
    return False


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _parse_iso_datetime(value: Any) -> datetime | None:
    """Parse task-history timestamps without raising on malformed records."""
    if not value:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _task_history_timestamp(task: dict[str, Any]) -> datetime | None:
    return _parse_iso_datetime(task.get("updated_at")) or _parse_iso_datetime(task.get("created_at"))


def _is_today(timestamp: datetime) -> bool:
    return timestamp.astimezone(UTC).date() == datetime.now(UTC).date()


def _has_hitl_response(value: Any) -> bool:
    if isinstance(value, dict):
        return bool(value)
    return bool(str(value or "").strip())


def _task_history_recent_task(task: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": str(task.get("task_id") or task.get("session_id") or ""),
        "goal": str(task.get("goal") or ""),
        "status": str(task.get("status") or "unknown"),
        "started_at": str(task.get("created_at") or task.get("updated_at") or ""),
        "duration_minutes": 0,
        "domain": str(task.get("domain") or ""),
        "last_response": str(task.get("last_response") or ""),
        "evidence_bundle_ref": task.get("evidence_bundle_ref") if isinstance(task.get("evidence_bundle_ref"), dict) else None,
    }


def _log_mcp_transition(snapshot: dict[str, Any]) -> None:
    """Emit structured logs when MCP health state changes."""
    global _last_mcp_health_status  # noqa: PLW0603
    current = str(snapshot.get("status", "unknown"))
    if current == _last_mcp_health_status:
        return
    logger.info(
        "mcp_health_transition",
        previous_status=_last_mcp_health_status,
        current_status=current,
        error_code=snapshot.get("last_error_code"),
        endpoint=snapshot.get("endpoint"),
    )
    _last_mcp_health_status = current


def _load_json_object(path: Path) -> dict[str, Any] | None:
    """Best-effort JSON object loader with structured logging."""
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to parse metrics JSON file", path=str(path), error=str(exc))
        return None
    if not isinstance(payload, dict):
        logger.debug("Metrics JSON payload is not an object", path=str(path), payload_type=type(payload).__name__)
        return None
    return payload


def _to_int(value: Any, default: int, *, field_name: str) -> int:
    """Safely coerce values from cache payloads to int."""
    if value is None:
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        logger.debug("Invalid int in metrics cache payload", field=field_name, value=value)
        return default


def _to_float(value: Any, default: float, *, field_name: str) -> float:
    """Safely coerce values from cache payloads to float."""
    if value is None:
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        logger.debug("Invalid float in metrics cache payload", field=field_name, value=value)
        return default
