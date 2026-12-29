"""LangGraph assembly for ARIA Brain."""

from __future__ import annotations

import asyncio
import os
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast
from uuid import uuid4

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph

if TYPE_CHECKING:
    from langgraph.checkpoint.base import BaseCheckpointSaver

from aria.core.brain.nodes.executor import ExecutorNode
from aria.core.brain.nodes.hitl import HITLNode
from aria.core.brain.nodes.observer import ObserverNode
from aria.core.brain.nodes.planner import PlannerNode
from aria.core.brain.controlled_demo import enforce_controlled_page_title_completion
from aria.core.brain.coordination import (
    LoopBudget,
    LoopGuard,
    apply_guardrail_failure,
)
from aria.core.brain.postconditions import infer_expected_artifacts, verify_expected_artifacts
from aria.core.brain.nodes.reasoner import ReasonerNode
from aria.core.brain.state import AgentState, TaskStatus, create_initial_state, serialize_state
from aria.core.resilience import get_resilience_config
from aria.core.resilience.checkpoint import get_checkpoint_manager
from aria.utils.events import event_context
from aria.utils.logging import ensure_utf8_stdio, get_logger
from aria.utils.net import extract_domains
from aria.utils.paths import next_run_output_dir

logger = get_logger(__name__)
_sqlite_checkpoint_cm: Any | None = None
_async_sqlite_checkpointer: Any | None = None


def _normalize_route(route: str, *, allowed: set[str], fallback: str) -> str:
    """Guard conditional routing against unexpected branch keys."""
    candidate = str(route or "").strip().lower()
    if candidate in allowed:
        return candidate
    logger.warning(
        "Brain route normalization fallback",
        candidate=candidate,
        fallback=fallback,
        allowed=sorted(allowed),
    )
    return fallback


def _guarded_should_continue(
    state: AgentState,
    *,
    allowed: set[str],
    fallback: str,
) -> str:
    """Execute should_continue with guarded fallback."""
    try:
        route = should_continue(state)
    except Exception as exc:  # noqa: BLE001
        logger.warning("should_continue failed, using fallback", error=str(exc), fallback=fallback)
        return fallback
    return _normalize_route(route, allowed=allowed, fallback=fallback)


def _guarded_after_reasoner(
    state: AgentState,
    *,
    allowed: set[str],
    fallback: str,
) -> str:
    """Execute reasoner routing with guarded fallback."""
    try:
        route = after_reasoner(state)
    except Exception as exc:  # noqa: BLE001
        logger.warning("after_reasoner failed, using fallback", error=str(exc), fallback=fallback)
        return fallback
    return _normalize_route(route, allowed=allowed, fallback=fallback)


def _terminal_event_response(state: AgentState) -> str:
    """Return a telemetry-safe copy; keep full evidence on the owner task result."""
    from aria.core.events.validator import EventValidator
    from aria.core.safety.pii_handler import PIIHandler

    text = str(state.get("last_response") or "").strip()
    demo = state.get("demo_result")
    if isinstance(demo, dict) and isinstance(demo.get("evidence"), str) and demo["evidence"]:
        text = text.replace(demo["evidence"], "[evidence available in task result]")
    # Match the event validator exactly. A raw phone/ID/secret is not permitted
    # in the shared event stream, even if it appeared in an otherwise valid reply.
    patterns = [pattern for pattern, _ in EventValidator.PII_PATTERNS]
    patterns.extend(PIIHandler.PATTERNS.values())
    for pattern in patterns:
        text = re.sub(pattern, "[REDACTED]", text, flags=re.IGNORECASE)
    return text


