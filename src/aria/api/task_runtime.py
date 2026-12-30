"""Shared task execution runtime to prevent REST/WS drift."""

from __future__ import annotations

import asyncio
import inspect
from dataclasses import dataclass
from typing import Any, Awaitable, Callable

from aria.core.brain.runtime_preferences import build_runtime_user_preferences
from aria.core.mcp.task_bootstrap import MCPTaskBootstrapResult, format_mcp_unavailable_message
from aria.core.task_scope import task_runtime_scope
from aria.utils.logging import get_logger
from aria.utils.net import extract_domains

logger = get_logger(__name__)

_CURSOR_KEYWORDS = (
    "code",
    "coding",
    "repo",
    "git",
    "commit",
    "debug",
    "cursor",
    "terminal",
    "refactor",
    "کد",
    "گیت",
    "کامیت",
    "دیباگ",
    "ترمینال",
)
_JOB_KEYWORDS = (
    "job",
    "apply",
    "resume",
    "linkedin",
    "cover letter",
    "indeed",
    "کاریابی",
    "اپلای",
    "رزومه",
    "لینکدین",
)
_WEB_HINTS = (
    "http",
    "https",
    "url",
    "website",
    "web",
    "browser",
    "وب",
    "وبسایت",
    "صفحه",
)
_NON_TERMINAL_OUTCOMES = {"running", "idle", "paused"}


EnsureMCPReadyFn = Callable[..., Awaitable[MCPTaskBootstrapResult]]
GetBrainFn = Callable[[], Any]  # may return awaitable BrainHandle or a concrete brain in tests
GetStateStoreFn = Callable[[], Awaitable[Any]]


@dataclass(frozen=True, slots=True)
class TaskDependencyResult:
    """Dependency readiness for one task run."""

    ok: bool
    error: str | None
    error_code: str | None
    bootstrap: MCPTaskBootstrapResult | None


@dataclass(frozen=True, slots=True)
class TaskRunPreparation:
    """Prepared execution context before brain.run."""

    ready: bool
    brain: Any | None  # noqa: ANN401
    runtime_user_preferences: dict[str, Any] | None
    error: str | None
    error_code: str | None
    dependency_result: TaskDependencyResult | None


@dataclass(frozen=True, slots=True)
class TaskRunOutcome:
    """Normalized task execution outcome."""

    status: str
    error: str | None
    error_code: str | None
    final_state: dict[str, Any]
    forced_terminal: bool


def _clean_str(value: Any) -> str | None:  # noqa: ANN401
    text = str(value or "").strip()
    return text or None


def normalize_runtime_task_status(status: Any) -> str:  # noqa: ANN401
    """Normalize raw brain/task status into shared canonical status values."""
    raw = str(getattr(status, "value", status) or "").strip().lower()
    if raw in {"pending", "planning", "executing", "running", "submitted", "queued"}:
        return "running"
    if raw in {"waiting_human", "blocked"}:
        return "blocked"
    if raw in {"completed"}:
        return "completed"
    if raw in {"failed"}:
        return "failed"
    if raw in {"cancelled", "stopped"}:
        return "cancelled"
    if raw in {"paused"}:
        return "paused"
    if raw in {"idle"}:
        return "idle"
    return "running"


def map_status_for_task_store(status: Any) -> str:  # noqa: ANN401
    """Map canonical status to REST task-store status contract."""
    normalized = normalize_runtime_task_status(status)
    if normalized == "cancelled":
        return "stopped"
    if normalized in {"running", "blocked", "completed", "failed", "paused"}:
        return normalized
    return "running"


def map_status_for_ws_ui(status: Any) -> str:  # noqa: ANN401
    """Map canonical status to websocket UI status contract."""
    normalized = normalize_runtime_task_status(status)
    if normalized in {"running", "blocked", "completed", "failed", "paused", "cancelled", "idle"}:
        return normalized
    return "running"


def finalize_brain_run_outcome(final_state: dict[str, Any] | None) -> TaskRunOutcome:
    """Force terminal outcomes so REST and WS cannot diverge on non-terminal returns."""
    state = dict(final_state or {})
    normalized = normalize_runtime_task_status(state.get("task_status", "failed"))
    error = _clean_str(state.get("error"))
    error_code = _clean_str(state.get("error_code"))
    forced_terminal = False
    status = normalized

    if normalized in _NON_TERMINAL_OUTCOMES:
        status = "failed"
        forced_terminal = True
        error = error or "non_terminal_final_state"
        error_code = error_code or "executor_no_terminal_state"

    return TaskRunOutcome(
        status=status,
        error=error,
        error_code=error_code,
        final_state=state,
        forced_terminal=forced_terminal,
    )


def task_result_state_fields(final_state: dict[str, Any] | None) -> dict[str, Any]:
    """Return the bounded durable result fields safe for API/UI task state."""
    state = dict(final_state or {})
    fields: dict[str, Any] = {}
    last_response = _clean_str(state.get("last_response"))
    if last_response:
        fields["last_response"] = last_response
    demo_result = state.get("demo_result")
    if isinstance(demo_result, dict):
        fields["result"] = dict(demo_result)
    last_result = state.get("last_result")
    if isinstance(last_result, dict) and isinstance(last_result.get("evidence_bundle_ref"), dict):
        fields["evidence_bundle_ref"] = dict(last_result["evidence_bundle_ref"])
    return fields


async def _stop_requested(
    *,
    session_id: str,
    get_state_store_fn: GetStateStoreFn | None,
) -> bool:
    if get_state_store_fn is None:
        from aria.adapters.redis import get_state_store as get_state_store_fn  # noqa: PLC0415

    try:
        store = await asyncio.wait_for(get_state_store_fn(), timeout=0.5)
        return bool(await asyncio.wait_for(store.get_flag(f"stop:{session_id}"), timeout=0.5))
    except Exception as exc:  # noqa: BLE001
        logger.debug("Stop flag unavailable", session_id=session_id, error=str(exc))
        return False


def _cancel_for_stop(outcome: TaskRunOutcome) -> TaskRunOutcome:
    state = dict(outcome.final_state or {})
    state["task_status"] = "cancelled"
    state["error"] = "stop_requested"
    state["error_code"] = "stop_requested"
    return TaskRunOutcome(
        status="cancelled",
        error="stop_requested",
        error_code="stop_requested",
        final_state=state,
        forced_terminal=False,
    )


async def resolve_task_domain(goal: str, requested_domain: str | None) -> str:
    """Resolve task domain consistently for both REST and WebSocket entrypoints."""
    normalized = str(requested_domain or "").strip().lower()
    if normalized == "generic":
        return "generic"
    if normalized and normalized != "auto":
        return normalized

    try:
        from aria.core.router.task_router import Domain, get_task_router  # noqa: PLC0415

        routed = await get_task_router().route_task(goal)
        routed_value = routed.value if isinstance(routed, Domain) else str(routed)
        routed_text = str(routed_value or "").strip().lower()
        if routed_text:
            if routed_text == "desktop" and _is_job_apply_goal(goal):
                return "job_apply"
            return routed_text
    except Exception as exc:  # noqa: BLE001
        logger.debug("Domain auto-routing failed, using fallback", error=str(exc))

    return _fallback_domain_from_goal(goal)


def _is_job_apply_goal(goal: str) -> bool:
    text = str(goal or "").lower()
    if extract_domains(text):
        return True
    if any(keyword in text for keyword in _JOB_KEYWORDS):
        return True
    return any(keyword in text for keyword in _WEB_HINTS)


def _fallback_domain_from_goal(goal: str) -> str:
    text = str(goal or "").lower()
    if any(keyword in text for keyword in _CURSOR_KEYWORDS):
        return "cursor"
    if _is_job_apply_goal(text):
        return "job_apply"
    return "desktop"


async def ensure_task_dependencies(
    *,
    domain: str,
    user_preferences: dict[str, Any] | None,
    ensure_mcp_ready_for_task_fn: EnsureMCPReadyFn,
) -> TaskDependencyResult:
    """Ensure external task dependencies (currently MCP) in one shared place."""
    bootstrap = await ensure_mcp_ready_for_task_fn(
        domain=domain,
        user_preferences=user_preferences,
    )
    if bootstrap.required and not bootstrap.connected:
        diagnostics = dict(bootstrap.diagnostics or {})
        return TaskDependencyResult(
            ok=False,
            error=format_mcp_unavailable_message(bootstrap),
            error_code=str(diagnostics.get("last_error_code") or "MCP_PORT_CLOSED"),
            bootstrap=bootstrap,
        )
    return TaskDependencyResult(ok=True, error=None, error_code=None, bootstrap=bootstrap)


async def _resolve_brain(
    *,
    get_brain_fn: GetBrainFn,
    get_brain_timeout_seconds: float | None,
) -> Any:  # noqa: ANN401
    candidate = get_brain_fn()
    if inspect.isawaitable(candidate):
        awaitable_candidate = candidate
        if get_brain_timeout_seconds is not None and get_brain_timeout_seconds > 0:
            return await asyncio.wait_for(awaitable_candidate, timeout=get_brain_timeout_seconds)
        return await awaitable_candidate
    return candidate