def _enforce_completion_postconditions(state: AgentState) -> AgentState:
    """Apply completion post-conditions and downgrade invalid completion to FAILED."""
    status = state.get("task_status")
    if status != TaskStatus.COMPLETED:
        return state

    state = enforce_controlled_page_title_completion(state)
    if state.get("task_status") != TaskStatus.COMPLETED:
        return state

    verification = verify_expected_artifacts(state.get("expected_artifacts") or [])
    if verification.ok:
        return state

    updated = dict(state)
    updated["task_status"] = TaskStatus.FAILED
    updated["error"] = verification.message or "missing_output_artifact"
    updated["error_code"] = verification.code or "missing_output_artifact"
    updated["error_details"] = verification.to_error_details()
    updated["failed_steps"] = int(updated.get("failed_steps", 0) or 0) + 1
    attempt_summaries = list(updated.get("attempt_summaries") or [])
    attempt_summaries.append(
        {
            "attempt": int(updated.get("plan_attempts", 0) or 0),
            "failed_step_id": "postcondition.expected_artifacts",
            "failed_capability": "brain.verify_expected_artifacts",
            "error": updated["error"],
            "error_signature": updated["error_code"],
            "first_actions": [],
            "first_action_fingerprints": [],
            "retrieved_lessons_count": 0,
            "past_lessons_consulted": [],
            "lesson_stored_id": None,
            "screenshot_path": None,
            "ts": int(datetime.now(UTC).timestamp()),
        },
    )
    updated["attempt_summaries"] = attempt_summaries
    learning_path = str(updated.get("learning_events_path") or "").strip()
    if learning_path:
        try:
            from aria.core.learning.lessons import append_learning_event  # noqa: PLC0415

            append_learning_event(
                path=learning_path,
                payload={
                    "type": "postcondition_failure",
                    "error_code": updated["error_code"],
                    "message": updated["error"],
                    "expected_artifacts": list(verification.expected_paths),
                    "missing_paths": list(verification.missing_paths),
                    "invalid_paths": list(verification.invalid_paths),
                },
            )
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to append postcondition_failure learning event", error=str(exc))
    updated["last_update"] = datetime.now(UTC)
    return cast("AgentState", updated)


def should_continue(state: AgentState) -> str:  # noqa: PLR0911
    """Determine next node based on current state."""
    status = state["task_status"]
    automation_mode = bool(state.get("automation_mode", False))

    if status in {TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED}:
        return "end"

    if status == TaskStatus.WAITING_HUMAN and not automation_mode:
        return "hitl"

    if state.get("hitl_request") and not automation_mode:
        return "hitl"

    if state.get("plan") is None:
        return "planner"

    plan = state["plan"]
    if plan and plan.is_complete:
        return "end"

    resume_directive = state.get("resume_directive")
    if (
        isinstance(resume_directive, dict)
        and str(resume_directive.get("target") or "").strip().lower() == "executor"
        and status == TaskStatus.EXECUTING
    ):
        return "executor"

    if state.get("current_observation") is None:
        return "observer"

    return "reasoner"


def after_reasoner(state: AgentState) -> str:  # noqa: PLR0911
    """Route after ReAct reasoning step. Defaults to executor."""
    status = state["task_status"]
    automation_mode = bool(state.get("automation_mode", False))

    if status in {TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED}:
        return "end"
    if status == TaskStatus.WAITING_HUMAN and not automation_mode:
        return "hitl"
    if state.get("hitl_request") and not automation_mode:
        return "hitl"
    if state.get("plan") is None:
        return "planner"

    return "executor"


def create_brain_graph(checkpointer: BaseCheckpointSaver | None = None) -> Any:  # noqa: ANN401
    """Create the ARIA Brain graph."""
    planner = PlannerNode()
    executor = ExecutorNode()
    observer = ObserverNode()
    reasoner = ReasonerNode()
    hitl = HITLNode()

    graph = StateGraph(AgentState)
    graph.add_node("planner", planner)
    graph.add_node("executor", executor)
    graph.add_node("observer", observer)
    graph.add_node("reasoner", reasoner)
    graph.add_node("hitl", hitl)

    graph.set_entry_point("planner")

    planner_routes = {"observer", "reasoner", "hitl", "planner", "end"}
    graph.add_conditional_edges(
        "planner",
        lambda state: _guarded_should_continue(state, allowed=planner_routes, fallback="planner"),
        {
            "observer": "observer",
            "reasoner": "reasoner",
            "hitl": "hitl",
            "planner": "planner",
            "end": END,
        },
    )

    observer_routes = {"observer", "reasoner", "hitl", "planner", "end"}
    graph.add_conditional_edges(
        "observer",
        lambda state: _guarded_should_continue(state, allowed=observer_routes, fallback="reasoner"),
        {
            "observer": "observer",  # allow re-observation on transient failures
            "reasoner": "reasoner",
            "hitl": "hitl",
            "planner": "planner",
            "end": END,
        },
    )

    # Reasoner decides: execute (default), replan, hitl, or stop
    reasoner_routes = {"executor", "planner", "hitl", "end", "reasoner"}
    graph.add_conditional_edges(
        "reasoner",
        lambda state: _guarded_after_reasoner(state, allowed=reasoner_routes, fallback="executor"),
        {
            "executor": "executor",
            "planner": "planner",
            "hitl": "hitl",
            "reasoner": "reasoner",
            "end": END,
        },
    )

    executor_routes = {"observer", "reasoner", "hitl", "planner", "end"}
    graph.add_conditional_edges(
        "executor",
        lambda state: _guarded_should_continue(state, allowed=executor_routes, fallback="observer"),
        {
            "observer": "observer",
            "reasoner": "reasoner",
            "hitl": "hitl",
            "planner": "planner",
            "end": END,
        },
    )

    hitl_routes = {"observer", "executor", "reasoner", "planner", "hitl", "end"}
    graph.add_conditional_edges(
        "hitl",
        lambda state: _guarded_should_continue(state, allowed=hitl_routes, fallback="planner"),
        {
            "observer": "observer",
            "executor": "executor",
            "reasoner": "reasoner",
            "planner": "planner",
            "hitl": "hitl",
            "end": END,
        },
    )

    if checkpointer is None:
        checkpointer = _get_default_checkpointer()

    return graph.compile(checkpointer=checkpointer)