async def prepare_task_execution(
    *,
    domain: str,
    user_preferences: dict[str, Any] | None,
    ensure_mcp_ready_for_task_fn: EnsureMCPReadyFn,
    get_brain_fn: GetBrainFn,
    get_brain_timeout_seconds: float | None = None,
    dependencies_ready: bool = False,
) -> TaskRunPreparation:
    """Prepare one task run using shared dependency/bootstrap logic."""
    dependency_result: TaskDependencyResult | None = None
    if not dependencies_ready:
        dependency_result = await ensure_task_dependencies(
            domain=domain,
            user_preferences=user_preferences,
            ensure_mcp_ready_for_task_fn=ensure_mcp_ready_for_task_fn,
        )
        if not dependency_result.ok:
            return TaskRunPreparation(
                ready=False,
                brain=None,
                runtime_user_preferences=None,
                error=dependency_result.error,
                error_code=dependency_result.error_code,
                dependency_result=dependency_result,
            )

    runtime_user_preferences = build_runtime_user_preferences(user_preferences)
    try:
        brain = await _resolve_brain(
            get_brain_fn=get_brain_fn,
            get_brain_timeout_seconds=get_brain_timeout_seconds,
        )
    except asyncio.TimeoutError:
        return TaskRunPreparation(
            ready=False,
            brain=None,
            runtime_user_preferences=runtime_user_preferences,
            error="Worker did not accept run in time.",
            error_code="executor_start_timeout",
            dependency_result=dependency_result,
        )
    except Exception as exc:  # noqa: BLE001
        return TaskRunPreparation(
            ready=False,
            brain=None,
            runtime_user_preferences=runtime_user_preferences,
            error=str(exc),
            error_code="executor_start_failed",
            dependency_result=dependency_result,
        )

    return TaskRunPreparation(
        ready=True,
        brain=brain,
        runtime_user_preferences=runtime_user_preferences,
        error=None,
        error_code=None,
        dependency_result=dependency_result,
    )


async def execute_prepared_task(
    *,
    preparation: TaskRunPreparation,
    goal: str,
    domain: str,
    session_id: str,
    user_id: str = "default",
    get_state_store_fn: GetStateStoreFn | None = None,
) -> TaskRunOutcome:
    """Execute brain.run from a prepared runtime context."""
    if not preparation.ready or preparation.brain is None:
        return TaskRunOutcome(
            status="failed",
            error=preparation.error or "task_preparation_failed",
            error_code=preparation.error_code or "task_preparation_failed",
            final_state={},
            forced_terminal=True,
        )

    if await _stop_requested(session_id=session_id, get_state_store_fn=get_state_store_fn):
        return _cancel_for_stop(
            TaskRunOutcome(
                status="cancelled",
                error=None,
                error_code=None,
                final_state={},
                forced_terminal=False,
            ),
        )

    try:
        async with task_runtime_scope(session_id, user_id):
            final_state = await preparation.brain.run(
                goal=goal,
                domain=domain,
                session_id=session_id,
                user_id=user_id,
                user_preferences=preparation.runtime_user_preferences,
            )
    except Exception as exc:  # noqa: BLE001
        return TaskRunOutcome(
            status="failed",
            error=str(exc),
            error_code="brain_run_failed",
            final_state={},
            forced_terminal=True,
        )
    outcome = finalize_brain_run_outcome(final_state if isinstance(final_state, dict) else {})
    if await _stop_requested(session_id=session_id, get_state_store_fn=get_state_store_fn):
        return _cancel_for_stop(outcome)
    return outcome


async def run_task_execution(
    *,
    goal: str,
    domain: str,
    session_id: str,
    user_id: str,
    user_preferences: dict[str, Any] | None,
    ensure_mcp_ready_for_task_fn: EnsureMCPReadyFn,
    get_brain_fn: GetBrainFn,
    get_brain_timeout_seconds: float | None = None,
) -> TaskRunOutcome:
    """Prepare + execute shared task runtime in one call."""
    preparation = await prepare_task_execution(
        domain=domain,
        user_preferences=user_preferences,
        ensure_mcp_ready_for_task_fn=ensure_mcp_ready_for_task_fn,
        get_brain_fn=get_brain_fn,
        get_brain_timeout_seconds=get_brain_timeout_seconds,
        dependencies_ready=False,
    )
    return await execute_prepared_task(
        preparation=preparation,
        goal=goal,
        domain=domain,
        session_id=session_id,
        user_id=user_id,
    )