def _get_default_checkpointer() -> Any:  # noqa: ANN401
    """Get the best available checkpointer.

    Direct Brain() initialization is synchronous; use in-memory by default.
    The persistent async saver is initialized in get_brain().
    """
    logger.info("Using in-memory checkpointer for direct Brain initialization")
    return MemorySaver()


async def _get_or_create_async_checkpointer() -> Any:  # noqa: ANN401
    """Get a process-wide async sqlite checkpointer for runtime graph streaming."""
    global _sqlite_checkpoint_cm, _async_sqlite_checkpointer  # noqa: PLW0603
    if _async_sqlite_checkpointer is not None:
        return _async_sqlite_checkpointer

    try:
        from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver  # noqa: PLC0415

        checkpoint_dir = Path("data") / "checkpoints"
        checkpoint_dir.mkdir(parents=True, exist_ok=True)
        db_path = checkpoint_dir / "brain.db"

        _sqlite_checkpoint_cm = AsyncSqliteSaver.from_conn_string(str(db_path))
        _async_sqlite_checkpointer = await _sqlite_checkpoint_cm.__aenter__()
        logger.info("Using persistent async checkpointer", path=str(db_path))
        return _async_sqlite_checkpointer
    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "Persistent async checkpointer unavailable, using in-memory checkpointer",
            error=str(exc),
        )
        _sqlite_checkpoint_cm = None
        _async_sqlite_checkpointer = MemorySaver()
        return _async_sqlite_checkpointer


class Brain:
    """ARIA Brain orchestration engine."""

    def __init__(self, checkpointer: BaseCheckpointSaver | None = None) -> None:
        """Initialize Brain with optional checkpointer."""
        self.graph = create_brain_graph(checkpointer)

    async def run(
        self,
        goal: str,
        domain: str,
        session_id: str,
        user_id: str = "default",
        user_preferences: dict[str, Any] | None = None,
        automation_mode: bool = False,
    ) -> AgentState:
        """Run brain graph with initial goal."""
        # Protect multilingual runs on Windows consoles (e.g., Persian goals).
        ensure_utf8_stdio()
        initial_state = create_initial_state(
            session_id=session_id,
            user_id=user_id,
            goal=goal,
            domain=domain,
            user_preferences=user_preferences,
            automation_mode=automation_mode,
        )
        # Pre-compute run artifact paths (domain-agnostic; derived from user goal).
        domains = extract_domains(goal)
        base = (domains[0].split(".", 1)[0] if domains else "generic").strip().lower() or "generic"
        run_dir = next_run_output_dir(reports_root=Path("reports"), domain_base=base)
        run_dir.mkdir(parents=True, exist_ok=True)
        initial_state["run_output_dir"] = str(run_dir)
        initial_state["learning_events_path"] = str(run_dir / "agent_learning_events.jsonl")
        initial_state["partial_results_jsonl_path"] = str(Path("data") / "temp" / f"{base}_partial_results.jsonl")
        initial_state["expected_artifacts"] = infer_expected_artifacts(goal)

        logger.info("Brain starting", goal=goal, domain=domain, session_id=session_id)

        config = {"configurable": {"thread_id": session_id}}
        final_state = None
        checkpoint_manager = get_checkpoint_manager()
        resilience = get_resilience_config().get("resilience", {}).get("checkpointing", {})
        time_based = resilience.get("triggers", {}).get("time_based", {})
        interval_seconds = int(time_based.get("interval_seconds", 30))
        last_checkpoint = datetime.now(UTC)
        loop_guard = LoopGuard(LoopBudget.from_state(initial_state))

        async def _consume_graph() -> AgentState:
            nonlocal final_state, last_checkpoint
            async with event_context(session_id=session_id, trace_id=initial_state["trace_id"]):
                # Strict infra preflight: Redis/Kafka/Qdrant must be up for Brain runs.
                from aria.core.resilience.preflight import ensure_infrastructure_ready  # noqa: PLC0415
                from aria.models.events.envelope import EventType  # noqa: PLC0415
                from aria.utils.events import EventEmitter  # noqa: PLC0415

                preflight_failure: AgentState | None = None
                infra = await ensure_infrastructure_ready()
                if not infra.get("ok", False):
                    try:
                        await EventEmitter.emit(
                            EventType.AGENT_ERROR,
                            {
                                "severity": "error",
                                "code": "infrastructure_failure",
                                "message": "Required infrastructure not healthy",
                                "context": infra,
                            },
                        )
                    except Exception:
                        pass
                    failed = dict(initial_state)
                    failed["task_status"] = TaskStatus.FAILED
                    failed["error"] = "infrastructure_failure"
                    failed["error_code"] = "infrastructure_failure"
                    failed["last_update"] = datetime.now(UTC)
                    preflight_failure = cast("AgentState", failed)
                else:
                    # Persist infra diagnostics in state for downstream reporting.
                    initial_state["infra_health_status"] = infra  # type: ignore[index]

                    # Enforce no learning "graceful degradation": Redis-backed state store is required.
                    try:
                        from aria.adapters.redis.state_store import InMemoryStateStore, StateStore, get_state_store  # noqa: PLC0415

                        store = await get_state_store()
                        if isinstance(store, InMemoryStateStore) or not isinstance(store, StateStore):
                            raise RuntimeError("Redis state store required for Brain runs")
                    except Exception as exc:  # noqa: BLE001
                        try:
                            await EventEmitter.emit(
                                EventType.AGENT_ERROR,
                                {
                                    "severity": "error",
                                    "code": "infrastructure_failure",
                                    "message": f"State store requirement failed: {exc}",
                                    "context": {"requirement": "redis_state_store"},
                                },
                            )
                        except Exception:
                            pass
                        failed = dict(initial_state)
                        failed["task_status"] = TaskStatus.FAILED
                        failed["error"] = "infrastructure_failure"
                        failed["error_code"] = "infrastructure_failure"
                        failed["last_update"] = datetime.now(UTC)
                        preflight_failure = cast("AgentState", failed)

                if preflight_failure is None:
                    try:
                        await EventEmitter.emit(
                            EventType.SESSION_STARTED,
                            {"goal": goal, "domain": domain, "status": "running", "start_ack": True},
                        )
                    except Exception:
                        pass

                    # Respond-only fast path: generic domain + short chat-style goal -> LLM only, no planner
                    # Store result and continue to SESSION_ENDED emit (no early return).
                    from aria.core.router.task_router import is_respond_only  # noqa: PLC0415

                    respond_only_result: AgentState | None = None
                    if domain == "generic" and is_respond_only(goal):
                        try:
                            from aria.core.llm import Message, ModelRole, get_llm_client  # noqa: PLC0415

                            client = get_llm_client()
                            messages = [
                                Message(role="system", content="You are a helpful assistant. Reply briefly and concisely."),
                                Message(role="user", content=goal),
                            ]
                            response = await client.generate(
                                messages=messages,
                                role=ModelRole.BRAIN_PERSIAN,
                                max_tokens=64,
                                temperature=0.3,
                            )
                            reply = (response.content or "").strip() or "آماده"
                            completed = dict(initial_state)
                            completed["task_status"] = TaskStatus.COMPLETED
                            completed["last_response"] = reply
                            completed["plan"] = None
                            completed["last_update"] = datetime.now(UTC)
                            respond_only_result = cast("AgentState", completed)
                        except Exception as exc:  # noqa: BLE001
                            logger.warning("Respond-only path failed, falling through to planner", error=str(exc))

                    if respond_only_result is not None:
                        final_state = respond_only_result
                    else:
                        async for state in self.graph.astream(
                            initial_state,
                            config,
                            stream_mode="values",
                        ):
                            final_state = state
                            violation = loop_guard.observe(state)
                            if violation:
                                final_state = apply_guardrail_failure(
                                    cast("AgentState", dict(state)),
                                    violation,
                                )
                                try:
                                    await EventEmitter.emit(
                                        EventType.AGENT_ERROR,
                                        {
                                            "severity": "error",
                                            "code": violation.get("code", "guardrail_failure"),
                                            "message": violation.get("message", "Brain guardrail failure"),
                                            "context": violation.get("details", {}),
                                        },
                                    )
                                except Exception:
                                    pass
                                break
                            plan = state.get("plan")
                            current_step = plan.current_step_index if plan else 0
                            logger.debug(
                                "State update",
                                status=state.get("task_status"),
                                step=current_step,
                            )
                            if resilience.get("enabled", False):
                                now = datetime.now(UTC)
                                if (now - last_checkpoint).total_seconds() >= interval_seconds:
                                    try:
                                        checkpoint_manager.save(serialize_state(state))
                                    except (TypeError, ValueError) as ckpt_err:
                                        logger.debug(
                                            "Checkpoint save failed (non-serializable state)",
                                            error=str(ckpt_err),
                                        )
                                    last_checkpoint = now
                else:
                    final_state = preflight_failure

                final_candidate = cast("AgentState", dict(final_state or initial_state))
                final_state = _enforce_completion_postconditions(final_candidate)

            return cast("AgentState", final_state or initial_state)

        async def _cleanup_run_memory() -> None:
            try:
                from aria.core.memory import MemoryManager  # noqa: PLC0415

                manager = MemoryManager(
                    session_id=session_id,
                    user_id=user_id,
                    run_id=session_id,
                    emit_events=False,
                )
                await manager.clear_run_memory()
            except Exception as exc:  # noqa: BLE001
                logger.debug("Run memory cleanup skipped", session_id=session_id, error=str(exc))

        terminal_emit_count = 0

        def _terminalize_state(candidate: AgentState | dict[str, Any] | None) -> AgentState:
            base = dict(candidate or final_state or initial_state)
            status = base.get("task_status")
            if status in {TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED}:
                return cast("AgentState", base)

            # Hard guarantee: emitted terminal status must be deterministic.
            details = dict(base.get("error_details") or {})
            details.setdefault("previous_status", str(getattr(status, "value", status) or "unknown"))
            base["task_status"] = TaskStatus.FAILED
            base["error"] = str(base.get("error") or "non_terminal_final_state")
            base["error_code"] = str(base.get("error_code") or "non_terminal_final_state")
            base["error_details"] = details
            base["last_update"] = datetime.now(UTC)
            return cast("AgentState", base)

        async def _emit_terminal_once(state: AgentState) -> None:
            nonlocal terminal_emit_count
            if terminal_emit_count >= 1:
                return
            terminal_emit_count += 1

            from aria.models.events.envelope import EventType  # noqa: PLC0415
            from aria.utils.events import EventEmitter  # noqa: PLC0415

            async with event_context(session_id=session_id, trace_id=initial_state["trace_id"]):
                assistant_message = _terminal_event_response(state)
                if assistant_message:
                    await EventEmitter.emit(
                        EventType.ASSISTANT_MESSAGE,
                        {
                            "domain": domain,
                            "run_id": session_id,
                            "message": assistant_message,
                            "source": "brain_terminal_payload",
                        },
                    )
                await EventEmitter.emit(
                    EventType.SESSION_ENDED,
                    {
                        "domain": domain,
                        "status": state.get("task_status"),
                        "error_code": state.get("error_code"),
                        "run_id": session_id,
                        "last_response": assistant_message if state.get("last_response") is not None else None,
                    },
                )

        result_state: AgentState = cast("AgentState", dict(initial_state))
        terminal_emit_error: Exception | None = None
        try:
            result_state = await asyncio.wait_for(_consume_graph(), timeout=30 * 60)
            logger.info(
                "Brain completed",
                session_id=session_id,
                status=result_state.get("task_status"),
            )
        except asyncio.TimeoutError:
            try:
                from aria.models.events.envelope import EventType  # noqa: PLC0415
                from aria.utils.events import EventEmitter  # noqa: PLC0415

                async with event_context(session_id=session_id, trace_id=initial_state["trace_id"]):
                    await EventEmitter.emit(
                        EventType.AGENT_ERROR,
                        {
                            "severity": "error",
                            "code": "timeout_failure",
                            "message": "Brain run exceeded max runtime",
                            "context": {"timeout_seconds": 1800},
                        },
                    )
            except Exception:
                pass

            failed_state = dict(final_state or initial_state)
            failed_state["task_status"] = TaskStatus.FAILED
            failed_state["error"] = "timeout_failure"
            failed_state["error_code"] = "timeout_failure"
            failed_state["last_update"] = datetime.now(UTC)
            result_state = cast("AgentState", failed_state)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Brain run failed", session_id=session_id, error=str(exc))
            failed_state = dict(final_state or initial_state)
            failed_state["task_status"] = TaskStatus.FAILED
            failed_state["error"] = str(exc)
            failed_state["error_code"] = failed_state.get("error_code") or "brain_run_failed"
            failed_state["last_update"] = datetime.now(UTC)
            result_state = cast("AgentState", failed_state)
        finally:
            result_state = _terminalize_state(result_state)
            try:
                force_double_emit = str(os.getenv("ARIA_QA_FORCE_DOUBLE_TERMINAL_EMIT", "0")).strip().lower() in {
                    "1",
                    "true",
                    "yes",
                    "on",
                }
                force_emit_race = str(os.getenv("ARIA_QA_FORCE_TERMINAL_EMIT_RACE", "0")).strip().lower() in {
                    "1",
                    "true",
                    "yes",
                    "on",
                }

                # QA-only adversarial mode for deterministic exactly-once terminal emit tests.
                if force_emit_race:
                    await asyncio.gather(
                        _emit_terminal_once(result_state),
                        _emit_terminal_once(result_state),
                    )
                else:
                    await _emit_terminal_once(result_state)
                    if force_double_emit:
                        await _emit_terminal_once(result_state)
            except Exception as exc:  # noqa: BLE001
                terminal_emit_error = exc
                logger.exception("Failed to emit SESSION_ENDED", session_id=session_id, error=str(exc))

            await _cleanup_run_memory()

            if terminal_emit_count != 1:
                raise RuntimeError(
                    f"terminal_emit_invariant_failed: expected 1 SESSION_ENDED emit, got {terminal_emit_count}",
                )
            if terminal_emit_error is not None:
                raise RuntimeError("terminal_emit_failed") from terminal_emit_error

        return result_state

    async def resume(self, session_id: str) -> AgentState:
        """Resume brain graph from checkpoint."""
        config = {"configurable": {"thread_id": session_id}}
        final_state = None
        async for state in self.graph.astream(None, config, stream_mode="values"):
            final_state = state
        return final_state


_brain: Brain | None = None


class BrainHandle:
    """Sync-friendly handle that remains awaitable for backwards compatibility."""

    def __await__(self):  # noqa: ANN204
        async def _get() -> Brain:
            global _brain  # noqa: PLW0603
            if _brain is None:
                checkpointer = await _get_or_create_async_checkpointer()
                _brain = Brain(checkpointer=checkpointer)
            return _brain

        return _get().__await__()

    def run(
        self,
        *,
        goal: str,
        automation_mode: bool = False,
        user_preferences: dict[str, Any] | None = None,
    ) -> AgentState:
        """Run Brain synchronously.

        This facade exists to support callers that cannot/should not manage an asyncio loop.

        If an event loop is already running, callers must use the async API:
          brain = await get_brain()
          await brain.run(...)
        """
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(
                self._run_async(
                    goal=goal,
                    automation_mode=automation_mode,
                    user_preferences=user_preferences,
                ),
            )
        raise RuntimeError(
            "get_brain().run(...) cannot be called while an event loop is running. "
            "Use: brain = await get_brain(); await brain.run(...)",
        )

    async def _run_async(
        self,
        *,
        goal: str,
        automation_mode: bool,
        user_preferences: dict[str, Any] | None,
    ) -> AgentState:
        brain = await self
        # Route domain from the goal without scenario-layer hints.
        from aria.core.router import get_task_router  # noqa: PLC0415

        router = get_task_router()
        routed = await router.route(goal, context={})
        session_id = str(uuid4())
        return await brain.run(
            goal=goal,
            domain=routed.domain.value,
            session_id=session_id,
            user_preferences=user_preferences,
            automation_mode=automation_mode,
        )


def get_brain() -> BrainHandle:
    """Return a handle to the singleton Brain (awaitable + sync facade)."""
    return BrainHandle()
