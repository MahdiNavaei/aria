"""Executor node for ARIA Brain."""

from __future__ import annotations

import asyncio
import copy
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
import re
import time
from typing import Any
from uuid import uuid4

from aria.config import get_settings
from aria.core.brain.executor_core import ExecutorCore
from aria.core.brain.coordination import (
    ActionProposal,
    DecisionPriority,
    FinalDecider,
)
from aria.core.brain.adaptive_decision_policy import evaluate_plan_candidates
from aria.core.brain.adaptive_planning_config import AdaptivePlanningConfig, load_adaptive_planning_config
from aria.core.brain.learning_driven_planner_config import load_learning_driven_planner_phase53_config
from aria.core.brain.learning_driven_planner_phase53 import LearningDrivenPlannerPhase53Engine
from aria.core.brain.policy_learning_config import load_policy_learning_config
from aria.core.brain.policy_learning_engine import PolicyLearningEngine
from aria.core.brain.state_sufficiency_config import load_state_sufficiency_config
from aria.core.brain.state_sufficiency_engine import StateSufficiencyEngine
from aria.core.brain.skill_library_config import load_skill_library_phase52_config
from aria.core.brain.skill_library_engine_phase52 import SkillLibraryPhase52Engine
from aria.core.observation.observation_fabric_config import load_observation_fabric_config
from aria.core.observation.observation_fabric_engine import ObservationFabricEngine
from aria.core.brain.hierarchical_planning_config import HierarchicalPlanningConfig, load_hierarchical_planning_config
from aria.core.brain.policy_evaluator import (
    PolicyActionType,
    get_policy_evaluator,
)
from aria.core.brain.predictive_planner import (
    generate_candidate_action_sequences,
    score_predicted_outcomes,
    simulate_in_world_model,
)
from aria.core.brain.semantic_outcome import evaluate_semantic_outcome
from aria.core.brain.simulation_divergence_recovery import (
    decide_recovery_strategy,
    evaluate_simulation_divergence,
    update_incremental_world_model_loop,
)
from aria.core.brain.state_capture import capture_state
from aria.core.brain.state_diff import diff_states
from aria.core.brain.structural_intelligence import (
    detect_drift as detect_structural_drift,
    extract_structure as extract_structural_representation,
    infer_schema as infer_structural_schema,
    observe as observe_structural_context,
)
from aria.core.brain.state import (
    AgentState,
    HITLRequest,
    StepStatus,
    TaskStatus,
    TodoItem,
    TodoStatus,
    record_execution,
)
from aria.core.brain.unified_failure_classifier import classify_unified_failure
from aria.core.brain.world_memory import (
    append_transition as world_memory_append_transition,
    build_memory_index as world_memory_build_index,
    query_similar_histories as world_memory_query_similar_histories,
    recent_transitions as world_memory_recent_transitions,
)
from aria.core.brain.world_model import WorldModelLearner
from aria.core.hand import CapabilityResult, get_hand, get_hand_executor
from aria.core.mcp.client import get_mcp_client
from aria.core.mcp.selector import record_mcp_selection_outcome, select_mcp_for_step
from aria.core.learning.index_store import LearningMetadataIndex
from aria.core.learning.effect_tracking import build_learning_effect_record
from aria.core.learning.producer_compliance import evaluate_producer_compliance
from aria.core.schemas.execution import (
    ErrorCategory,
    CapabilityCall,
    DriftReport,
    ExecutionConfig,
    ExecutionError,
    ExecutionResult,
    ExecutionContext as ContractExecutionContext,
    StateDiffReport,
    StateSnapshot,
    TeacherTriggerSummary,
    UnifiedFailureType,
)
from aria.core.teacher_judge.counters import TeacherJudgeCounterRegistry
from aria.core.teacher_judge.adapters import StubJudgeAdapter
from aria.core.teacher_judge.kafka_contracts import TeacherJudgeKafkaProducer
from aria.core.teacher_judge.learning import JudgeGatedLearningPipeline, RunIdentity
from aria.core.teacher_judge.pipeline import TeacherJudgeMiniPipeline
from aria.core.teacher_judge.policy_flags import PolicyPatchFlagRegistry
from aria.core.teacher_judge.runtime_linkage import (
    build_teacher_critique_consumption_record,
    build_teacher_trigger_summary,
    extract_teacher_judge_refs,
)
from aria.core.teacher_judge.trigger_policy import TeacherTriggerInputs, evaluate_teacher_trigger
from aria.core.trust.integration import TrustGate
from aria.core.task_scope import current_task_scope
from aria.models.events import EventType
from aria.utils.net import extract_domains
from aria.utils.events import EventEmitter
from aria.utils.logging import get_logger
from aria.world_model import MultiViewWorldModel, load_multi_view_world_model_config, simulate_cross_view

logger = get_logger(__name__)


class ExecutorNode:
    """Send plan steps to Hand for execution."""

    def __init__(self) -> None:
        self._core = ExecutorCore()
        self._final_decider = FinalDecider(
            supported_capabilities=self._supported_capabilities(),
        )
        self._learning_metadata_index: LearningMetadataIndex | None = None
        self._teacher_judge_pipeline: TeacherJudgeMiniPipeline | None = None

    @staticmethod
    def _supported_capabilities() -> set[str]:
        from aria.core.hand.capability import Capability  # noqa: PLC0415

        caps = {cap.value for cap in Capability}
        caps.update(
            {
                "brain.verify_product_page",
                "brain.discover_seller_area",
                "brain.extract_and_persist_offers",
                "brain.validate_offers",
                "brain.write_excel",
                "brain.verify_learning_pipeline",
                "brain.write_run_report",
            },
        )
        return caps

    @staticmethod
    def _exponential_backoff_seconds(attempt: int) -> int:
        """Exponential backoff sequence for anti-bot / rate limit handling."""
        tiers = [5, 10, 20, 40, 80]
        try:
            idx = int(attempt) - 1
        except (TypeError, ValueError):
            idx = 0
        if idx < 0:
            idx = 0
        if idx >= len(tiers):
            idx = len(tiers) - 1
        return int(tiers[idx])

    @staticmethod
    def _get_retrieved_lessons(state: AgentState, *, max_items: int = 6) -> list[dict[str, Any]]:
        memory_context = state.get("memory_context") if isinstance(state, dict) else None
        raw = memory_context.get("retrieved_lessons") if isinstance(memory_context, dict) else None
        if not isinstance(raw, list):
            return []
        out: list[dict[str, Any]] = []
        for item in raw:
            if isinstance(item, dict):
                out.append(item)
        return out[: max(1, int(max_items))]

    @staticmethod
    def _get_retrieved_lessons_counts(state: AgentState) -> dict[str, Any]:
        memory_context = state.get("memory_context") if isinstance(state, dict) else None
        raw = memory_context.get("retrieved_lessons_counts") if isinstance(memory_context, dict) else None
        return dict(raw) if isinstance(raw, dict) else {}

    @classmethod
    def _past_lessons_consulted(cls, state: AgentState) -> list[str]:
        lessons = cls._get_retrieved_lessons(state, max_items=12)
        seen: set[str] = set()
        out: list[str] = []
        for row in lessons:
            lid = str(row.get("lesson_id") or "").strip()
            if not lid or lid in seen:
                continue
            seen.add(lid)
            out.append(lid)
        return out[:12]

    @classmethod
    def _lessons_prompt_block(cls, state: AgentState, *, max_items: int = 4) -> str:
        lessons = cls._get_retrieved_lessons(state, max_items=max_items)
        if not lessons:
            return ""
        lines = ["RETRIEVED LESSONS (use to avoid repeating mistakes):"]
        for row in lessons:
            lid = str(row.get("lesson_id") or "").strip()
            source = str(row.get("source") or "").strip()
            content = str(
                row.get("content")
                or row.get("goal")
                or row.get("instruction")
                or row.get("last_error")
                or ""
            ).replace("\n", " ").strip()
            if len(content) > 220:
                content = content[:220] + "..."
            prefix = f"- [{lid}] " if lid else "- "
            if source:
                prefix += f"{source}: "
            lines.append(prefix + content)
        return "\n".join(lines) + "\n\n"

    @staticmethod
    def _normalize_error_signature(error_text: str) -> str:
        raw = (error_text or "").strip().lower()
        raw = raw.splitlines()[0] if raw else ""
        raw = re.sub(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", "uuid", raw)
        raw = re.sub(r"0x[0-9a-f]+", "0x", raw)
        raw = re.sub(r"\\b\\d{2,}\\b", "n", raw)
        raw = re.sub(r"\\s+", " ", raw).strip()
        return raw[:200]

    @staticmethod
    def _fingerprint_params(params: dict[str, Any]) -> str:
        try:
            raw = json.dumps(params or {}, sort_keys=True, ensure_ascii=False, default=str)
        except Exception:
            raw = str(params)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:10]

    @classmethod
    def _attempt_first_action_fingerprints(cls, state: AgentState, *, max_items: int = 3) -> list[str]:
        history = state.get("execution_history", []) if isinstance(state, dict) else []
        try:
            start_idx = int(state.get("current_attempt_execution_start", 0))
        except (TypeError, ValueError):
            start_idx = 0
        out: list[str] = []
        for rec in history[start_idx:]:
            if isinstance(rec, dict):
                cap = str(rec.get("capability") or "")
                params = rec.get("parameters") if isinstance(rec.get("parameters"), dict) else {}
                result = rec.get("result") if isinstance(rec.get("result"), dict) else {}
            else:
                cap = str(getattr(rec, "capability", "") or "")
                params = getattr(rec, "parameters", {}) if isinstance(getattr(rec, "parameters", None), dict) else {}
                result = getattr(rec, "result", {}) if isinstance(getattr(rec, "result", None), dict) else {}
            if not cap:
                continue
            try:
                combined = json.dumps(
                    {"parameters": params, "result": result},
                    sort_keys=True,
                    ensure_ascii=False,
                    default=str,
                )
            except Exception:
                combined = str({"parameters": params, "result": result})
            digest = hashlib.sha256(combined.encode("utf-8")).hexdigest()[:10]
            out.append(f"{cap}:{digest}")
            if len(out) >= max(1, int(max_items)):
                break
        return out

    @classmethod
    def _attempt_first_action_param_fingerprints(cls, state: AgentState, *, max_items: int = 3) -> list[str]:
        history = state.get("execution_history", []) if isinstance(state, dict) else []
        try:
            start_idx = int(state.get("current_attempt_execution_start", 0))
        except (TypeError, ValueError):
            start_idx = 0
        out: list[str] = []
        for rec in history[start_idx:]:
            if isinstance(rec, dict):
                cap = str(rec.get("capability") or "")
                params = rec.get("parameters") if isinstance(rec.get("parameters"), dict) else {}
            else:
                cap = str(getattr(rec, "capability", "") or "")
                params = getattr(rec, "parameters", {}) if isinstance(getattr(rec, "parameters", None), dict) else {}
            if not cap:
                continue
            out.append(f"{cap}:{cls._fingerprint_params(params)}")
            if len(out) >= max(1, int(max_items)):
                break
        return out

    @classmethod
    def _attempt_first_actions(cls, state: AgentState, *, max_items: int = 3) -> list[str]:
        history = state.get("execution_history", []) if isinstance(state, dict) else []
        try:
            start_idx = int(state.get("current_attempt_execution_start", 0))
        except (TypeError, ValueError):
            start_idx = 0
        out: list[str] = []
        for rec in history[start_idx:]:
            cap = str(rec.get("capability") if isinstance(rec, dict) else getattr(rec, "capability", "") or "")
            if not cap:
                continue
            out.append(cap)
            if len(out) >= max(1, int(max_items)):
                break
        return out

    @staticmethod
    def _normalize_action_signature(value: Any) -> str | None:  # noqa: ANN401
        text = str(value or "").strip().lower()
        if not text or ":" not in text:
            return None
        capability, fingerprint = text.split(":", 1)
        capability = capability.strip()
        fingerprint = fingerprint.strip()
        if not capability or not fingerprint:
            return None
        if not re.fullmatch(r"[0-9a-f]{6,64}", fingerprint):
            return None
        return f"{capability}:{fingerprint}"

    @classmethod
    def _collect_repeated_mistake_signatures(cls, state: AgentState) -> tuple[set[str], list[dict[str, Any]]]:
        signatures: set[str] = set()
        sources: list[dict[str, Any]] = []

        lessons = cls._get_retrieved_lessons(state, max_items=24)
        for row in lessons:
            if not isinstance(row, dict):
                continue
            lesson_id = str(row.get("lesson_id") or "").strip()
            failed_capability = str(row.get("failed_capability") or "").strip().lower()
            failed_params_fingerprint = str(row.get("failed_params_fingerprint") or "").strip().lower()
            candidate = cls._normalize_action_signature(f"{failed_capability}:{failed_params_fingerprint}")
            if candidate:
                signatures.add(candidate)
                sources.append(
                    {
                        "source": "retrieved_lesson",
                        "lesson_id": lesson_id,
                        "signature": candidate,
                        "error_signature": str(row.get("error_signature") or ""),
                    },
                )
            raw_param_fps = row.get("first_action_param_fingerprints")
            if isinstance(raw_param_fps, list):
                for item in raw_param_fps:
                    normalized = cls._normalize_action_signature(item)
                    if not normalized:
                        continue
                    signatures.add(normalized)
                    sources.append(
                        {
                            "source": "retrieved_lesson_first_action",
                            "lesson_id": lesson_id,
                            "signature": normalized,
                            "error_signature": str(row.get("error_signature") or ""),
                        },
                    )

        summaries = state.get("attempt_summaries", []) if isinstance(state, dict) else []
        if isinstance(summaries, list):
            for row in summaries[-8:]:
                if not isinstance(row, dict):
                    continue
                if int(row.get("retrieved_lessons_count") or 0) <= 0:
                    continue
                failed_capability = str(row.get("failed_capability") or "").strip().lower()
                failed_params_fingerprint = str(row.get("failed_params_fingerprint") or "").strip().lower()
                candidate = cls._normalize_action_signature(f"{failed_capability}:{failed_params_fingerprint}")
                if candidate:
                    signatures.add(candidate)
                    sources.append(
                        {
                            "source": "attempt_summary_failed_step",
                            "attempt": int(row.get("attempt") or 0),
                            "signature": candidate,
                            "error_signature": str(row.get("error_signature") or ""),
                        },
                    )
                raw_param_fps = row.get("first_action_param_fingerprints")
                if isinstance(raw_param_fps, list):
                    for item in raw_param_fps:
                        normalized = cls._normalize_action_signature(item)
                        if not normalized:
                            continue
                        signatures.add(normalized)
                        sources.append(
                            {
                                "source": "attempt_summary_first_action",
                                "attempt": int(row.get("attempt") or 0),
                                "signature": normalized,
                                "error_signature": str(row.get("error_signature") or ""),
                            },
                        )

        return signatures, sources[:32]

    @classmethod
    def _build_learning_repeat_guard(
        cls,
        *,
        state: AgentState,
        capability: str,
        parameters: dict[str, Any],
    ) -> dict[str, Any] | None:
        current_signature = cls._normalize_action_signature(f"{capability}:{cls._fingerprint_params(parameters)}")
        if current_signature is None:
            return None
        blocked_signatures, blocked_sources = cls._collect_repeated_mistake_signatures(state)
        if current_signature not in blocked_signatures:
            return None
        return {
            "current_signature": current_signature,
            "matched_signatures": sorted(blocked_signatures),
            "matched_sources": blocked_sources,
            "reason": "prevent_repeated_failed_action_from_lessons",
        }

    async def _record_attempt_failure_and_store_lesson(
        self,
        state: AgentState,
        *,
        error_text: str,
        failed_step_id: str,
        failed_capability: str,
        failed_parameters: dict[str, Any] | None = None,
    ) -> tuple[list[dict[str, Any]], str | None, bool]:
        """Record attempt summary + store a runtime lesson. Returns (summaries, lesson_id, learning_broken)."""
        summaries = list(state.get("attempt_summaries", []) or [])
        goal = str(state.get("goal") or "")

        screenshot_path = await self._capture_failure_screenshot(
            state,
            label=f"attempt_failed_{failed_step_id}",
        )

        past_lessons = self._past_lessons_consulted(state)
        first_actions = self._attempt_first_actions(state)
        first_fps = self._attempt_first_action_fingerprints(state)
        first_param_fps = self._attempt_first_action_param_fingerprints(state)
        error_sig = self._normalize_error_signature(error_text)
        attempt_no = int(state.get("plan_attempts", 0) or 0)
        retrieved_lessons_count = len(self._get_retrieved_lessons(state))
        failed_params_fingerprint = self._fingerprint_params(dict(failed_parameters or {}))

        lesson_id: str | None = None
        try:
            from aria.core.learning.lessons import append_runtime_lesson  # noqa: PLC0415

            stored = await append_runtime_lesson(
                user_id=str(state.get("user_id") or "default"),
                lesson={
                    "goal": goal[:1200],
                    "trace_id": state.get("trace_id"),
                    "session_id": state.get("session_id"),
                    "attempt": attempt_no,
                    "error_signature": error_sig,
                    "error": str(error_text)[:500],
                    "failed_step_id": failed_step_id,
                    "failed_capability": failed_capability,
                    "failed_params_fingerprint": failed_params_fingerprint,
                    "first_actions": first_actions,
                    "first_action_fingerprints": first_fps,
                    "first_action_param_fingerprints": first_param_fps,
                    "screenshot_path": screenshot_path,
                    "suggestion": "Use retrieved lessons + fresh observation to change the next attempt's approach.",
                },
            )
            lesson_id = str(stored.get("lesson_id") or "") or None
        except Exception as exc:  # noqa: BLE001
            logger.debug("Runtime lesson storage skipped", error=str(exc))

        summary = {
            "attempt": attempt_no,
            "failed_step_id": failed_step_id,
            "failed_capability": failed_capability,
            "error": str(error_text)[:600],
            "error_signature": error_sig,
            "first_actions": first_actions,
            "first_action_fingerprints": first_fps,
            "first_action_param_fingerprints": first_param_fps,
            "failed_params_fingerprint": failed_params_fingerprint,
            "retrieved_lessons_count": retrieved_lessons_count,
            "past_lessons_consulted": past_lessons,
            "lesson_stored_id": lesson_id,
            "screenshot_path": screenshot_path,
            "ts": int(time.time()),
        }
        summaries.append(summary)

        # Persist attempt summary to learning event log.
        try:
            from aria.core.learning.lessons import append_learning_event  # noqa: PLC0415

            append_learning_event(
                path=self._learning_log_path(state),
                payload={"type": "attempt_summary", **summary},
            )
        except Exception:
            pass

        learning_broken = False
        if len(summaries) >= 2:
            prev = summaries[-2]
            curr = summaries[-1]
            prev_fps = list(prev.get("first_action_fingerprints") or [])
            curr_fps = list(curr.get("first_action_fingerprints") or [])
            prev_param_fps = list(prev.get("first_action_param_fingerprints") or [])
            curr_param_fps = list(curr.get("first_action_param_fingerprints") or [])
            same_first_actions = bool(prev_fps and curr_fps and prev_fps == curr_fps) or bool(
                prev_param_fps and curr_param_fps and prev_param_fps == curr_param_fps
            )
            if (
                str(prev.get("error_signature") or "") == str(curr.get("error_signature") or "")
                and same_first_actions
                and int(curr.get("retrieved_lessons_count") or 0) > 0
            ):
                learning_broken = True
                try:
                    await self._emit_event(
                        EventType.AGENT_ERROR,
                        {
                            "severity": "error",
                            "code": "learning_broken_repeated_mistake",
                            "message": "Repeated the same failure + first actions despite retrieved lessons",
                            "context": {"previous": prev, "current": curr},
                        },
                    )
                except Exception:
                    pass

        return summaries, lesson_id, learning_broken

    async def __call__(self, state: AgentState) -> dict:
        """Execute current step in plan."""
        plan = state["plan"]
        if not plan or not plan.current_step:
            return {"error": "No step to execute"}

        step = plan.current_step
        logger.info("Executing step", step_id=step.step_id, capability=step.capability)
        resume_directive = self._coerce_resume_directive(state.get("resume_directive"))
        if resume_directive is not None:
            directive_step_id = str(resume_directive.get("step_id") or "").strip()
            directive_capability = str(resume_directive.get("capability") or "").strip()
            directive_mismatch = bool(
                (directive_step_id and directive_step_id != str(step.step_id))
                or (directive_capability and directive_capability != str(step.capability))
            )
            if directive_mismatch:
                logger.error(
                    "Resume directive mismatch; forcing deterministic replan fallback",
                    step_id=step.step_id,
                    capability=step.capability,
                    directive_step_id=directive_step_id or None,
                    directive_capability=directive_capability or None,
                )
                return {
                    "plan": None,
                    "task_status": TaskStatus.EXECUTING,
                    "resume_directive": None,
                    "hitl_response": None,
                    "current_observation": None,
                    "error": "resume_directive_mismatch",
                    "error_code": "resume_directive_mismatch",
                    "error_details": {
                        "directive_step_id": directive_step_id,
                        "directive_capability": directive_capability,
                        "runtime_step_id": str(step.step_id),
                        "runtime_capability": str(step.capability),
                    },
                    "last_update": datetime.now(UTC),
                }

        resume_consumed_update: dict[str, Any] = {"resume_directive": None} if resume_directive is not None else {}
        approval_consumed_update: dict[str, Any] = {}
        if resume_consumed_update:
            state["resume_directive"] = None

        if state.get("current_observation") is None and not str(step.capability).startswith("brain."):
            # Architectural law: never take a web/desktop action without prior observation.
            try:
                await EventEmitter.emit(
                    EventType.AGENT_ERROR,
                    {
                        "severity": "error",
                        "code": "observe_before_action_violation",
                        "message": "Executor invoked without current_observation",
                        "context": {"step_id": step.step_id, "capability": step.capability},
                    },
                )
            except Exception as exc:  # noqa: BLE001
                logger.debug("Failed to emit observe-before-act violation", error=str(exc))
            step.status = StepStatus.FAILED
            step.error = "observe_before_action_violation"
            return {
                "plan": plan,
                "task_status": TaskStatus.FAILED,
                "error": "observe_before_action_violation",
                "current_observation": None,
                **resume_consumed_update,
                "last_update": datetime.now(UTC),
            }
        todo_list, todo_delta = self._mark_todo_status(
            state.get("todo_list", []),
            step.step_id,
            TodoStatus.IN_PROGRESS,
            note="execution_started",
            increment_attempt=False,
        )
        todo_revision = int(state.get("todo_revision", 0)) + todo_delta

        spec, normalized_params, validation_error = self._core.validate_step(
            step.capability,
            step.parameters,
        )
        if validation_error is not None:
            return self._build_validation_failure_update(
                state=state,
                plan=plan,
                step=step,
                validation_error=validation_error,
                todo_list=todo_list,
                todo_revision=todo_revision,
            )
        step.parameters = normalized_params
        if spec is not None and step.execution_config is None:
            step.execution_config = spec.default_execution_config.model_copy(deep=True)
        if spec is not None and not bool(step.requires_human):
            step.requires_human = self._core.should_default_require_human(
                spec=spec,
                user_preferences=state.get("user_preferences"),
            )

        automation_mode = bool(state.get("automation_mode", False))
        if step.requires_human and not automation_mode and not self._has_recent_human_approval(state):
            action_desc = step.action or step.capability
            todo_list, todo_delta = self._mark_todo_status(
                todo_list,
                step.step_id,
                TodoStatus.PENDING,
                note="waiting_human:side_effect_policy",
                increment_attempt=False,
            )
            todo_revision += todo_delta
            return {
                "task_status": TaskStatus.WAITING_HUMAN,
                "human_interventions": state.get("human_interventions", 0) + 1,
                "hitl_request": HITLRequest(
                    request_id=str(uuid4()),
                    reason="side_effect_requires_human",
                    context={
                        "step_id": step.step_id,
                        "capability": step.capability,
                        "parameters": step.parameters,
                    },
                    timeout_seconds=300,
                    user_explanation="This side-effect action requires human approval by policy.",
                    action_summary=action_desc,
                    risk_description="The action can modify external state.",
                    if_approved="The agent will execute this step.",
                    if_rejected="The agent will stop this step and replan or fail safely.",
                ),
                **resume_consumed_update,
                "todo_list": todo_list,
                "todo_revision": todo_revision,
                "last_update": datetime.now(UTC),
            }

        if str(step.capability).startswith("brain."):
            brain_update = await self._execute_brain_capability(
                state=state,
                plan=plan,
                step=step,
                todo_list=todo_list,
                todo_revision=todo_revision,
            )
            for key, value in resume_consumed_update.items():
                brain_update.setdefault(key, value)
            for key, value in approval_consumed_update.items():
                brain_update.setdefault(key, value)
            return brain_update

        policy_match = await self._evaluate_policies(state, step.capability, step.parameters, step.retries)
        if policy_match:
            policy_update = await self._apply_policy_actions(policy_match, state, plan, step)
            if policy_update is not None:
                policy_update.setdefault("todo_list", todo_list)
                policy_update.setdefault("todo_revision", todo_revision)
                for key, value in resume_consumed_update.items():
                    policy_update.setdefault(key, value)
                for key, value in approval_consumed_update.items():
                    policy_update.setdefault(key, value)
                return policy_update

        await self._emit_event(
            EventType.BRAIN_STEP_STARTED,
            {
                "step_id": step.step_id,
                "capability": step.capability,
                "parameters": step.parameters,
            },
        )

        execution_record = None
        attempted_execution = False
        try:
            execution_record = record_execution(
                state,
                step_id=step.step_id,
                capability=step.capability,
                parameters=step.parameters,
            )
            approval_metadata = self._derive_human_approval_metadata(
                state,
                step_id=step.step_id,
                capability=step.capability,
            )
            trust_context = {
                "domain": state["domain"],
                "session_id": state["session_id"],
                "automation_mode": automation_mode,
                "user_preferences": dict(state.get("user_preferences") or {}),
                "capability": step.capability,
                "step_id": step.step_id,
            }
            if approval_metadata.get("phase2_approved") is True:
                trust_context.update(
                    {
                        "phase2_approved": True,
                        "approved_step_id": str(approval_metadata.get("approved_step_id") or step.step_id),
                        "approved_capability": str(approval_metadata.get("approved_capability") or step.capability),
                        "approval_reason": str(approval_metadata.get("human_approval_reason") or ""),
                        "approval_nonce": str(approval_metadata.get("approval_nonce") or ""),
                    },
                )

            # --- C1: Trust Gate check before execution ---
            trust_allowed, trust_reason = await TrustGate.check_execution(
                step.capability,
                step.parameters,
                trust_context,
            )
            if (
                trust_allowed
                and approval_metadata.get("phase2_approved") is True
                and str(approval_metadata.get("approval_source") or "") == "hitl_response"
            ):
                approval_consumed_update = self._consume_human_approval_update(
                    state,
                    approval_nonce=str(approval_metadata.get("approval_nonce") or ""),
                )
                state["hitl_response"] = approval_consumed_update.get("hitl_response")
                state["consumed_hitl_approval_nonces"] = list(
                    approval_consumed_update.get("consumed_hitl_approval_nonces") or [],
                )
            if not trust_allowed:
                logger.warning("Trust gate blocked step", step=step.step_id, reason=trust_reason)
                if "Human confirmation required" in (trust_reason or ""):
                    if automation_mode:
                        # Automation mode must not block on HITL. Treat as a recoverable failure.
                        try:
                            await self._emit_event(
                                EventType.AGENT_ERROR,
                                {
                                    "severity": "error",
                                    "code": "safety_block",
                                    "message": "Trust gate requested human confirmation in automation mode",
                                    "context": {"capability": step.capability, "trust_reason": trust_reason},
                                },
                            )
                        except Exception as exc:  # noqa: BLE001
                            logger.debug("Failed to emit safety block event", error=str(exc))

                        step.retries += 1
                        if execution_record is not None:
                            execution_record.retry_count = step.retries
                            execution_record.mark_completed(success=False, error=trust_reason)

                        todo_list, todo_delta = self._mark_todo_status(
                            todo_list,
                            step.step_id,
                            TodoStatus.PENDING,
                            note=f"safety_block:{trust_reason}",
                            increment_attempt=True,
                        )
                        todo_revision += todo_delta

                        if step.retries >= step.max_retries:
                            step.status = StepStatus.FAILED
                            step.error = trust_reason
                            todo_list, todo_delta = self._mark_todo_status(
                                todo_list,
                                step.step_id,
                                TodoStatus.FAILED,
                                note=f"execution_failed:{trust_reason}",
                                increment_attempt=False,
                            )
                            todo_revision += todo_delta
                            return {
                                "plan": plan,
                                "task_status": TaskStatus.FAILED,
                                "error": f"Trust blocked: {trust_reason}",
                                "failed_steps": state.get("failed_steps", 0) + 1,
                                "current_observation": None,
                                **resume_consumed_update,
                                **approval_consumed_update,
                                "todo_list": todo_list,
                                "todo_revision": todo_revision,
                                "last_update": datetime.now(UTC),
                            }

                        return {
                            "plan": plan,
                            "retry_count": state.get("retry_count", 0) + 1,
                            "current_observation": None,
                            **resume_consumed_update,
                            **approval_consumed_update,
                            "todo_list": todo_list,
                            "todo_revision": todo_revision,
                            "last_update": datetime.now(UTC),
                        }

                    todo_list, todo_delta = self._mark_todo_status(
                        todo_list,
                        step.step_id,
                        TodoStatus.PENDING,
                        note=f"waiting_human:{trust_reason}",
                        increment_attempt=False,
                    )
                    todo_revision += todo_delta
                    action_desc = step.action or step.capability
                    return {
                        "task_status": TaskStatus.WAITING_HUMAN,
                        "hitl_request": HITLRequest(
                            request_id=str(uuid4()),
                            reason="trust_requires_human",
                            context={"capability": step.capability, "trust_reason": trust_reason},
                            timeout_seconds=300,
                            user_explanation="This action requires human approval due to trust level.",
                            action_summary=action_desc,
                            risk_description=trust_reason,
                            if_approved="The agent will proceed with the action.",
                            if_rejected="The step will be marked failed; the agent may retry or replan.",
                        ),
                        "human_interventions": state.get("human_interventions", 0) + 1,
                        **resume_consumed_update,
                        **approval_consumed_update,
                        "todo_list": todo_list,
                        "todo_revision": todo_revision,
                        "last_update": datetime.now(UTC),
                    }
                step.status = StepStatus.FAILED
                step.error = trust_reason
                todo_list, todo_delta = self._mark_todo_status(
                    todo_list,
                    step.step_id,
                    TodoStatus.FAILED,
                    note=f"trust_blocked:{trust_reason}",
                    increment_attempt=False,
                )
                todo_revision += todo_delta
                return {
                    "plan": plan,
                    "task_status": TaskStatus.FAILED,
                    "error": f"Trust blocked: {trust_reason}",
                    "failed_steps": state.get("failed_steps", 0) + 1,
                    **resume_consumed_update,
                    **approval_consumed_update,
                    "todo_list": todo_list,
                    "todo_revision": todo_revision,
                    "last_update": datetime.now(UTC),
                }

            # --- C2: ETAC Intent routing (optional, graceful degradation) ---
            routed_capability = step.capability
            routed_parameters = dict(step.parameters or {})
            intent_id: str | None = None
            routing_decision_id: str | None = None
            router_suggested_capability: str | None = None
            try:
                from aria.routing.intent import IntentBuilder  # noqa: PLC0415
                from aria.routing.records import get_record_store  # noqa: PLC0415
                from aria.routing.router import get_router  # noqa: PLC0415

                intent = IntentBuilder.from_step(step)
                if intent:
                    intent_id = intent.intent_id
                    router = get_router()
                    decision = await router.route(intent)
                    if decision:
                        routing_decision_id = decision.decision_id
                        try:
                            await get_record_store().store(decision.to_record())
                        except Exception as record_err:  # noqa: BLE001
                            logger.debug("Failed to store ETAC decision record", error=str(record_err))
                        if decision.selected_capability is not None:
                            router_suggested_capability = str(decision.selected_capability.capability_id or "").strip()
                        logger.debug(
                            "ETAC decision",
                            original=step.capability,
                            selected_tool=(
                                decision.selected_tool.value
                                if decision.selected_tool is not None
                                else None
                            ),
                            decision_id=decision.decision_id,
                        )
            except Exception as etac_err:
                logger.debug("ETAC routing skipped", error=str(etac_err))

            proposals = [
                ActionProposal(
                    source="planner",
                    capability=str(step.capability),
                    parameters=dict(step.parameters or {}),
                    priority=DecisionPriority.USER_INTENT,
                    confidence=0.9,
                ),
            ]
            if router_suggested_capability:
                proposals.append(
                    ActionProposal(
                        source="router",
                        capability=router_suggested_capability,
                        parameters=dict(step.parameters or {}),
                        priority=DecisionPriority.SPEED,
                        confidence=0.6,
                        metadata={"routing_decision_id": routing_decision_id or ""},
                    ),
                )
            final_decision = self._final_decider.decide(proposals)
            if not final_decision.allowed:
                step.status = StepStatus.FAILED
                step.error = "coordination_rejected"
                todo_list, todo_delta = self._mark_todo_status(
                    todo_list,
                    step.step_id,
                    TodoStatus.FAILED,
                    note="coordination_rejected",
                    increment_attempt=False,
                )
                todo_revision += todo_delta
                return {
                    "plan": plan,
                    "task_status": TaskStatus.FAILED,
                    "error": "coordination_rejected",
                    "error_code": "coordination_rejected",
                    "error_details": final_decision.to_log_dict(),
                    "failed_steps": state.get("failed_steps", 0) + 1,
                    "todo_list": todo_list,
                    "todo_revision": todo_revision,
                    "last_update": datetime.now(UTC),
                }
            routed_capability = final_decision.capability
            routed_parameters = final_decision.parameters
            logger.info(
                "FinalDecider selected action",
                step_id=step.step_id,
                selected_capability=routed_capability,
                selected_source=final_decision.selected_source,
                rationale=final_decision.rationale,
                conflicts=len(final_decision.conflicts),
            )

            routed_spec, routed_parameters, routed_validation_error = self._core.validate_step(
                routed_capability,
                routed_parameters,
            )
            if routed_validation_error is not None:
                return self._build_validation_failure_update(
                    state=state,
                    plan=plan,
                    step=step,
                    validation_error=routed_validation_error,
                    todo_list=todo_list,
                    todo_revision=todo_revision,
                )

            adaptive_decision_summary: dict[str, Any] | None = None
            adaptive_gate = self._build_adaptive_pre_execution_decision(
                state=state,
                routed_capability=routed_capability,
                routed_parameters=routed_parameters,
                step=step,
            )
            adaptive_decision_summary = (
                dict(adaptive_gate.get("summary") or {})
                if isinstance(adaptive_gate.get("summary"), dict)
                else None
            )
            adaptive_cfg = adaptive_gate.get("config")
            if isinstance(adaptive_cfg, AdaptivePlanningConfig) and adaptive_cfg.enabled:
                selected_action = str((adaptive_decision_summary or {}).get("selected_action") or "commit_current_step")
                if selected_action in {"replan", "abort_task"} or (
                    selected_action == "wait_for_human_approval"
                    and bool(getattr(adaptive_cfg, "allow_executor_wait_human", True))
                    and not automation_mode
                ):
                    early = await self._adaptive_policy_gate_update(
                        state=state,
                        plan=plan,
                        step=step,
                        todo_list=todo_list,
                        todo_revision=todo_revision,
                        decision_summary=adaptive_decision_summary or {},
                        action=selected_action,
                    )
                    if early:
                        return early

                routed_capability_candidate = str(adaptive_gate.get("routed_capability") or routed_capability)
                routed_parameters_candidate = (
                    dict(adaptive_gate.get("routed_parameters") or {})
                    if isinstance(adaptive_gate.get("routed_parameters"), dict)
                    else dict(routed_parameters or {})
                )
                branch_compatible = self._is_adaptive_branch_capability_compatible(
                    routed_capability,
                    routed_capability_candidate,
                )
                if not branch_compatible and adaptive_decision_summary is not None:
                    adaptive_decision_summary["branch_applied"] = False
                    adaptive_decision_summary["branch_blocked_reason"] = "incompatible_capability_transition"
                    adaptive_decision_summary["suggested_capability"] = routed_capability_candidate
                    adaptive_decision_summary["selected_capability"] = routed_capability
                elif (
                    getattr(adaptive_cfg, "allow_executor_branching", True)
                    and (
                        routed_capability_candidate != routed_capability
                        or routed_parameters_candidate != routed_parameters
                    )
                ):
                    alt_spec, alt_params, alt_validation_error = self._core.validate_step(
                        routed_capability_candidate,
                        routed_parameters_candidate,
                    )
                    if alt_validation_error is None:
                        routed_capability = routed_capability_candidate
                        routed_parameters = alt_params
                        routed_spec = alt_spec
                        if adaptive_decision_summary is not None:
                            adaptive_decision_summary["branch_applied"] = True
                    elif adaptive_decision_summary is not None:
                        adaptive_decision_summary["branch_applied"] = False
                        adaptive_decision_summary["branch_validation_error"] = {
                            "code": str(getattr(alt_validation_error, "code", "")),
                            "message": str(getattr(alt_validation_error, "message", "")),
                        }

            hierarchical_early = await self._hierarchical_recovery_pre_execution_gate_update(
                state=state,
                plan=plan,
                step=step,
                todo_list=todo_list,
                todo_revision=todo_revision,
                automation_mode=automation_mode,
            )
            if hierarchical_early:
                return hierarchical_early

            approved_domains = self._extract_goal_domains(state.get("goal", ""))
            user_preferences = dict(state.get("user_preferences") or {})
            if automation_mode:
                user_preferences.setdefault("auto_approve", True)
            if (
                routed_spec is not None
                and self._core.should_default_require_human(
                    spec=routed_spec,
                    user_preferences=user_preferences,
                )
                and not automation_mode
                and not self._has_recent_human_approval(
                    state,
                    step_id=step.step_id,
                    capability=routed_capability,
                )
            ):
                action_desc = step.action or routed_capability
                todo_list, todo_delta = self._mark_todo_status(
                    todo_list,
                    step.step_id,
                    TodoStatus.PENDING,
                    note="waiting_human:routed_side_effect_policy",
                    increment_attempt=False,
                )
                todo_revision += todo_delta
                return {
                    "task_status": TaskStatus.WAITING_HUMAN,
                    "human_interventions": state.get("human_interventions", 0) + 1,
                    "hitl_request": HITLRequest(
                        request_id=str(uuid4()),
                        reason="side_effect_requires_human",
                        context={
                            "step_id": step.step_id,
                            "capability": routed_capability,
                            "parameters": routed_parameters,
                        },
                        timeout_seconds=300,
                        user_explanation="This side-effect action requires human approval by policy.",
                        action_summary=action_desc,
                        risk_description="The action can modify external state.",
                        if_approved="The agent will execute this step.",
                        if_rejected="The agent will stop this step and replan or fail safely.",
                    ),
                    **resume_consumed_update,
                    **approval_consumed_update,
                    "todo_list": todo_list,
                    "todo_revision": todo_revision,
                    "last_update": datetime.now(UTC),
                }

            execution_config = self._core.resolve_execution_config(
                spec=routed_spec,
                step_execution_config=step.execution_config if routed_capability == step.capability else None,
            )

            retrieved_lessons = self._get_retrieved_lessons(state)
            retrieved_lessons_counts = self._get_retrieved_lessons_counts(state)
            past_lessons = self._past_lessons_consulted(state)
            repeated_mistake_guard = self._build_learning_repeat_guard(
                state=state,
                capability=routed_capability,
                parameters=routed_parameters,
            )
            if repeated_mistake_guard is not None:
                todo_list, todo_delta = self._mark_todo_status(
                    todo_list,
                    step.step_id,
                    TodoStatus.PENDING,
                    note="replan_prevent_repeated_mistake",
                    increment_attempt=False,
                )
                todo_revision += todo_delta
                memory_context = dict(state.get("memory_context") or {})
                history = list(memory_context.get("learning_prevention_history") or [])
                history.append(
                    {
                        "ts": int(time.time()),
                        "step_id": str(step.step_id),
                        "capability": str(routed_capability),
                        "reason": str(repeated_mistake_guard.get("reason") or ""),
                        "current_signature": str(repeated_mistake_guard.get("current_signature") or ""),
                    },
                )
                history = history[-24:]
                prevention_count = int(memory_context.get("learning_prevented_repeat_count") or 0) + 1
                memory_context["learning_prevention_history"] = history
                memory_context["learning_prevented_repeat_count"] = prevention_count
                await self._emit_event(
                    EventType.AGENT_ERROR,
                    {
                        "severity": "warning",
                        "code": "learning_prevented_repeated_action",
                        "message": "Execution blocked to avoid repeating a previously failed action signature",
                        "context": {
                            "step_id": str(step.step_id),
                            "capability": str(routed_capability),
                            "guard": repeated_mistake_guard,
                            "prevention_count": prevention_count,
                        },
                    },
                )
                if prevention_count >= 2:
                    return {
                        "plan": plan,
                        "task_status": TaskStatus.FAILED,
                        "error": "learning_broken_repeated_mistake",
                        "error_code": "learning_broken_repeated_mistake",
                        "error_details": repeated_mistake_guard,
                        "failed_steps": state.get("failed_steps", 0) + 1,
                        "memory_context": memory_context,
                        "current_observation": None,
                        **resume_consumed_update,
                        **approval_consumed_update,
                        "todo_list": todo_list,
                        "todo_revision": todo_revision,
                        "last_update": datetime.now(UTC),
                    }
                return {
                    "plan": None,
                    "task_status": TaskStatus.EXECUTING,
                    "error": "learning_prevented_repeated_action",
                    "error_code": "learning_prevented_repeated_action",
                    "error_details": repeated_mistake_guard,
                    "todo_items_replanned": int(state.get("todo_items_replanned", 0)) + 1,
                    "memory_context": memory_context,
                    "current_observation": None,
                    **resume_consumed_update,
                    **approval_consumed_update,
                    "todo_list": todo_list,
                    "todo_revision": todo_revision,
                    "last_update": datetime.now(UTC),
                }

            selection_needs_live_mcp = routed_capability.startswith("cursor.") or str(state.get("domain", "")).strip().lower() in {"cursor", "desktop"}
            mcp_selection = select_mcp_for_step(
                capability=routed_capability,
                domain=str(state.get("domain", "")),
                session_id=str(state.get("session_id", "unknown")),
                user_preferences=user_preferences,
                tenant_id=str(state.get("tenant_id", "")) or None,
                mcp_client=get_mcp_client() if selection_needs_live_mcp else None,
            )
            preferred_mcp_server = mcp_selection.selected_server
            call = CapabilityCall(
                capability=routed_capability,
                parameters=routed_parameters,
                context=ContractExecutionContext(
                    trace_id=state["trace_id"],
                    step_id=step.step_id,
                    session_id=state["session_id"],
                    domain=state["domain"],
                    retry_count=max(0, int(step.retries)),
                    attempt=max(1, step.retries + 1),
                    trust_level=state.get("current_risk_level"),
                    routing_decision_id=routing_decision_id,
                    metadata={
                        "user_id": state.get("user_id", "unknown"),
                        "goal_domain": state.get("domain", "job_apply"),
                        "user_preferences": user_preferences,
                        "automation_mode": automation_mode,
                        "approved_domains": approved_domains,
                        "domain_scope_source": "user_goal",
                        "retrieved_lessons": retrieved_lessons,
                        "retrieved_lessons_counts": retrieved_lessons_counts,
                        "past_lessons_consulted": past_lessons,
                        "coordination_decision": final_decision.to_log_dict(),
                        "expected_output_keys": list(routed_spec.expected_output_keys) if routed_spec is not None else [],
                        **({"preferred_mcp_server": preferred_mcp_server} if preferred_mcp_server else {}),
                        **(
                            {"mcp_server": preferred_mcp_server}
                            if preferred_mcp_server and bool(mcp_selection.required)
                            else {}
                        ),
                        **({"mcp_fallback_servers": list(mcp_selection.fallback_servers)} if mcp_selection.fallback_servers else {}),
                        "mcp_selection": mcp_selection.to_metadata(),
                        **approval_metadata,
                    },
                ),
                execution_config=execution_config,
                intent_id=intent_id,
            )
            call.ensure_idempotency_key()
            # Keep backward compatibility with tests/mocks patching get_hand here.
            from aria.core.hand import executor as hand_executor_module  # noqa: PLC0415

            hand_executor_module.get_hand = get_hand
            attempted_execution = True
            pre_action_state_snapshot = self._capture_pre_action_state_snapshot(
                state=state,
                capability=routed_capability,
                parameters=routed_parameters,
            )
            execution_result = await get_hand_executor().execute(call)
            execution_result = self._attach_pre_action_state_snapshot(
                execution_result=execution_result,
                pre_action_state=pre_action_state_snapshot,
            )
            execution_result = self._annotate_execution_result_structural_observation(
                state=state,
                execution_result=execution_result,
                capability=routed_capability,
                parameters=routed_parameters,
            )
            execution_result = self._annotate_execution_result_semantics(
                state=state,
                execution_result=execution_result,
                capability=routed_capability,
                parameters=routed_parameters,
                expected_output_keys=(
                    list(routed_spec.expected_output_keys) if routed_spec is not None else []
                ),
            )
            execution_result = self._annotate_execution_result_structure_representation(
                execution_result=execution_result,
            )
            execution_result = self._annotate_unified_failure_type(
                state=state,
                execution_result=execution_result,
                planner_context=None,
            )
            execution_result = self._annotate_execution_result_inferred_schema(
                execution_result=execution_result,
            )
            execution_result = self._annotate_execution_result_state_diff(
                state=state,
                execution_result=execution_result,
                capability=routed_capability,
                parameters=routed_parameters,
                execution_record=execution_record,
            )
            execution_result = self._annotate_execution_result_drift_report(
                state=state,
                execution_result=execution_result,
                execution_record=execution_record,
            )
            execution_result = self._attach_adaptive_decision_summary(
                execution_result=execution_result,
                execution_record=execution_record,
                adaptive_decision_summary=adaptive_decision_summary,
            )
            execution_result = self._annotate_execution_result_world_model(
                state=state,
                execution_result=execution_result,
                capability=routed_capability,
                parameters=routed_parameters,
                execution_record=execution_record,
            )
            execution_result = self._annotate_execution_result_hierarchical_phase49(
                state=state,
                execution_result=execution_result,
                execution_record=execution_record,
                automation_mode=automation_mode,
            )
            execution_result = self._annotate_execution_result_multi_view_phase50(
                state=state,
                execution_result=execution_result,
                execution_record=execution_record,
                capability=routed_capability,
                parameters=routed_parameters,
            )
            execution_result = self._annotate_execution_result_planner_policy_learning_phase51(
                state=state,
                execution_result=execution_result,
                execution_record=execution_record,
                capability=routed_capability,
            )
            execution_result = self._annotate_execution_result_skill_library_phase52(
                state=state,
                execution_result=execution_result,
                execution_record=execution_record,
                capability=routed_capability,
                parameters=routed_parameters,
            )
            execution_result = self._annotate_execution_result_learning_driven_phase53(
                state=state,
                execution_result=execution_result,
                execution_record=execution_record,
                capability=routed_capability,
                parameters=routed_parameters,
            )
            execution_result = self._annotate_execution_result_observation_fabric_phase55(
                state=state,
                execution_result=execution_result,
                execution_record=execution_record,
                capability=routed_capability,
                parameters=routed_parameters,
            )
            execution_result = self._annotate_execution_result_state_sufficiency_phase54(
                state=state,
                execution_result=execution_result,
                execution_record=execution_record,
                capability=routed_capability,
                parameters=routed_parameters,
            )
            execution_result = await self._annotate_execution_result_teacher_judge_phase56(
                state=state,
                execution_result=execution_result,
                execution_record=execution_record,
                step=step,
                capability=routed_capability,
                parameters=routed_parameters,
            )
            runtime_current_url: str | None = None
            if getattr(execution_result, "observation", None) is not None:
                observation_payload = execution_result.observation
                if isinstance(observation_payload, dict):
                    candidate = observation_payload.get("current_url")
                else:
                    candidate = getattr(observation_payload, "current_url", None)
                if isinstance(candidate, str) and candidate.strip():
                    runtime_current_url = candidate.strip()
            mcp_selection_outcome = self._record_mcp_selection_outcome_for_execution(
                capability=routed_capability,
                session_id=str(state.get("session_id") or ""),
                selection=mcp_selection,
                execution_result=execution_result,
            )
            if mcp_selection_outcome and isinstance(execution_result.result, dict):
                execution_result.result.setdefault("mcp_selection_outcome", mcp_selection_outcome)
            result = CapabilityResult(
                success=execution_result.success,
                data=execution_result.result or {},
                error=execution_result.error.message if execution_result.error else None,
            )
            result.data = self._merge_semantic_fields_into_payload(
                payload=result.data,
                execution_result=execution_result,
            )
            result.data = self._merge_error_details_into_result_payload(
                payload=result.data,
                error_details=(
                    dict(execution_result.error.details)
                    if getattr(execution_result, "error", None) is not None
                    and isinstance(getattr(execution_result.error, "details", None), dict)
                    else None
                ),
            )

            # Action-level learning correlation log for every executed capability.
            try:
                from aria.core.learning.lessons import append_learning_event  # noqa: PLC0415

                append_learning_event(
                    path=self._learning_log_path(state),
                    payload={
                        "type": "action_correlation",
                        "action": str(step.capability),
                        "reasoning": str(state.get("reasoning_trace") or "")[:800],
                        "past_lessons_consulted": past_lessons,
                        "lesson_influence": "retrieved_lessons_injected" if past_lessons else "",
                        "confidence": 0.7,
                        "alternatives_considered": ["replan", "request_human", "stop"],
                        "why_this_action": "next_plan_step",
                        "result": {
                            "success": result.success,
                            "error": result.error,
                            "data": result.data,
                            "unified_failure_type": (
                                str(getattr(execution_result, "unified_failure_type", UnifiedFailureType.NONE).value)
                                if hasattr(getattr(execution_result, "unified_failure_type", None), "value")
                                else str(getattr(execution_result, "unified_failure_type", UnifiedFailureType.NONE) or "none")
                            ),
                            "observable_effect_occurred": (
                                (result.data or {}).get("state_diff_report") or {}
                            ).get("effect_occurred")
                            if isinstance(result.data, dict)
                            else None,
                            "observable_state_diff_type": (
                                (result.data or {}).get("state_diff_report") or {}
                            ).get("diff_type")
                            if isinstance(result.data, dict)
                            else None,
                        },
                    },
                )
            except Exception:
                pass

            if not result.success and isinstance(result.data, dict):
                if bool(result.data.get("anti_bot_detected")):
                    screenshot_path = await self._capture_failure_screenshot(state, label="anti_bot_detected")
                    try:
                        await self._emit_event(
                            EventType.AGENT_ERROR,
                            {
                                "severity": "error",
                                "code": "anti_bot_detected",
                                "message": "Anti-bot / rate limiting detected",
                                "context": {
                                    "capability": step.capability,
                                    "url": result.data.get("url"),
                                    "status": result.data.get("status"),
                                    "tier": result.data.get("tier"),
                                    "screenshot_path": screenshot_path,
                                },
                            },
                        )
                    except Exception as exc:  # noqa: BLE001
                        logger.debug("Failed to emit anti_bot_detected event", error=str(exc))
                    await asyncio.sleep(self._exponential_backoff_seconds(step.retries + 1))

                safety_decision = result.data.get("safety_decision")
                if result.data.get("effect_unknown") is True:
                    # Never re-plan or automatically repeat an ambiguous effect.
                    safety_decision = "block"

                if safety_decision == "require_human":
                    hitl_payload = result.data.get("hitl_request") or {}
                    if automation_mode:
                        screenshot_path = await self._capture_failure_screenshot(state, label="safety_block")
                        try:
                            await self._emit_event(
                                EventType.AGENT_ERROR,
                                {
                                    "severity": "error",
                                    "code": "safety_block",
                                    "message": "SafetyGate requested human confirmation in automation mode",
                                    "context": {
                                        "capability": step.capability,
                                        "hitl_request": hitl_payload,
                                        "screenshot_path": screenshot_path,
                                    },
                                },
                            )
                        except Exception as exc:  # noqa: BLE001
                            logger.debug("Failed to emit safety block", error=str(exc))
                        await asyncio.sleep(self._exponential_backoff_seconds(step.retries + 1))
                    else:
                        todo_list, todo_delta = self._mark_todo_status(
                            todo_list,
                            step.step_id,
                            TodoStatus.PENDING,
                            note="waiting_human:safety",
                            increment_attempt=False,
                        )
                        todo_revision += todo_delta
                        ctx = hitl_payload.get("context", {})
                        cap = ctx.get("capability") or step.capability
                        action_desc = step.action or str(cap)
                        return {
                            "task_status": TaskStatus.WAITING_HUMAN,
                            "hitl_request": HITLRequest(
                                request_id=hitl_payload.get("request_id", str(uuid4())),
                                reason=hitl_payload.get("reason", "safety"),
                                context=ctx,
                                timeout_seconds=hitl_payload.get("timeout_seconds", 300),
                                user_explanation=hitl_payload.get("user_explanation") or "Safety check requires your approval.",
                                action_summary=hitl_payload.get("action_summary") or action_desc,
                                risk_description=hitl_payload.get("risk_description") or "The action may have safety implications.",
                                if_approved=hitl_payload.get("if_approved") or "The agent will proceed.",
                                if_rejected=hitl_payload.get("if_rejected") or "The action will be blocked.",
                            ),
                            "last_result": result.data,
                            "todo_list": todo_list,
                            "todo_revision": todo_revision,
                            "last_update": datetime.now(UTC),
                        }

                if safety_decision == "block":
                    blocked_unified_failure_type = self._classify_capability_result_unified_failure(
                        state=state,
                        step=step,
                        result=result,
                    )
                    if isinstance(result.data, dict):
                        result.data["unified_failure_type"] = blocked_unified_failure_type.value
                    step.status = StepStatus.FAILED
                    step.error = result.error
                    execution_record.unified_failure_type = blocked_unified_failure_type
                    execution_record.mark_completed(
                        success=False,
                        result=result.data,
                        error=result.error,
                    )
                    todo_list, todo_delta = self._mark_todo_status(
                        todo_list,
                        step.step_id,
                        TodoStatus.FAILED,
                        note=f"safety_block:{result.error or ''}",
                        increment_attempt=False,
                    )
                    todo_revision += todo_delta
                    return {
                        "plan": plan,
                        "task_status": TaskStatus.FAILED,
                        "error": result.error,
                        "failed_steps": state.get("failed_steps", 0) + 1,
                        "todo_list": todo_list,
                        "todo_revision": todo_revision,
                        "last_update": datetime.now(UTC),
                    }

                if safety_decision == "rate_limited":
                    retry_after = result.data.get("retry_after")
                    delay = self._exponential_backoff_seconds(step.retries + 1)
                    try:
                        if retry_after is not None:
                            delay = max(0, int(float(retry_after)))
                    except (TypeError, ValueError):
                        delay = self._exponential_backoff_seconds(step.retries + 1)
                    await asyncio.sleep(delay)

            if result.success:
                runtime_guard = self._core.enforce_runtime_destination(
                    domain=str(state.get("domain") or "job_apply"),
                    capability=routed_capability,
                    result_payload=result.data if isinstance(result.data, dict) else {},
                    runtime_url=runtime_current_url,
                    approved_domains=approved_domains,
                    automation_mode=automation_mode,
                )
                if not runtime_guard.allowed:
                    await self._emit_event(
                        EventType.AGENT_ERROR,
                        {
                            "severity": "error",
                            "code": runtime_guard.error_code or "runtime_domain_violation",
                            "message": runtime_guard.reason or "Runtime destination blocked",
                            "context": {
                                "capability": routed_capability,
                                "url": runtime_guard.url,
                            },
                        },
                    )
                    if runtime_guard.require_human and not automation_mode:
                        todo_list, todo_delta = self._mark_todo_status(
                            todo_list,
                            step.step_id,
                            TodoStatus.PENDING,
                            note="waiting_human:runtime_domain",
                            increment_attempt=False,
                        )
                        todo_revision += todo_delta
                        action_desc = step.action or routed_capability
                        return {
                            "task_status": TaskStatus.WAITING_HUMAN,
                            "human_interventions": state.get("human_interventions", 0) + 1,
                            "hitl_request": HITLRequest(
                                request_id=str(uuid4()),
                                reason="runtime_domain_requires_human",
                                context={
                                    "step_id": step.step_id,
                                    "capability": routed_capability,
                                    "url": runtime_guard.url,
                                    "reason": runtime_guard.reason,
                                },
                                timeout_seconds=300,
                                user_explanation="Destination domain needs your approval before proceeding.",
                                action_summary=action_desc,
                                risk_description=runtime_guard.reason,
                                if_approved="The agent will continue execution on this destination.",
                                if_rejected="The step will be blocked.",
                            ),
                            "todo_list": todo_list,
                            "todo_revision": todo_revision,
                            "last_update": datetime.now(UTC),
                        }
                    result.success = False
                    result.error = runtime_guard.reason or "runtime_domain_violation"
                    result.data = dict(result.data or {})
                    result.data["error_code"] = runtime_guard.error_code or "runtime_domain_violation"
                    result.data["runtime_url"] = runtime_guard.url

            final_unified_failure_type = self._classify_capability_result_unified_failure(
                state=state,
                step=step,
                result=result,
            )
            if isinstance(result.data, dict):
                result.data["unified_failure_type"] = final_unified_failure_type.value

            if result.success:
                step.status = StepStatus.COMPLETED
                step.result = result.data
                execution_record.unified_failure_type = final_unified_failure_type
                todo_list, todo_delta = self._mark_todo_status(
                    todo_list,
                    step.step_id,
                    TodoStatus.COMPLETED,
                    note="execution_succeeded",
                    increment_attempt=False,
                )
                todo_revision += todo_delta
                execution_record.mark_completed(
                    success=True,
                    result=result.data,
                )
                await self._emit_event(
                    EventType.BRAIN_STEP_COMPLETED,
                    {
                        "step_id": step.step_id,
                        "success": True,
                        "unified_failure_type": final_unified_failure_type.value,
                        "result": result.data,
                    },
                )

                plan.current_step_index += 1

                update: dict = {
                    "plan": plan,
                    "last_action": {
                        "capability": step.capability,
                        "params": step.parameters,
                    },
                    "last_result": result.data,
                    "successful_steps": state.get("successful_steps", 0) + 1,
                    "current_observation": None,  # Force re-observation
                    "hitl_response": None,
                    **resume_consumed_update,
                    **approval_consumed_update,
                    "todo_list": todo_list,
                    "todo_revision": todo_revision,
                    "last_update": datetime.now(UTC),
                }

                if plan.is_complete:
                    update["task_status"] = TaskStatus.COMPLETED

                return update

            step.retries += 1
            if step.retries >= step.max_retries:
                step.status = StepStatus.FAILED
                step.error = result.error
                todo_list, todo_delta = self._mark_todo_status(
                    todo_list,
                    step.step_id,
                    TodoStatus.FAILED,
                    note=f"execution_failed:{result.error or ''}",
                    increment_attempt=True,
                )
                todo_revision += todo_delta
                execution_record.retry_count = step.retries
                execution_record.unified_failure_type = final_unified_failure_type
                execution_record.mark_completed(
                    success=False,
                    result=result.data,
                    error=result.error,
                )
                await self._emit_event(
                    EventType.BRAIN_STEP_COMPLETED,
                    {
                        "step_id": step.step_id,
                        "success": False,
                        "unified_failure_type": final_unified_failure_type.value,
                        "error": result.error,
                    },
                )

                plan_attempts = int(state.get("plan_attempts", 0))
                max_plan_attempts = int(state.get("max_plan_attempts", 5))
                if plan_attempts < max_plan_attempts:
                    summaries, _lesson_id, learning_broken = await self._record_attempt_failure_and_store_lesson(
                        state,
                        error_text=str(result.error or ""),
                        failed_step_id=str(step.step_id),
                        failed_capability=str(step.capability),
                        failed_parameters=dict(step.parameters or {}),
                    )
                    if learning_broken:
                        return {
                            "plan": plan,
                            "task_status": TaskStatus.FAILED,
                            "error": "learning_broken_repeated_mistake",
                            "failed_steps": state.get("failed_steps", 0) + 1,
                            "attempt_summaries": summaries,
                            "current_observation": None,
                            **resume_consumed_update,
                            **approval_consumed_update,
                            "todo_list": todo_list,
                            "todo_revision": todo_revision,
                            "last_update": datetime.now(UTC),
                        }

                    return {
                        "plan": None,
                        "todo_items_replanned": int(state.get("todo_items_replanned", 0)) + 1,
                        "error": str(result.error or ""),
                        "failed_steps": state.get("failed_steps", 0) + 1,
                        "attempt_summaries": summaries,
                        "current_observation": None,
                        **resume_consumed_update,
                        **approval_consumed_update,
                        "todo_list": todo_list,
                        "todo_revision": todo_revision,
                        "last_update": datetime.now(UTC),
                    }

                return {
                    "plan": plan,
                    "task_status": TaskStatus.FAILED,
                    "error": f"Step {step.step_id} failed: {result.error}",
                    "failed_steps": state.get("failed_steps", 0) + 1,
                    "current_observation": None,
                    **resume_consumed_update,
                    **approval_consumed_update,
                    "todo_list": todo_list,
                    "todo_revision": todo_revision,
                    "last_update": datetime.now(UTC),
                }

            logger.warning(
                "Step failed, will retry",
                step_id=step.step_id,
                retry=step.retries,
                error=result.error,
            )
            execution_record.retry_count = step.retries
            execution_record.unified_failure_type = final_unified_failure_type
            execution_record.mark_completed(
                success=False,
                result=result.data,
                error=result.error,
            )
            todo_list, todo_delta = self._mark_todo_status(
                todo_list,
                step.step_id,
                TodoStatus.PENDING,
                note=f"retrying:{result.error or ''}",
                increment_attempt=True,
            )
            todo_revision += todo_delta
            return {
                "plan": plan,
                "retry_count": state["retry_count"] + 1,
                "current_observation": None,
                **resume_consumed_update,
                **approval_consumed_update,
                "todo_list": todo_list,
                "todo_revision": todo_revision,
                "last_update": datetime.now(UTC),
            }

        except Exception as exc:
            logger.exception("Execution error", step_id=step.step_id)
            step.status = StepStatus.FAILED
            step.error = str(exc)
            todo_list, todo_delta = self._mark_todo_status(
                todo_list,
                step.step_id,
                TodoStatus.FAILED,
                note=f"execution_exception:{exc}",
                increment_attempt=True,
            )
            todo_revision += todo_delta
            if execution_record is not None:
                execution_record.unified_failure_type = UnifiedFailureType.PLAN_ERROR
                execution_record.mark_completed(success=False, error=str(exc))
            return {
                "plan": plan,
                "task_status": TaskStatus.FAILED,
                "error": str(exc),
                "failed_steps": state.get("failed_steps", 0) + 1,
                "current_observation": None,
                **resume_consumed_update,
                **approval_consumed_update,
                "todo_list": todo_list,
                "todo_revision": todo_revision,
                "last_update": datetime.now(UTC),
            }

    async def _execute_brain_capability(
        self,
        *,
        state: AgentState,
        plan: Any,
        step: Any,
        todo_list: list[TodoItem],
        todo_revision: int,
    ) -> dict:
        """Execute internal brain.* capabilities without routing through Hand."""
        execution_record = record_execution(
            state,
            step_id=step.step_id,
            capability=step.capability,
            parameters=step.parameters,
        )
        pre_action_state_snapshot = self._capture_pre_action_state_snapshot(
            state=state,
            capability=str(step.capability),
            parameters=dict(step.parameters or {}),
        )
        semantic_result: ExecutionResult | None = None
        try:
            result_data = await self._dispatch_brain_capability(step.capability, state=state, step_id=step.step_id)
            semantic_result = ExecutionResult(
                call_id=f"brain:{step.step_id}",
                success=True,
                status="completed",
                result=dict(result_data) if isinstance(result_data, dict) else {"value": result_data},
            )
            semantic_result.mark_completed(success=True)
            semantic_result = self._attach_pre_action_state_snapshot(
                execution_result=semantic_result,
                pre_action_state=pre_action_state_snapshot,
            )
            semantic_result = self._annotate_execution_result_structural_observation(
                state=state,
                execution_result=semantic_result,
                capability=str(step.capability),
                parameters=dict(step.parameters or {}),
            )
            semantic_result = self._annotate_execution_result_semantics(
                state=state,
                execution_result=semantic_result,
                capability=str(step.capability),
                parameters=dict(step.parameters or {}),
            )
            semantic_result = self._annotate_execution_result_structure_representation(
                execution_result=semantic_result,
            )
            semantic_result = self._annotate_unified_failure_type(
                state=state,
                execution_result=semantic_result,
                planner_context=None,
            )
            semantic_result = self._annotate_execution_result_inferred_schema(
                execution_result=semantic_result,
            )
            semantic_result = self._annotate_execution_result_state_diff(
                state=state,
                execution_result=semantic_result,
                capability=str(step.capability),
                parameters=dict(step.parameters or {}),
                execution_record=execution_record,
            )
            semantic_result = self._annotate_execution_result_drift_report(
                state=state,
                execution_result=semantic_result,
                execution_record=execution_record,
            )
            semantic_result = self._attach_adaptive_decision_summary(
                execution_result=semantic_result,
                execution_record=execution_record,
                adaptive_decision_summary=(state.get("memory_context") or {}).get("adaptive_decision")
                if isinstance(state.get("memory_context"), dict)
                else None,
            )
            semantic_result = self._annotate_execution_result_world_model(
                state=state,
                execution_result=semantic_result,
                capability=str(step.capability),
                parameters=dict(step.parameters or {}),
                execution_record=execution_record,
            )
            semantic_result = self._annotate_execution_result_hierarchical_phase49(
                state=state,
                execution_result=semantic_result,
                execution_record=execution_record,
                automation_mode=bool(state.get("automation_mode", False)),
            )
            semantic_result = self._annotate_execution_result_multi_view_phase50(
                state=state,
                execution_result=semantic_result,
                execution_record=execution_record,
                capability=str(step.capability),
                parameters=dict(step.parameters or {}),
            )
            semantic_result = self._annotate_execution_result_planner_policy_learning_phase51(
                state=state,
                execution_result=semantic_result,
                execution_record=execution_record,
                capability=str(step.capability),
            )
            semantic_result = self._annotate_execution_result_skill_library_phase52(
                state=state,
                execution_result=semantic_result,
                execution_record=execution_record,
                capability=str(step.capability),
                parameters=dict(step.parameters or {}),
            )
            semantic_result = self._annotate_execution_result_learning_driven_phase53(
                state=state,
                execution_result=semantic_result,
                execution_record=execution_record,
                capability=str(step.capability),
                parameters=dict(step.parameters or {}),
            )
            semantic_result = self._annotate_execution_result_observation_fabric_phase55(
                state=state,
                execution_result=semantic_result,
                execution_record=execution_record,
                capability=str(step.capability),
                parameters=dict(step.parameters or {}),
            )
            semantic_result = self._annotate_execution_result_state_sufficiency_phase54(
                state=state,
                execution_result=semantic_result,
                execution_record=execution_record,
                capability=str(step.capability),
                parameters=dict(step.parameters or {}),
            )
            semantic_result = await self._annotate_execution_result_teacher_judge_phase56(
                state=state,
                execution_result=semantic_result,
                execution_record=execution_record,
                step=step,
                capability=str(step.capability),
                parameters=dict(step.parameters or {}),
            )
            if isinstance(result_data, dict):
                result_data = self._merge_semantic_fields_into_payload(
                    payload=result_data,
                    execution_result=semantic_result,
                )
            self._append_learning_outcome_event(
                state=state,
                capability=str(step.capability),
                success=True,
                result_payload=result_data if isinstance(result_data, dict) else None,
                error_text=None,
            )
        except Exception as exc:  # noqa: BLE001
            error_text = str(exc)
            step.retries += 1
            execution_record.retry_count = step.retries
            failed_brain_result = ExecutionResult(
                call_id=f"brain:{step.step_id}",
                success=False,
                status="failed",
                error=ExecutionError(
                    code="BRAIN_CAPABILITY_FAILED",
                    message=error_text,
                    recoverable=True,
                    category=ErrorCategory.UNKNOWN,
                ),
                result={"capability": str(step.capability), "parameters": dict(step.parameters or {})},
            )
            failed_brain_result.mark_completed(success=False)
            failed_brain_result = self._attach_pre_action_state_snapshot(
                execution_result=failed_brain_result,
                pre_action_state=pre_action_state_snapshot,
            )
            failed_brain_result = self._annotate_execution_result_structural_observation(
                state=state,
                execution_result=failed_brain_result,
                capability=str(step.capability),
                parameters=dict(step.parameters or {}),
            )
            failed_brain_result = self._annotate_execution_result_semantics(
                state=state,
                execution_result=failed_brain_result,
                capability=str(step.capability),
                parameters=dict(step.parameters or {}),
            )
            failed_brain_result = self._annotate_execution_result_structure_representation(
                execution_result=failed_brain_result,
            )
            failed_brain_result = self._annotate_unified_failure_type(
                state=state,
                execution_result=failed_brain_result,
                planner_context=None,
            )
            failed_brain_result = self._annotate_execution_result_inferred_schema(
                execution_result=failed_brain_result,
            )
            failed_brain_result = self._annotate_execution_result_state_diff(
                state=state,
                execution_result=failed_brain_result,
                capability=str(step.capability),
                parameters=dict(step.parameters or {}),
                execution_record=execution_record,
            )
            failed_brain_result = self._annotate_execution_result_drift_report(
                state=state,
                execution_result=failed_brain_result,
                execution_record=execution_record,
            )
            failed_brain_result = self._attach_adaptive_decision_summary(
                execution_result=failed_brain_result,
                execution_record=execution_record,
                adaptive_decision_summary=(state.get("memory_context") or {}).get("adaptive_decision")
                if isinstance(state.get("memory_context"), dict)
                else None,
            )
            failed_brain_result = self._annotate_execution_result_world_model(
                state=state,
                execution_result=failed_brain_result,
                capability=str(step.capability),
                parameters=dict(step.parameters or {}),
                execution_record=execution_record,
            )
            failed_brain_result = self._annotate_execution_result_hierarchical_phase49(
                state=state,
                execution_result=failed_brain_result,
                execution_record=execution_record,
                automation_mode=bool(state.get("automation_mode", False)),
            )
            failed_brain_result = self._annotate_execution_result_multi_view_phase50(
                state=state,
                execution_result=failed_brain_result,
                execution_record=execution_record,
                capability=str(step.capability),
                parameters=dict(step.parameters or {}),
            )
            failed_brain_result = self._annotate_execution_result_planner_policy_learning_phase51(
                state=state,
                execution_result=failed_brain_result,
                execution_record=execution_record,
                capability=str(step.capability),
            )
            failed_brain_result = self._annotate_execution_result_skill_library_phase52(
                state=state,
                execution_result=failed_brain_result,
                execution_record=execution_record,
                capability=str(step.capability),
                parameters=dict(step.parameters or {}),
            )
            failed_brain_result = self._annotate_execution_result_learning_driven_phase53(
                state=state,
                execution_result=failed_brain_result,
                execution_record=execution_record,
                capability=str(step.capability),
                parameters=dict(step.parameters or {}),
            )
            failed_brain_result = self._annotate_execution_result_observation_fabric_phase55(
                state=state,
                execution_result=failed_brain_result,
                execution_record=execution_record,
                capability=str(step.capability),
                parameters=dict(step.parameters or {}),
            )
            failed_brain_result = self._annotate_execution_result_state_sufficiency_phase54(
                state=state,
                execution_result=failed_brain_result,
                execution_record=execution_record,
                capability=str(step.capability),
                parameters=dict(step.parameters or {}),
            )
            failed_brain_result = await self._annotate_execution_result_teacher_judge_phase56(
                state=state,
                execution_result=failed_brain_result,
                execution_record=execution_record,
                step=step,
                capability=str(step.capability),
                parameters=dict(step.parameters or {}),
            )
            execution_record.unified_failure_type = failed_brain_result.unified_failure_type
            execution_record.mark_completed(success=False, error=error_text)
            self._append_learning_outcome_event(
                state=state,
                capability=str(step.capability),
                success=False,
                result_payload={"unified_failure_type": failed_brain_result.unified_failure_type.value},
                error_text=error_text,
            )

            if step.retries >= step.max_retries:
                # Replan on terminal step failure until max plan attempts reached.
                plan_attempts = int(state.get("plan_attempts", 0))
                max_plan_attempts = int(state.get("max_plan_attempts", 5))
                todo_list, todo_delta = self._mark_todo_status(
                    todo_list,
                    step.step_id,
                    TodoStatus.FAILED,
                    note=f"execution_failed:{error_text}",
                    increment_attempt=True,
                )
                todo_revision += todo_delta

                if plan_attempts < max_plan_attempts:
                    summaries, _lesson_id, learning_broken = await self._record_attempt_failure_and_store_lesson(
                        state,
                        error_text=error_text,
                        failed_step_id=str(step.step_id),
                        failed_capability=str(step.capability),
                        failed_parameters=dict(step.parameters or {}),
                    )
                    if learning_broken:
                        return {
                            "plan": plan,
                            "task_status": TaskStatus.FAILED,
                            "error": "learning_broken_repeated_mistake",
                            "failed_steps": state.get("failed_steps", 0) + 1,
                            "attempt_summaries": summaries,
                            "current_observation": None,
                            "todo_list": todo_list,
                            "todo_revision": todo_revision,
                            "last_update": datetime.now(UTC),
                        }

                    return {
                        "plan": None,
                        "todo_items_replanned": int(state.get("todo_items_replanned", 0)) + 1,
                        "error": error_text,
                        "failed_steps": state.get("failed_steps", 0) + 1,
                        "attempt_summaries": summaries,
                        "current_observation": None,
                        "todo_list": todo_list,
                        "todo_revision": todo_revision,
                        "last_update": datetime.now(UTC),
                    }

                step.status = StepStatus.FAILED
                step.error = error_text
                return {
                    "plan": plan,
                    "task_status": TaskStatus.FAILED,
                    "error": error_text,
                    "failed_steps": state.get("failed_steps", 0) + 1,
                    "current_observation": None,
                    "todo_list": todo_list,
                    "todo_revision": todo_revision,
                    "last_update": datetime.now(UTC),
                }

            todo_list, todo_delta = self._mark_todo_status(
                todo_list,
                step.step_id,
                TodoStatus.PENDING,
                note=f"retrying:{error_text}",
                increment_attempt=True,
            )
            todo_revision += todo_delta
            return {
                "plan": plan,
                "retry_count": state.get("retry_count", 0) + 1,
                "current_observation": None,
                "todo_list": todo_list,
                "todo_revision": todo_revision,
                "last_update": datetime.now(UTC),
            }

        # Success path
        step.status = StepStatus.COMPLETED
        step.result = result_data
        execution_record.unified_failure_type = semantic_result.unified_failure_type if semantic_result else UnifiedFailureType.NONE
        execution_record.mark_completed(success=True, result=result_data)
        todo_list, todo_delta = self._mark_todo_status(
            todo_list,
            step.step_id,
            TodoStatus.COMPLETED,
            note="execution_succeeded",
            increment_attempt=False,
        )
        todo_revision += todo_delta
        await self._emit_event(
            EventType.BRAIN_STEP_COMPLETED,
            {
                "step_id": step.step_id,
                "success": True,
                "unified_failure_type": (
                    semantic_result.unified_failure_type.value if semantic_result else UnifiedFailureType.NONE.value
                ),
                "result": result_data,
            },
        )
        plan.current_step_index += 1
        state_projection = self._project_brain_result_to_state(step.capability, result_data)
        update: dict = {
            "plan": plan,
            "last_action": {"capability": step.capability, "params": step.parameters},
            "last_result": result_data,
            "successful_steps": state.get("successful_steps", 0) + 1,
            "current_observation": None,
            "hitl_response": None,
            "todo_list": todo_list,
            "todo_revision": todo_revision,
            "last_update": datetime.now(UTC),
            **state_projection,
        }
        if plan.is_complete:
            update["task_status"] = TaskStatus.COMPLETED
        return update

    async def _dispatch_brain_capability(
        self,
        capability: str,
        *,
        state: AgentState,
        step_id: str,
    ) -> dict[str, Any]:
        """Dispatch internal brain.* capabilities."""
        cap = str(capability or "").strip().lower()
        if cap == "brain.verify_product_page":
            return await self._brain_verify_product_page(state, step_id=step_id)
        if cap == "brain.discover_seller_area":
            return await self._brain_discover_seller_area(state, step_id=step_id)
        if cap == "brain.extract_and_persist_offers":
            return await self._brain_extract_and_persist_offers(state, step_id=step_id)
        if cap == "brain.validate_offers":
            return await self._brain_validate_offers(state, step_id=step_id)
        if cap == "brain.write_excel":
            return await self._brain_write_excel(state, step_id=step_id)
        if cap == "brain.verify_learning_pipeline":
            return await self._brain_verify_learning_pipeline(state, step_id=step_id)
        if cap == "brain.write_run_report":
            return await self._brain_write_run_report(state, step_id=step_id)
        raise ValueError(f"Unknown brain capability: {capability}")

    @staticmethod
    def _project_brain_result_to_state(capability: str, result_data: Any) -> dict[str, Any]:
        """Project selected brain capability outputs into graph state.

        LangGraph state transitions are update-dict driven. Capability handlers must
        return explicit state projections for cross-step fields that downstream steps
        depend on (e.g. excel path/checksum for report generation).
        """
        if not isinstance(result_data, dict):
            return {}

        projected: dict[str, Any] = {}
        cap = str(capability or "").strip().lower()

        def _set_non_empty(key: str, value: Any) -> None:  # noqa: ANN401
            if value is None:
                return
            if isinstance(value, str):
                if not value.strip():
                    return
                projected[key] = value
                return
            projected[key] = value

        if cap == "brain.write_excel":
            _set_non_empty("excel_absolute_path", result_data.get("excel_absolute_path") or result_data.get("excel_path"))
            _set_non_empty("excel_sha256", result_data.get("excel_sha256"))
            return projected

        if cap == "brain.extract_and_persist_offers":
            _set_non_empty(
                "partial_results_jsonl_path",
                result_data.get("partial_results_jsonl_path") or result_data.get("jsonl_path"),
            )
            return projected

        # Generic pass-through for stable run-level state keys.
        for key in ("run_output_dir", "learning_events_path", "infra_health_status"):
            _set_non_empty(key, result_data.get(key))

        return projected

    @staticmethod
    def _learning_log_path(state: AgentState) -> Path:
        raw = str(state.get("learning_events_path") or "").strip()
        if raw:
            return Path(raw)
        # Fallback to project-relative reports location.
        return Path("reports") / "agent_learning_events.jsonl"

    def _get_learning_metadata_index(self) -> LearningMetadataIndex | None:
        if self._learning_metadata_index is not None:
            return self._learning_metadata_index
        try:
            base = Path(get_settings().learning.artifacts_dir)
            db_path = base / "learning_index" / "learning_index.db"
            self._learning_metadata_index = LearningMetadataIndex(db_path=db_path)
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to initialize LearningMetadataIndex", error=str(exc))
            return None
        return self._learning_metadata_index

    @staticmethod
    def _teacher_judge_runtime_enabled() -> bool:
        cfg = get_settings().teacher_judge
        teacher_mode = str(cfg.teacher.mode or "").strip().lower()
        judge_mode = str(cfg.judge.mode or "").strip().lower()
        return bool(
            cfg.teacher.enabled
            and cfg.judge.enabled
            and teacher_mode not in {"", "off", "disabled"}
            and judge_mode not in {"", "off", "disabled"}
        )

    def _get_teacher_judge_pipeline(self) -> TeacherJudgeMiniPipeline | None:
        if self._teacher_judge_pipeline is not None:
            return self._teacher_judge_pipeline
        if not self._teacher_judge_runtime_enabled():
            return None
        try:
            settings = get_settings()
            producer = TeacherJudgeKafkaProducer(schema_version="1.0")
            learning_root = Path(settings.learning.artifacts_dir) / "teacher_judge_runtime"
            learning_pipeline = JudgeGatedLearningPipeline(
                base_dir=str(learning_root),
                producer=producer,
                apply_mode=str(settings.teacher_judge.learning.apply_mode or "shadow"),
            )
            judge_adapter = StubJudgeAdapter(
                verdict_payload={
                    "accept": True,
                    "score": 87,
                    "risk": "low",
                    "reason_codes": ["runtime_teacher_judge_auto_accept"],
                    "required_changes": [],
                    "confidence": 0.85,
                },
            )
            self._teacher_judge_pipeline = TeacherJudgeMiniPipeline(
                producer=producer,
                learning_pipeline=learning_pipeline,
                flag_registry=PolicyPatchFlagRegistry(producer=producer),
                metrics=TeacherJudgeCounterRegistry(producer=producer),
                judge_adapter=judge_adapter,
            )
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to initialize teacher/judge runtime pipeline", error=str(exc))
            return None
        return self._teacher_judge_pipeline

    async def _run_teacher_judge_runtime_phase56(
        self,
        *,
        state: AgentState,
        step: Any,  # noqa: ANN401
        capability: str,
        trigger_reason: str | None,
        high_risk_action: bool,
        decision_context: Any,  # noqa: ANN401
        current_error_text: str | None,
    ) -> dict[str, Any] | None:
        pipeline = self._get_teacher_judge_pipeline()
        if pipeline is None:
            return None

        user_id = str(state.get("user_id") or "default")
        user_hash = hashlib.sha256(user_id.encode("utf-8")).hexdigest()[:16]
        step_id = str(getattr(step, "step_id", "") or "")
        trace_id = str(state.get("trace_id") or "")
        run_id = str(state.get("session_id") or "")
        identity = RunIdentity(
            user_id_hash=user_hash,
            trace_id=trace_id,
            run_id=run_id,
            step_id=step_id,
            agent_id="brain_executor",
        )

        goal = str(state.get("goal") or "").replace("\n", " ").strip()
        if not goal:
            goal = "No goal context."
        task_summary = f"Goal: {goal[:180]}"
        current_plan = f"step={step_id or 'unknown'} capability={str(capability or 'unknown')[:80]}"
        history = state.get("execution_history", []) if isinstance(state, dict) else []
        recent_steps: list[dict[str, Any]] = []
        if isinstance(history, list):
            for item in history[-8:]:
                if not isinstance(item, dict):
                    continue
                rec_step_id = str(item.get("step_id") or "unknown")
                rec_capability = str(item.get("capability") or "unknown")
                status = "ok" if bool(item.get("success", False)) else "warn"
                recent_steps.append(
                    {
                        "step_id": rec_step_id,
                        "summary": f"{rec_step_id}:{rec_capability}",
                        "status": status,
                    },
                )
        while len(recent_steps) < 5:
            idx = len(recent_steps) + 1
            recent_steps.append(
                {
                    "step_id": f"runtime_pad_{idx}",
                    "summary": "Runtime context placeholder.",
                    "status": "info",
                },
            )

        decision_digest_payload = {
            "decision_id": str(getattr(decision_context, "decision_id", "") or ""),
            "decision_type": str(getattr(decision_context, "decision_type", "") or ""),
            "capability": str(capability or ""),
            "trigger_reason": str(trigger_reason or ""),
        }
        decision_context_digest = json.dumps(
            decision_digest_payload,
            ensure_ascii=False,
            sort_keys=True,
        )

        mistake_payload = {
            "error_code": str(current_error_text or "runtime_teacher_trigger"),
            "what_happened": str(current_error_text or "runtime_teacher_trigger"),
            "what_to_do_instead": "Follow teacher critique and apply safer deterministic action.",
            "expected_outcome": "Lower repeat failures for the same capability and step context.",
            "category": "high_impact" if high_risk_action else "teacher_trigger",
            "trigger_reason": str(trigger_reason or "runtime_teacher_trigger"),
            "risk_level": "high" if high_risk_action else "medium",
        }
        try:
            result = await pipeline.run_high_impact(
                identity=identity,
                task_summary=task_summary,
                current_plan=current_plan,
                recent_steps=recent_steps,
                decision_context_digest=decision_context_digest,
                mistake_payload=mistake_payload,
            )
        except Exception as exc:  # noqa: BLE001
            logger.debug("Teacher/judge runtime pipeline call failed", error=str(exc))
            return None

        teacher_request_id = str((result.teacher_request or {}).get("event_id") or "").strip()
        teacher_critique_id = str((result.teacher_critique or {}).get("event_id") or "").strip()
        judge_verdict_id = str((result.judge_verdict or {}).get("event_id") or "").strip()
        if not teacher_request_id or not teacher_critique_id:
            return None

        applied = bool((result.learning_result or {}).get("applied"))
        outcome_after_apply = (
            "improved"
            if applied
            else str((result.learning_result or {}).get("reason") or "inconclusive")
        )
        rule_candidate = (result.teacher_critique or {}).get("policy_rule_candidate")
        suggestion_ids = []
        if isinstance(rule_candidate, dict):
            rid = str(rule_candidate.get("rule_id") or "").strip()
            if rid:
                suggestion_ids.append(rid)

        return {
            "teacher_request_id": teacher_request_id,
            "teacher_critique_id": teacher_critique_id,
            "judge_verdict_id": judge_verdict_id or None,
            "consumed_by_brain": True,
            "consumed_by_executor_policy": bool(applied),
            "judge_required": bool(high_risk_action),
            "outcome_after_apply": outcome_after_apply,
            "applied_suggestion_ids": suggestion_ids,
            "runtime_learning_result": dict(result.learning_result or {}),
            "runtime_trigger_name": str(result.trigger_name or ""),
        }

    @classmethod
    def _repeat_failure_signals_for_teacher(
        cls,
        state: AgentState,
        *,
        step_id: str,
        capability: str,
        current_failure_type: str | None,
        current_error_text: str | None,
        current_record: Any = None,  # noqa: ANN401
        max_items: int = 12,
    ) -> tuple[int, int]:
        history = state.get("execution_history", []) if isinstance(state, dict) else []
        typed_repeat = 0
        error_repeat = 0
        current_ft = str(current_failure_type or "").strip().lower()
        current_sig = cls._normalize_error_signature(current_error_text or "")
        scanned = 0
        for rec in reversed(history):
            if rec is current_record:
                continue
            rec_step = str(rec.get("step_id") if isinstance(rec, dict) else getattr(rec, "step_id", "") or "")
            rec_cap = str(rec.get("capability") if isinstance(rec, dict) else getattr(rec, "capability", "") or "")
            if rec_step != str(step_id) and rec_cap != str(capability):
                continue
            scanned += 1
            if scanned > max(1, int(max_items)):
                break
            rec_root = rec.get("root_cause_features") if isinstance(rec, dict) else getattr(rec, "root_cause_features", None)
            rec_ft: str | None = None
            if isinstance(rec_root, dict):
                rec_ft = str(rec_root.get("failure_type") or "").strip().lower() or None
            elif rec_root is not None:
                rec_ft = str(getattr(rec_root, "failure_type", "") or "").strip().lower() or None
            if current_ft and rec_ft and rec_ft == current_ft:
                typed_repeat += 1
            rec_error = rec.get("error") if isinstance(rec, dict) else getattr(rec, "error", None)
            rec_sig = cls._normalize_error_signature(str(rec_error or ""))
            if current_sig and rec_sig and rec_sig == current_sig:
                error_repeat += 1
        return typed_repeat, error_repeat

    @staticmethod
    def _action_expected_to_change_state_for_teacher(capability: str) -> bool:
        cap = str(capability or "").strip().lower()
        passive_prefixes = (
            "web.observe",
            "brain.verify_",
            "brain.validate_",
            "web.wait",
            "system.wait",
        )
        if any(cap.startswith(prefix) for prefix in passive_prefixes):
            return False
        if ".wait" in cap:
            return False
        return True

    async def _annotate_execution_result_teacher_judge_phase56(
        self,
        *,
        state: AgentState,
        execution_result: ExecutionResult,
        execution_record: Any,  # noqa: ANN401
        step: Any,  # noqa: ANN401
        capability: str,
        parameters: dict[str, Any] | None = None,
    ) -> ExecutionResult:
        """Attach teacher-trigger summary and teacher/judge evidence linkage (Phase D)."""
        if not isinstance(execution_result, ExecutionResult):
            return execution_result

        payload = execution_result.result if isinstance(execution_result.result, dict) else {}
        if not isinstance(payload, dict):
            payload = {}

        memory_context = state.get("memory_context")
        if not isinstance(memory_context, dict):
            memory_context = {}
            state["memory_context"] = memory_context
        tj_runtime = memory_context.get("teacher_judge_runtime")
        if not isinstance(tj_runtime, dict):
            tj_runtime = {}
            memory_context["teacher_judge_runtime"] = tj_runtime

        evidence_refs: list[Any] = []
        if getattr(execution_result, "evidence_bundle_ref", None) is not None:
            evidence_refs.append(execution_result.evidence_bundle_ref)

        decision_contexts: list[Any] = []
        if getattr(execution_result, "decision_context_summary", None) is not None:
            decision_contexts.append(execution_result.decision_context_summary)

        root_cause = getattr(execution_result, "root_cause_features", None)
        failure_type = None
        root_cause_conf = None
        effect_observed = None
        if root_cause is not None:
            try:
                failure_type = str(getattr(root_cause, "failure_type", "") or "") or None
                root_cause_conf = float(getattr(root_cause, "classification_confidence", 0.0))
                effect_observed = getattr(root_cause, "effect_observed", None)
            except Exception:  # noqa: BLE001
                pass

        state_diff_report = getattr(execution_result, "state_diff_report", None)
        if effect_observed is None and state_diff_report is not None:
            effect_observed = getattr(state_diff_report, "effect_occurred", None)

        current_error_text = None
        if execution_result.error is not None:
            current_error_text = str(getattr(execution_result.error, "message", "") or "")
        elif isinstance(payload.get("error"), str):
            current_error_text = str(payload.get("error") or "")

        same_typed_failure_repeat_count, same_error_signature_repeat_count = self._repeat_failure_signals_for_teacher(
            state,
            step_id=str(getattr(step, "step_id", "") or ""),
            capability=str(capability or ""),
            current_failure_type=failure_type,
            current_error_text=current_error_text,
            current_record=execution_record,
        )

        state_suff_summary = payload.get("state_sufficiency_summary")
        suff_assessment = state_suff_summary.get("assessment") if isinstance(state_suff_summary, dict) else None
        state_suff_verdict = (
            str((suff_assessment or {}).get("verdict") or "").strip().upper()
            if isinstance(suff_assessment, dict)
            else None
        )
        prior_suff_streak = int(tj_runtime.get("state_sufficiency_insufficient_streak", 0) or 0)
        if state_suff_verdict == "INSUFFICIENT":
            insuff_streak = prior_suff_streak + 1
        elif state_suff_verdict:
            insuff_streak = 0
        else:
            insuff_streak = prior_suff_streak
        tj_runtime["state_sufficiency_insufficient_streak"] = int(max(0, insuff_streak))

        step_id = str(getattr(step, "step_id", "") or "")
        now_ts = int(time.time())
        last_by_step = tj_runtime.get("last_teacher_trigger_ts_by_step")
        if not isinstance(last_by_step, dict):
            last_by_step = {}
            tj_runtime["last_teacher_trigger_ts_by_step"] = last_by_step
        try:
            last_step_trigger_ts = int(last_by_step.get(step_id, 0) or 0)
        except (TypeError, ValueError):
            last_step_trigger_ts = 0
        backoff_active = (now_ts - last_step_trigger_ts) < 20 if last_step_trigger_ts else False
        previous_teacher_triggers_in_run = int(tj_runtime.get("teacher_triggers_in_run", 0) or 0)

        decision_confidence = None
        decision_ctx = getattr(execution_result, "decision_context_summary", None)
        if decision_ctx is not None:
            try:
                decision_confidence = float(getattr(decision_ctx, "selection_confidence", 0.0))
            except Exception:  # noqa: BLE001
                decision_confidence = None

        high_risk_action = bool(getattr(step, "requires_human", False))
        retries = int(getattr(step, "retries", 0) or 0)
        max_retries = int(getattr(step, "max_retries", 0) or 0)

        trigger_inputs = TeacherTriggerInputs(
            selection_confidence=decision_confidence,
            decision_confidence=decision_confidence,
            high_risk_action=high_risk_action,
            same_typed_failure_repeat_count=int(same_typed_failure_repeat_count),
            same_error_signature_repeat_count=int(same_error_signature_repeat_count),
            retries_exhausted_soon=bool(max_retries > 0 and retries >= max(0, max_retries - 1)),
            state_sufficiency_verdict=state_suff_verdict,
            state_sufficiency_insufficient_streak=int(insuff_streak),
            effect_observed=effect_observed if isinstance(effect_observed, bool) else None,
            action_expected_to_change_state=self._action_expected_to_change_state_for_teacher(capability),
            root_cause_classification_confidence=root_cause_conf,
            teacher_trigger_backoff_active=backoff_active,
            previous_teacher_triggers_in_run=previous_teacher_triggers_in_run,
            max_teacher_triggers_per_run=int(tj_runtime.get("max_teacher_triggers_per_run", 3) or 3),
        )
        trigger_decision = evaluate_teacher_trigger(trigger_inputs)

        refs = extract_teacher_judge_refs(payload)
        has_teacher_refs = bool(refs.get("teacher_request_id")) and bool(refs.get("teacher_critique_id"))
        if trigger_decision.should_trigger and not has_teacher_refs:
            runtime_refs = await self._run_teacher_judge_runtime_phase56(
                state=state,
                step=step,
                capability=str(capability or ""),
                trigger_reason=trigger_decision.selected_trigger_reason,
                high_risk_action=high_risk_action,
                decision_context=decision_ctx,
                current_error_text=current_error_text,
            )
            if isinstance(runtime_refs, dict):
                refs.update(
                    {
                        key: value
                        for key, value in runtime_refs.items()
                        if key in {
                            "teacher_request_id",
                            "teacher_critique_id",
                            "judge_verdict_id",
                            "consumed_by_brain",
                            "consumed_by_executor_policy",
                            "judge_required",
                            "outcome_after_apply",
                            "applied_suggestion_ids",
                        }
                        and value is not None
                    },
                )
                payload.update(
                    {
                        "teacher_request_id": refs.get("teacher_request_id"),
                        "teacher_critique_id": refs.get("teacher_critique_id"),
                        "judge_verdict_id": refs.get("judge_verdict_id"),
                        "teacher_consumed_by_brain": refs.get("consumed_by_brain"),
                        "teacher_consumed_by_executor_policy": refs.get("consumed_by_executor_policy"),
                        "teacher_judge_required": refs.get("judge_required"),
                        "teacher_outcome_after_apply": refs.get("outcome_after_apply"),
                        "teacher_applied_suggestion_ids": refs.get("applied_suggestion_ids") or [],
                        "teacher_judge_runtime": {
                            "trigger_name": runtime_refs.get("runtime_trigger_name"),
                            "learning_result": runtime_refs.get("runtime_learning_result"),
                        },
                    },
                )
                execution_result.result = payload
        trigger_summary = build_teacher_trigger_summary(
            decision=trigger_decision,
            trace_id=str(state.get("trace_id") or ""),
            run_id=str(state.get("session_id") or ""),
            step_id=step_id,
            evidence_bundle_refs=evidence_refs,
            decision_contexts=decision_contexts,
            refs=refs,
        )
        execution_result.teacher_trigger_summary = trigger_summary
        if execution_record is not None:
            try:
                execution_record.teacher_trigger_summary = trigger_summary
            except Exception:  # noqa: BLE001
                pass

        if trigger_decision.should_trigger:
            tj_runtime["teacher_triggers_in_run"] = previous_teacher_triggers_in_run + 1
            last_by_step[step_id] = now_ts
            try:
                from aria.core.learning.lessons import append_learning_event  # noqa: PLC0415

                append_learning_event(
                    path=self._learning_log_path(state),
                    payload={
                        "type": "teacher_trigger_decision",
                        "step_id": step_id,
                        "capability": str(capability or ""),
                        "should_trigger": True,
                        "selected_trigger_reason": trigger_summary.selected_trigger_reason,
                        "trigger_reason_codes": list(trigger_summary.trigger_reason_codes or []),
                        "trigger_confidence": trigger_summary.confidence,
                        "trigger_event_id": trigger_summary.trigger_event_id,
                        "decision_ids": list(trigger_summary.decision_ids or []),
                        "evidence_bundle_ids": [r.evidence_bundle_id for r in trigger_summary.evidence_bundle_refs],
                    },
                )
            except Exception:
                pass
        else:
            tj_runtime.setdefault("teacher_triggers_in_run", previous_teacher_triggers_in_run)

        teacher_record = getattr(execution_result, "teacher_critique_consumption", None)
        if teacher_record is None:
            teacher_record = build_teacher_critique_consumption_record(
                trigger_summary=trigger_summary,
                refs=refs,
                judge_required=bool(refs.get("judge_required")) if refs.get("judge_required") is not None else high_risk_action,
                decision_contexts=decision_contexts,
            )
        if teacher_record is not None:
            execution_result.teacher_critique_consumption = teacher_record
            if execution_record is not None:
                try:
                    execution_record.teacher_critique_consumption = teacher_record
                except Exception:  # noqa: BLE001
                    pass
            try:
                from aria.core.learning.lessons import append_learning_event  # noqa: PLC0415

                append_learning_event(
                    path=self._learning_log_path(state),
                    payload={
                        "type": "teacher_critique_consumption",
                        "step_id": step_id,
                        "teacher_request_id": teacher_record.teacher_request_id,
                        "teacher_critique_id": teacher_record.teacher_critique_id,
                        "judge_verdict_id": teacher_record.judge_verdict_id,
                        "trigger_reason": teacher_record.trigger_reason,
                        "consumed_by_brain": teacher_record.consumed_by_brain,
                        "consumed_by_executor_policy": teacher_record.consumed_by_executor_policy,
                        "outcome_after_apply": teacher_record.outcome_after_apply,
                        "evidence_bundle_ids": [r.evidence_bundle_id for r in teacher_record.evidence_bundle_refs_shown_to_teacher],
                    },
                )
            except Exception:
                pass

        learning_effect_record = getattr(execution_result, "learning_effect_record", None)
        if learning_effect_record is None and teacher_record is not None:
            learning_effect_record = build_learning_effect_record(
                learning_source="teacher_judge_runtime",
                learning_item_id=str(teacher_record.teacher_critique_id),
                retrieved_at_step_id=step_id,
                applied_at_decision_id=(decision_ctx.decision_id if decision_ctx is not None else None),
                error_signature_before=current_error_text,
                error_signature_after=None if execution_result.success else current_error_text,
                same_condition_repeat_count=int(same_error_signature_repeat_count),
                outcome_success=bool(execution_result.success),
                applied=bool(teacher_record.consumed_by_brain or teacher_record.consumed_by_executor_policy),
                confidence_delta=0.0,
                evidence_bundle_refs=list(trigger_summary.evidence_bundle_refs or []),
            )
            execution_result.learning_effect_record = learning_effect_record
            if execution_record is not None:
                try:
                    execution_record.learning_effect_record = learning_effect_record
                except Exception:  # noqa: BLE001
                    pass
            try:
                from aria.core.learning.lessons import append_learning_event  # noqa: PLC0415

                append_learning_event(
                    path=self._learning_log_path(state),
                    payload={
                        "type": "learning_effect_record",
                        "step_id": step_id,
                        "learning_source": learning_effect_record.learning_source,
                        "learning_item_id": learning_effect_record.learning_item_id,
                        "effect_verdict": learning_effect_record.effect_verdict,
                        "same_condition_repeat_count": learning_effect_record.same_condition_repeat_count,
                    },
                )
            except Exception:
                pass

        # Persist linkage metadata to SQLite metadata index (refs only).
        try:
            idx = self._get_learning_metadata_index()
            if idx is not None:
                if getattr(execution_result, "evidence_bundle_ref", None) is not None:
                    idx.upsert_evidence_bundle(execution_result.evidence_bundle_ref.model_dump(mode="json"))
                if getattr(execution_result, "decision_context_summary", None) is not None:
                    dc_payload = execution_result.decision_context_summary.model_dump(mode="json")
                    dc_payload.setdefault("step_id", step_id)
                    dc_payload.setdefault("trace_id", str(state.get("trace_id") or ""))
                    dc_payload.setdefault("run_id", str(state.get("session_id") or ""))
                    idx.upsert_decision_context(dc_payload)
                if teacher_record is not None:
                    idx.upsert_teacher_critique_consumption(teacher_record.model_dump(mode="json"))
                    idx.upsert_learning_record(
                        {
                            "record_id": f"teacher:{teacher_record.teacher_critique_id}",
                            "kind": "teacher_feedback",
                            "source_store": "runtime_payload",
                            "source_ref": teacher_record.teacher_critique_id,
                            "trace_id": str(state.get("trace_id") or ""),
                            "run_id": str(state.get("session_id") or ""),
                            "step_id": step_id,
                            "decision_id": (decision_ctx.decision_id if decision_ctx is not None else None),
                            "domain": str(state.get("domain") or ""),
                            "capability": str(capability or ""),
                            "polarity": "mixed",
                            "root_cause_type": str(failure_type or ""),
                            "teacher_feedback_id": teacher_record.teacher_critique_id,
                            "judge_verdict_id": teacher_record.judge_verdict_id,
                            "evidence_bundle_id": (
                                execution_result.evidence_bundle_ref.evidence_bundle_id
                                if getattr(execution_result, "evidence_bundle_ref", None) is not None
                                else None
                            ),
                            "quality_score": (
                                execution_result.evidence_bundle_ref.evidence_quality_score
                                if getattr(execution_result, "evidence_bundle_ref", None) is not None
                                else None
                            ),
                        },
                    )
                if getattr(execution_result, "learning_effect_record", None) is not None:
                    idx.upsert_learning_effect_record(
                        execution_result.learning_effect_record.model_dump(mode="json"),
                    )
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to persist teacher/judge linkage metadata", error=str(exc))

        # Recompute producer/runtime compliance with teacher-trigger support visibility.
        try:
            existing = getattr(execution_result, "producer_compliance_summary", None)
            producer_name = str(getattr(existing, "producer_name", "") or f"runtime.{str(capability or 'unknown').split('.', 1)[0]}")
            compliance_payload = {
                "evidence_bundle_ref": (
                    execution_result.evidence_bundle_ref.model_dump(mode="json")
                    if getattr(execution_result, "evidence_bundle_ref", None) is not None
                    else None
                ),
                "decision_context_summary": (
                    execution_result.decision_context_summary.model_dump(mode="json")
                    if getattr(execution_result, "decision_context_summary", None) is not None
                    else None
                ),
                "root_cause_features": (
                    execution_result.root_cause_features.model_dump(mode="json")
                    if getattr(execution_result, "root_cause_features", None) is not None
                    else None
                ),
            }
            execution_result.producer_compliance_summary = evaluate_producer_compliance(
                producer_name=producer_name,
                payload=compliance_payload,
                supports_teacher_trigger_trace=True,
                supports_learning_effect_trace=bool(getattr(execution_result, "learning_effect_record", None)),
            )
            if execution_record is not None:
                try:
                    execution_record.producer_compliance_summary = execution_result.producer_compliance_summary
                except Exception:  # noqa: BLE001
                    pass
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to recompute producer compliance for teacher trigger trace", error=str(exc))

        return execution_result

    async def _capture_failure_screenshot(self, state: AgentState, *, label: str) -> str | None:
        run_dir = str(state.get("run_output_dir") or "").strip()
        if not run_dir:
            return None
        try:
            from aria.core.eye import get_eye  # noqa: PLC0415

            eye = await get_eye()
            shot = await eye.screenshot_service.capture_browser(full_page=True)
            out_dir = Path(run_dir) / "screenshots"
            out_dir.mkdir(parents=True, exist_ok=True)
            path = shot.save(out_dir)
            # Also log to learning events.
            from aria.core.learning.lessons import append_learning_event  # noqa: PLC0415

            append_learning_event(
                path=self._learning_log_path(state),
                payload={
                    "type": "screenshot",
                    "label": label,
                    "path": str(path),
                    "screenshot_ref": shot.ref,
                },
            )
            return str(path)
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to capture failure screenshot", error=str(exc))
            return None

    @staticmethod
    def _is_product_page_url_for_verification(url: str) -> bool:
        lowered = str(url or "").strip().lower()
        if not lowered:
            return False
        return any(marker in lowered for marker in ("/product/", "/p/", "dkp-"))

    @classmethod
    def _extract_runtime_product_match_evidence(cls, state: AgentState) -> dict[str, Any] | None:
        candidates: list[tuple[str, dict[str, Any]]] = []

        last_result = state.get("last_result")
        if isinstance(last_result, dict):
            candidates.append(("last_result", last_result))

        history = state.get("execution_history")
        if isinstance(history, list):
            for record in reversed(history):
                if isinstance(record, dict):
                    capability = str(record.get("capability") or "")
                    success = bool(record.get("success") is True)
                    result_payload = record.get("result")
                else:
                    capability = str(getattr(record, "capability", "") or "")
                    success = bool(getattr(record, "success", None) is True)
                    result_payload = getattr(record, "result", None)
                if capability != "web.agent" or not success or not isinstance(result_payload, dict):
                    continue
                candidates.append(("execution_history", result_payload))
                break

        for source, payload in candidates:
            product_match = payload.get("product_match")
            if not isinstance(product_match, dict) or not bool(product_match.get("match")):
                continue

            runtime_url = str(payload.get("current_url") or payload.get("url") or "").strip()
            runtime_title = str(payload.get("page_title") or payload.get("title") or "").strip()
            on_product_page = bool(product_match.get("on_product_page")) or cls._is_product_page_url_for_verification(
                runtime_url,
            )
            if not runtime_url or not on_product_page:
                continue

            try:
                critical_overlap = int(product_match.get("critical_overlap") or 0)
            except (TypeError, ValueError):
                critical_overlap = 0
            try:
                model_overlap = int(product_match.get("model_signature_overlap") or 0)
            except (TypeError, ValueError):
                model_overlap = 0
            if critical_overlap <= 0 and model_overlap <= 0:
                continue

            return {
                "source": source,
                "url": runtime_url,
                "title": runtime_title,
                "reason": str(product_match.get("reason") or ""),
                "critical_overlap": critical_overlap,
                "model_signature_overlap": model_overlap,
            }

        return None

    async def _brain_verify_product_page(self, state: AgentState, *, step_id: str) -> dict[str, Any]:
        goal = str(state.get("goal") or "")

        runtime_evidence = self._extract_runtime_product_match_evidence(state)
        if runtime_evidence is not None:
            return {
                "verified": True,
                "url": runtime_evidence.get("url"),
                "title": runtime_evidence.get("title"),
                "evidence": {
                    "source": "runtime_product_match",
                    "runtime_source": runtime_evidence.get("source"),
                    "reason": runtime_evidence.get("reason"),
                    "critical_overlap": runtime_evidence.get("critical_overlap"),
                    "model_signature_overlap": runtime_evidence.get("model_signature_overlap"),
                },
            }

        from aria.core.eye import get_eye  # noqa: PLC0415
        from aria.core.llm import Message, ModelRole, get_llm_client  # noqa: PLC0415

        eye = await get_eye()
        observation = await eye.observe(
            domain=state.get("domain", "generic"),
            context={"goal": goal, "step_id": step_id},
            source="browser",
        )

        page_text = (observation.text_content or "")[:12000]
        lessons_block = self._lessons_prompt_block(state)
        prompt = (
            "You are a strict product page verifier.\n"
            "Given GOAL requirements and PAGE text, decide if this page is an EXACT match.\n"
            "Return JSON only with keys:\n"
            '{"is_match": true|false, "missing": [...], "evidence": {"title": "...", "url": "..."}}'
            "\n\n"
            f"{lessons_block}"
            f"GOAL:\n{goal}\n\n"
            f"PAGE TITLE:\n{observation.page_title or ''}\n\n"
            f"PAGE URL:\n{observation.page_url or ''}\n\n"
            f"PAGE TEXT:\n{page_text}\n"
        )
        response = await get_llm_client().generate(
            messages=[
                Message(role="system", content="Return JSON only."),
                Message(role="user", content=prompt),
            ],
            role=ModelRole.CODER,
            temperature=0.0,
            max_tokens=400,
        )
        payload = self._extract_first_json_object(response.content) or {}
        is_match = bool(payload.get("is_match")) if isinstance(payload, dict) else False
        if not is_match:
            await self._emit_event(
                EventType.AGENT_ERROR,
                {
                    "severity": "error",
                    "code": "product_mismatch_detected",
                    "message": "Product page verification failed",
                    "context": {
                        "missing": payload.get("missing") if isinstance(payload, dict) else None,
                        "evidence": payload.get("evidence") if isinstance(payload, dict) else None,
                        "url": observation.page_url,
                        "title": observation.page_title,
                    },
                },
            )
            await self._capture_failure_screenshot(state, label="product_mismatch")
            raise RuntimeError("product_mismatch_detected")

        return {
            "verified": True,
            "url": observation.page_url,
            "title": observation.page_title,
            "evidence": payload.get("evidence") if isinstance(payload, dict) else None,
        }

    async def _brain_discover_seller_area(self, state: AgentState, *, step_id: str) -> dict[str, Any]:
        goal = str(state.get("goal") or "")

        from aria.core.eye import get_eye  # noqa: PLC0415
        from aria.core.learning.lessons import append_learning_event  # noqa: PLC0415
        from aria.core.llm import Message, ModelRole, get_llm_client  # noqa: PLC0415

        eye = await get_eye()
        hand = await get_hand()
        approved_domains = extract_domains(goal)
        past_lessons = self._past_lessons_consulted(state)
        ctx = {
            "session_id": state.get("session_id", "unknown"),
            "domain": state.get("domain", "generic"),
            "user_id": state.get("user_id", "unknown"),
            "approved_domains": approved_domains,
            "domain_scope_source": "user_goal",
            "user_preferences": dict(state.get("user_preferences") or {}),
            "automation_mode": bool(state.get("automation_mode", False)),
            "metadata": {
                "retrieved_lessons": self._get_retrieved_lessons(state),
                "retrieved_lessons_counts": self._get_retrieved_lessons_counts(state),
                "past_lessons_consulted": past_lessons,
            },
        }
        lessons_block = self._lessons_prompt_block(state)
        last_page_url = ""

        for attempt in range(1, 6):
            observation = await eye.observe(
                domain=state.get("domain", "generic"),
                context={"goal": goal, "step_id": step_id, "attempt": attempt},
                source="browser",
            )
            last_page_url = str(observation.page_url or "")
            prompt = (
                "Determine if a multi-seller list/section is visible on the current page for the requested product.\n"
                "If not visible, suggest ONE selector-free action.\n"
                "Return JSON only:\n"
                '{"seller_area_visible": true|false, "suggested_action": {"capability": "web.click|web.scroll|web.wait", "parameters": {...}}, "reason": "...", "confidence": 0.0}\n\n'
                f"{lessons_block}"
                f"GOAL:\n{goal}\n\n"
                f"PAGE URL:\n{observation.page_url or ''}\n\n"
                f"PAGE TEXT:\n{(observation.text_content or '')[:9000]}\n"
            )
            response = await get_llm_client().generate(
                messages=[
                    Message(role="system", content="Return JSON only."),
                    Message(role="user", content=prompt),
                ],
                role=ModelRole.CODER,
                temperature=0.0,
                max_tokens=350,
            )
            payload = self._extract_first_json_object(response.content) or {}
            if isinstance(payload, dict) and bool(payload.get("seller_area_visible")):
                return {"seller_area_visible": True, "attempts": attempt, "url": observation.page_url}

            suggested = payload.get("suggested_action") if isinstance(payload, dict) else None
            capability = ""
            params: dict[str, Any] = {}
            if isinstance(suggested, dict):
                capability = str(suggested.get("capability") or "").strip()
                raw_params = suggested.get("parameters")
                params = dict(raw_params) if isinstance(raw_params, dict) else {}

            if capability not in {"web.click", "web.scroll", "web.wait"}:
                capability = "web.scroll"
                params = {"direction": "down", "amount": 600}

            # Enforce selector-free actions: convert selector -> text if present.
            if capability in {"web.click", "web.wait"}:
                if "selector" in params and "text" not in params:
                    params["text"] = params.pop("selector")
                params.pop("selector", None)

            action_ctx = dict(ctx)
            action_metadata = dict(ctx.get("metadata") or {})
            approval_metadata = self._derive_human_approval_metadata(
                state,
                step_id=step_id,
                capability=capability,
            )
            if approval_metadata:
                action_metadata.update(
                    {
                        "recent_human_approval": bool(approval_metadata.get("recent_human_approval", False)),
                        "human_approval_reason": str(approval_metadata.get("human_approval_reason") or ""),
                        "phase2_approved": bool(approval_metadata.get("phase2_approved", False)),
                        "judge_approved": bool(approval_metadata.get("judge_approved", False)),
                        "approved_step_id": str(approval_metadata.get("approved_step_id") or step_id),
                        "approved_capability": str(approval_metadata.get("approved_capability") or capability),
                        "approval_nonce": str(approval_metadata.get("approval_nonce") or ""),
                        "approval_source": str(approval_metadata.get("approval_source") or ""),
                    },
                )
            action_ctx["metadata"] = action_metadata

            result = await hand.execute(capability, params, action_ctx)
            append_learning_event(
                path=self._learning_log_path(state),
                payload={
                    "type": "action_correlation",
                    "action": capability,
                    "reasoning": str(payload.get("reason") or "")[:300] if isinstance(payload, dict) else "",
                    "past_lessons_consulted": past_lessons,
                    "lesson_influence": "retrieved_lessons_injected" if past_lessons else "",
                    "confidence": float(payload.get("confidence", 0.6) or 0.6) if isinstance(payload, dict) else 0.6,
                    "alternatives_considered": ["web.scroll", "web.wait", "web.click"],
                    "why_this_action": "suggested_by_coder" if isinstance(payload, dict) else "fallback",
                    "result": {"success": result.success, "error": result.error, "data": result.data},
                },
            )
            if not result.success:
                safety_decision = (result.data or {}).get("safety_decision") if isinstance(result.data, dict) else None
                if safety_decision == "require_human" and bool(state.get("automation_mode", False)):
                    raise RuntimeError("safety_block")

            await asyncio.sleep(0.15)

        screenshot_ref = await self._capture_failure_screenshot(state, label="seller_area_not_found")
        if bool(state.get("automation_mode", False)):
            append_learning_event(
                path=self._learning_log_path(state),
                payload={
                    "type": "seller_area_discovery_degraded",
                    "step_id": step_id,
                    "reason": "seller_area_not_found",
                    "attempts": 5,
                    "url": last_page_url,
                    "screenshot_ref": screenshot_ref,
                },
            )
            await self._emit_event(
                EventType.AGENT_ERROR,
                {
                    "severity": "warning",
                    "code": "seller_area_not_found_degraded",
                    "message": "Seller area was not detected after retries; continuing with best-effort extraction.",
                    "context": {"step_id": step_id, "url": last_page_url, "screenshot_ref": screenshot_ref},
                },
            )
            return {
                "seller_area_visible": False,
                "attempts": 5,
                "url": last_page_url,
                "degraded": True,
                "reason": "seller_area_not_found",
                "screenshot_ref": screenshot_ref,
            }
        raise RuntimeError("seller_area_not_found")

    async def _brain_extract_and_persist_offers(self, state: AgentState, *, step_id: str) -> dict[str, Any]:
        from aria.core.brain.playbooks.web_extraction import run_extract_and_persist_offers  # noqa: PLC0415

        return await run_extract_and_persist_offers(
            state,
            step_id=step_id,
            parse_first_json=self._extract_first_json_object,
            capture_failure_screenshot=self._capture_failure_screenshot,
            learning_log_path=self._learning_log_path,
            get_retrieved_lessons=self._get_retrieved_lessons,
            get_retrieved_lessons_counts=self._get_retrieved_lessons_counts,
            past_lessons_consulted=self._past_lessons_consulted,
            lessons_prompt_block=self._lessons_prompt_block,
        )

    async def _brain_validate_offers(self, state: AgentState, *, step_id: str) -> dict[str, Any]:
        _ = step_id
        from aria.core.brain.extraction.offers import coerce_offer_row, iter_jsonl, validate_offer_row  # noqa: PLC0415
        from aria.core.learning.lessons import append_learning_event  # noqa: PLC0415

        jsonl_path = Path(str(state.get("partial_results_jsonl_path") or "").strip() or "data/temp/partial_results.jsonl")
        rows = iter_jsonl(jsonl_path)
        valid = 0
        invalid = 0
        invalid_samples: list[dict[str, Any]] = []
        for raw in rows:
            offer = coerce_offer_row(raw)
            if offer is None:
                invalid += 1
                if len(invalid_samples) < 8:
                    invalid_samples.append({"reason": "coerce_failed", "row": raw})
                continue
            ok, reason = validate_offer_row(offer)
            if ok:
                valid += 1
            else:
                invalid += 1
                if len(invalid_samples) < 8:
                    invalid_samples.append({"reason": reason, "row": raw})

        append_learning_event(
            path=self._learning_log_path(state),
            payload={
                "type": "offer_validation",
                "jsonl_path": str(jsonl_path),
                "valid": valid,
                "invalid": invalid,
                "invalid_samples": invalid_samples,
            },
        )
        return {"valid": valid, "invalid": invalid, "jsonl_path": str(jsonl_path)}

    async def _brain_write_excel(self, state: AgentState, *, step_id: str) -> dict[str, Any]:
        _ = step_id
        from aria.core.brain.extraction.offers import build_excel_from_jsonl, default_excel_path  # noqa: PLC0415

        goal = str(state.get("goal") or "")
        jsonl_path = Path(str(state.get("partial_results_jsonl_path") or "").strip() or "data/temp/partial_results.jsonl")
        excel_path = default_excel_path(goal)
        stats = build_excel_from_jsonl(jsonl_path=jsonl_path, excel_path=excel_path)
        excel_abs = str(excel_path)
        excel_sha256 = str(stats.get("excel_sha256") or "")
        # Keep in-memory mutation for local callers and tests, while update-dict
        # projection remains the authoritative graph transition path.
        state["excel_absolute_path"] = excel_abs  # type: ignore[index]
        state["excel_sha256"] = excel_sha256  # type: ignore[index]
        return {
            "excel_absolute_path": excel_abs,
            "excel_path": excel_abs,
            "excel_sha256": excel_sha256,
            **stats,
        }

    async def _brain_verify_learning_pipeline(self, state: AgentState, *, step_id: str) -> dict[str, Any]:
        _ = step_id
        from aria.core.learning.lessons import append_learning_event, verify_learning_pipeline  # noqa: PLC0415

        learning_path = self._learning_log_path(state)
        try:
            details = await verify_learning_pipeline(
                session_id=str(state.get("session_id")),
                trace_id=str(state.get("trace_id")),
                learning_log_path=learning_path,
                goal=str(state.get("goal") or ""),
                user_id=str(state.get("user_id") or "default"),
                last_error=str(state.get("error") or ""),
            )
            return {"learning_verified": True, "details": details}
        except RuntimeError as exc:
            error_code = str(exc)
            if error_code != "kafka_learning_verification_failed":
                raise
            append_learning_event(
                path=learning_path,
                payload={
                    "type": "learning_verification_degraded",
                    "step_id": step_id,
                    "reason": error_code,
                },
            )
            await self._emit_event(
                EventType.AGENT_ERROR,
                {
                    "severity": "warning",
                    "code": error_code,
                    "message": "Learning pipeline verification degraded (Kafka probe not observed)",
                    "context": {"step_id": step_id},
                },
            )
            return {
                "learning_verified": False,
                "degraded": True,
                "reason": error_code,
                "details": {},
            }

    async def _brain_write_run_report(self, state: AgentState, *, step_id: str) -> dict[str, Any]:
        _ = step_id
        run_dir = Path(str(state.get("run_output_dir") or "reports/run").strip())
        run_dir.mkdir(parents=True, exist_ok=True)
        scenario_path = run_dir / "scenario2_result.json"

        from aria.utils.paths import resolve_desktop_path  # noqa: PLC0415
        from aria.utils.net import extract_domains  # noqa: PLC0415

        goal = str(state.get("goal") or "")
        domains = extract_domains(goal)
        desktop = str(resolve_desktop_path())

        def _selector_scan() -> dict[str, Any]:
            roots = [Path("src") / "aria" / "core", Path("src") / "aria" / "adapters"]
            # Avoid embedding selector tokens as raw string literals in core runtime.
            tokens = [
                "query" + "Selector",
                "query" + "_" + "selector",
                "wait_for_" + "selector",
                "x" + "path=",
                "c" + "ss=",
            ]
            violations: list[dict[str, Any]] = []
            for root in roots:
                if not root.exists():
                    continue
                for path in root.rglob("*"):
                    if not path.is_file():
                        continue
                    try:
                        text = path.read_text(encoding="utf-8")
                    except UnicodeDecodeError:
                        continue
                    except OSError:
                        continue
                    for token in tokens:
                        if token not in text:
                            continue
                        for lineno, line in enumerate(text.splitlines(), 1):
                            if token in line:
                                violations.append(
                                    {
                                        "path": str(path),
                                        "line": lineno,
                                        "token": token,
                                        "snippet": line.strip()[:200],
                                    },
                                )
                            if len(violations) >= 60:
                                break
                        if len(violations) >= 60:
                            break
                    if len(violations) >= 60:
                        break
            return {
                "ok": not violations,
                "violations_count": len(violations),
                "violations": violations,
            }

        todos = state.get("todo_list", []) or []
        todo_completed = 0
        todo_failed = 0
        for item in todos:
            status = getattr(item, "status", None) if not isinstance(item, dict) else item.get("status")
            raw = str(getattr(status, "value", status) or "").strip().lower()
            if raw == "completed":
                todo_completed += 1
            elif raw == "failed":
                todo_failed += 1

        attempt_summaries = list(state.get("attempt_summaries", []) or [])
        lessons_created = sum(1 for s in attempt_summaries if bool(s.get("lesson_stored_id")))
        lessons_retrieved_ids: set[str] = set()
        for s in attempt_summaries:
            for lid in s.get("past_lessons_consulted") or []:
                if isinstance(lid, str) and lid.strip():
                    lessons_retrieved_ids.add(lid.strip())

        attribution_report = {
            "total_actions": int(state.get("total_steps_executed", 0)),
            "successful_actions": int(state.get("successful_steps", 0)),
            "failed_actions": int(state.get("failed_steps", 0)),
            "failures": [
                {
                    "action": str(s.get("failed_capability") or ""),
                    "reason": str(s.get("error") or ""),
                    "recovery": "replan",
                    "lesson_stored": bool(s.get("lesson_stored_id")),
                    "lesson_id": str(s.get("lesson_stored_id") or ""),
                }
                for s in attempt_summaries
            ],
            "successes": [],
            "lessons_created": int(lessons_created),
            "lessons_retrieved": int(len(lessons_retrieved_ids)),
            "todo_items_completed": int(todo_completed),
            "todo_items_failed": int(todo_failed),
            "todo_items_replanned": int(state.get("todo_items_replanned", 0)),
        }

        selector_scan = _selector_scan()
        report = {
            "resolved_desktop_path": desktop,
            "excel_absolute_path": state.get("excel_absolute_path"),
            "excel_sha256": state.get("excel_sha256"),
            "partial_results_jsonl_path": state.get("partial_results_jsonl_path"),
            "infra_health_status": state.get("infra_health_status"),
            "domain_extraction_result": domains,
            "selector_scan_result": selector_scan,
            "total_attempts": int(state.get("plan_attempts", 0)),
            "time_spent_seconds": int((datetime.now(UTC) - state.get("start_time")).total_seconds()),
            "zero_hitl": bool(state.get("automation_mode", False)) and int(state.get("human_interventions", 0)) == 0,
            "attempt_summaries": attempt_summaries,
            "success_failure_attribution": attribution_report,
        }
        scenario_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        return {"report_path": str(scenario_path), **report}

    @staticmethod
    def _extract_first_json_object(text: str) -> dict[str, Any] | None:
        raw = text or ""
        if "{" not in raw:
            return None

        # Find the first balanced JSON object in the text.
        in_string = False
        escape = False
        depth = 0
        start_idx: int | None = None
        for i, ch in enumerate(raw):
            if start_idx is None:
                if ch == "{":
                    start_idx = i
                    depth = 1
                    in_string = False
                    escape = False
                continue

            if escape:
                escape = False
                continue
            if ch == "\\":
                escape = True
                continue
            if ch == '"':
                in_string = not in_string
                continue
            if in_string:
                continue
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    try:
                        payload = json.loads(raw[start_idx : i + 1])
                    except Exception:
                        # Continue searching if this chunk isn't valid JSON.
                        start_idx = None
                        continue
                    return payload if isinstance(payload, dict) else None

        return None

    async def _emit_event(self, event_type: EventType, payload: dict) -> None:
        """Emit event with error handling."""
        try:
            await EventEmitter.emit(event_type, payload)
        except Exception as exc:  # noqa: BLE001
            logger.debug("Executor event emission skipped", error=str(exc))

    def _build_validation_failure_update(
        self,
        *,
        state: AgentState,
        plan: Any,  # noqa: ANN401
        step: Any,  # noqa: ANN401
        validation_error: ExecutionError,
        todo_list: list[TodoItem],
        todo_revision: int,
    ) -> dict[str, Any]:
        step.status = StepStatus.FAILED
        step.error = validation_error.message
        todo_list, todo_delta = self._mark_todo_status(
            todo_list,
            step.step_id,
            TodoStatus.FAILED,
            note=f"validation_failed:{validation_error.code}",
            increment_attempt=False,
        )
        todo_revision += todo_delta
        synthetic_result = ExecutionResult(
            call_id=f"validation:{step.step_id}",
            success=False,
            status="failed",
            error=ExecutionError(
                code=validation_error.code,
                message=validation_error.message,
                recoverable=True,
                category=ErrorCategory.VALIDATION,
                details=validation_error.details,
            ),
            result={"capability": step.capability, "parameters": step.parameters},
        )
        synthetic_result.mark_completed(success=False)
        synthetic_result = self._attach_pre_action_state_snapshot(
            execution_result=synthetic_result,
            pre_action_state=self._capture_pre_action_state_snapshot(
                state=state,
                capability=str(step.capability),
                parameters=dict(step.parameters or {}),
            ),
        )
        synthetic_result = self._annotate_execution_result_structural_observation(
            state=state,
            execution_result=synthetic_result,
            capability=str(step.capability),
            parameters=dict(step.parameters or {}),
        )
        synthetic_result = self._annotate_execution_result_semantics(
            state=state,
            execution_result=synthetic_result,
            capability=str(step.capability),
            parameters=dict(step.parameters or {}),
        )
        synthetic_result = self._annotate_execution_result_structure_representation(
            execution_result=synthetic_result,
        )
        synthetic_result = self._annotate_unified_failure_type(
            state=state,
            execution_result=synthetic_result,
            planner_context={"planner_error_code": str(validation_error.code or "").lower()},
        )
        synthetic_result = self._annotate_execution_result_inferred_schema(
            execution_result=synthetic_result,
        )
        synthetic_result = self._annotate_execution_result_state_diff(
            state=state,
            execution_result=synthetic_result,
            capability=str(step.capability),
            parameters=dict(step.parameters or {}),
            execution_record=None,
        )
        plan_attempts = int(state.get("plan_attempts", 0))
        max_plan_attempts = int(state.get("max_plan_attempts", 5))
        should_replan = plan_attempts < max_plan_attempts
        return {
            "plan": None if should_replan else plan,
            "task_status": TaskStatus.EXECUTING if should_replan else TaskStatus.FAILED,
            "error": validation_error.message,
            "error_code": validation_error.code.lower(),
            "error_details": validation_error.details or {},
            "failed_steps": state.get("failed_steps", 0) + 1,
            "last_result": synthetic_result.model_dump(mode="json"),
            "current_observation": None,
            "todo_items_replanned": int(state.get("todo_items_replanned", 0)) + (1 if should_replan else 0),
            "todo_list": todo_list,
            "todo_revision": todo_revision,
            "last_update": datetime.now(UTC),
        }

    @staticmethod
    def _coerce_resume_directive(raw: Any) -> dict[str, Any] | None:  # noqa: ANN401
        if not isinstance(raw, dict):
            return None
        target = str(raw.get("target") or "").strip().lower()
        if target != "executor":
            return None
        directive = {
            "target": "executor",
            "step_id": str(raw.get("step_id") or "").strip(),
            "capability": str(raw.get("capability") or "").strip(),
            "issued_at": str(raw.get("issued_at") or "").strip(),
            "nonce": str(raw.get("nonce") or "").strip(),
        }
        return directive

    @staticmethod
    def _consume_human_approval_update(
        state: AgentState,
        *,
        approval_nonce: str,
    ) -> dict[str, Any]:
        nonce = str(approval_nonce or "").strip()
        consumed = [
            str(item).strip()
            for item in (state.get("consumed_hitl_approval_nonces") or [])
            if str(item).strip()
        ]
        if nonce and nonce not in consumed:
            consumed.append(nonce)

        # One-shot consume of scoped approval.
        return {
            "hitl_response": None,
            "consumed_hitl_approval_nonces": consumed,
        }

    @staticmethod
    def _record_mcp_selection_outcome_for_execution(
        *,
        capability: str,
        session_id: str,
        selection: Any,  # noqa: ANN401
        execution_result: ExecutionResult,
    ) -> dict[str, Any]:
        selected_server = str(getattr(selection, "selected_server", "") or "").strip()
        fallback_servers = tuple(getattr(selection, "fallback_servers", ()) or ())
        if not selected_server and not fallback_servers:
            return {}
        result_payload = execution_result.result if isinstance(execution_result.result, dict) else {}
        if bool(result_payload.get("mcp_selection_outcome_recorded")):
            return {}

        server_used = str(
            result_payload.get("mcp_server_used")
            or result_payload.get("server_name")
            or selected_server,
        ).strip()
        if not server_used:
            return {}
        error_code = ""
        if getattr(execution_result, "error", None) is not None:
            error_code = str(getattr(execution_result.error, "code", "") or "").strip()
        if not error_code:
            error_code = str(result_payload.get("error_code") or "").strip()
        latency_ms = None
        if isinstance(getattr(execution_result, "duration_ms", None), int):
            latency_ms = int(execution_result.duration_ms)
        record_mcp_selection_outcome(
            capability=str(capability or ""),
            session_id=str(session_id or "unknown"),
            server_name=server_used,
            success=bool(execution_result.success),
            latency_ms=latency_ms,
            error_code=error_code or None,
        )
        return {
            "selected_server": selected_server or None,
            "fallback_servers": [str(item) for item in fallback_servers if str(item).strip()],
            "server_used": server_used,
            "selection_outcome": "success" if bool(execution_result.success) else "failed",
        }

    @staticmethod
    def _extract_step_scoped_human_approval(
        state: AgentState,
        *,
        step_id: str | None,
        capability: str | None,
        allow_reasoner_uncertainty: bool,
    ) -> dict[str, str] | None:
        response = state.get("hitl_response")
        if not isinstance(response, dict):
            return None

        action = str(response.get("action") or "").strip().lower()
        if action not in {"approve", "correct", "completed"}:
            return None

        reason = str(
            response.get("_hitl_reason")
            or response.get("hitl_reason")
            or response.get("reason")
            or response.get("reason_type")
            or "",
        ).strip().lower()
        if not allow_reasoner_uncertainty and reason == "reasoner_uncertainty":
            return None

        response_step_id = str(
            response.get("_hitl_step_id")
            or response.get("step_id")
            or "",
        ).strip()
        response_capability = str(
            response.get("_hitl_capability")
            or response.get("capability")
            or "",
        ).strip()
        response_nonce = str(
            response.get("_hitl_nonce")
            or response.get("request_id")
            or "",
        ).strip()
        consumed_nonces = {
            str(item).strip()
            for item in (state.get("consumed_hitl_approval_nonces") or [])
            if str(item).strip()
        }
        if response_nonce and response_nonce in consumed_nonces:
            return None

        # Only trust scoped approvals to avoid leaking stale/global approvals across unrelated steps.
        if not response_step_id and not response_capability:
            return None
        if step_id and response_step_id and response_step_id != str(step_id):
            return None
        if capability and response_capability and response_capability != str(capability):
            return None

        return {
            "action": action,
            "reason": reason,
            "step_id": response_step_id,
            "capability": response_capability,
            "nonce": response_nonce,
        }

    @classmethod
    def _derive_human_approval_metadata(
        cls,
        state: AgentState,
        *,
        step_id: str,
        capability: str,
    ) -> dict[str, Any]:
        # Authenticated scope approvals cannot be manufactured from automation
        # mode, caller preferences or generic HITL response metadata. A verified
        # one-time action-bound grant remains required before enabling effects.
        if current_task_scope() is not None:
            return {}
        approval = cls._extract_step_scoped_human_approval(
            state,
            step_id=step_id,
            capability=capability,
            allow_reasoner_uncertainty=False,
        )
        if approval is None:
            prefs = state.get("user_preferences") if isinstance(state.get("user_preferences"), dict) else {}
            auto_approve = bool(state.get("automation_mode", False)) or bool(prefs.get("auto_approve", False))
            if not auto_approve:
                return {}
            session_id = str(state.get("session_id") or "unknown").strip()
            auto_nonce = f"auto::{session_id}::{step_id}::{capability}"
            return {
                "recent_human_approval": False,
                "human_approval_reason": "automation_auto_approve",
                "phase2_approved": True,
                "judge_approved": True,
                "approved_step_id": str(step_id),
                "approved_capability": str(capability),
                "approval_nonce": auto_nonce,
                "approval_source": "auto_approve",
            }

        reason = str(approval.get("reason") or "human_approved")
        # A scoped explicit HITL approval should satisfy downstream human-confirmation gates.
        return {
            "recent_human_approval": True,
            "human_approval_reason": reason,
            "phase2_approved": True,
            "judge_approved": True,
            "approved_step_id": str(approval.get("step_id") or step_id),
            "approved_capability": str(approval.get("capability") or capability),
            "approval_nonce": str(approval.get("nonce") or ""),
            "approval_source": "hitl_response",
        }

    @classmethod
    def _has_recent_human_approval(
        cls,
        state: AgentState,
        *,
        step_id: str | None = None,
        capability: str | None = None,
    ) -> bool:
        return (
            cls._extract_step_scoped_human_approval(
                state,
                step_id=step_id,
                capability=capability,
                allow_reasoner_uncertainty=False,
            )
            is not None
        )

    @staticmethod
    def _mark_todo_status(
        todos: list[TodoItem],
        step_id: str,
        status: TodoStatus,
        *,
        note: str = "",
        increment_attempt: bool,
    ) -> tuple[list[TodoItem], int]:
        now = datetime.now(UTC)
        updated: list[TodoItem] = []
        changed = False
        target_todo_id = f"todo_{step_id}"
        for item in todos:
            todo = item.model_copy(deep=True) if isinstance(item, TodoItem) else TodoItem.model_validate(item)
            if todo.todo_id == target_todo_id or todo.source_step_id == step_id:
                if todo.status != status:
                    todo.status = status
                    changed = True
                if increment_attempt:
                    todo.attempts += 1
                    changed = True
                if note:
                    if not todo.notes or todo.notes[-1] != note:
                        todo.notes.append(note[:220])
                        changed = True
                todo.updated_at = now
            updated.append(todo)
        return updated, (1 if changed else 0)

    @staticmethod
    def _coerce_result(result: CapabilityResult | dict) -> CapabilityResult:
        """Coerce result to CapabilityResult."""
        if isinstance(result, CapabilityResult):
            return result
        return CapabilityResult(
            success=bool(result.get("success")),
            data=result.get("data"),
            error=result.get("error"),
        )

    @staticmethod
    def _semantic_eval_state(
        state: AgentState,
        *,
        capability: str,
        parameters: dict[str, Any],
        expected_output_keys: list[str] | None = None,
    ) -> AgentState:
        semantic_state = dict(state)
        semantic_state["_semantic_eval_capability"] = str(capability or "")
        semantic_state["_semantic_eval_parameters"] = dict(parameters or {})
        semantic_state["_semantic_eval_expected_output_keys"] = list(expected_output_keys or [])
        return semantic_state  # type: ignore[return-value]

    @staticmethod
    def _capture_pre_action_state_snapshot(
        *,
        state: AgentState,
        capability: str,
        parameters: dict[str, Any],
    ) -> StateSnapshot | None:
        try:
            return capture_state(
                {
                    "stage": "pre_action",
                    "capability": str(capability or ""),
                    "domain": str(state.get("domain") or "unknown"),
                    "parameters": dict(parameters or {}),
                    "observation": dict(state.get("current_observation") or {}),
                    "last_result": dict(state.get("last_result") or {}),
                    "result": dict(state.get("last_result") or {}),
                },
            )
        except Exception as exc:  # noqa: BLE001
            logger.debug("Pre-action state capture skipped", capability=capability, error=str(exc))
            return None

    @staticmethod
    def _attach_pre_action_state_snapshot(
        *,
        execution_result: Any,  # noqa: ANN401
        pre_action_state: StateSnapshot | None,
    ) -> Any:  # noqa: ANN401
        if not isinstance(execution_result, ExecutionResult):
            return execution_result
        if pre_action_state is not None:
            execution_result.pre_action_state = pre_action_state
        return execution_result

    @staticmethod
    def _capture_post_action_state_snapshot(
        *,
        state: AgentState,
        execution_result: ExecutionResult,
        capability: str,
        parameters: dict[str, Any],
    ) -> StateSnapshot | None:
        try:
            return capture_state(
                {
                    "stage": "post_action",
                    "capability": str(capability or ""),
                    "domain": str(state.get("domain") or "unknown"),
                    "parameters": dict(parameters or {}),
                    "result": execution_result.result if isinstance(execution_result.result, dict) else {},
                    "observation": (
                        execution_result.observation.model_dump(mode="json")
                        if hasattr(execution_result.observation, "model_dump")
                        else (execution_result.observation or {})
                    ),
                    "last_result": dict(state.get("last_result") or {}),
                },
            )
        except Exception as exc:  # noqa: BLE001
            logger.debug("Post-action state capture skipped", capability=capability, error=str(exc))
            return None

    @classmethod
    def _annotate_execution_result_state_diff(
        cls,
        *,
        state: AgentState,
        execution_result: Any,  # noqa: ANN401
        capability: str,
        parameters: dict[str, Any],
        execution_record: Any | None,  # noqa: ANN401
    ) -> Any:  # noqa: ANN401
        if not isinstance(execution_result, ExecutionResult):
            return execution_result
        post_state = cls._capture_post_action_state_snapshot(
            state=state,
            execution_result=execution_result,
            capability=capability,
            parameters=parameters,
        )
        if post_state is not None:
            execution_result.post_action_state = post_state
        pre_state = getattr(execution_result, "pre_action_state", None)
        if pre_state is None or post_state is None:
            return execution_result
        try:
            state_diff_report = diff_states(pre_state, post_state)
            execution_result.state_diff_report = state_diff_report
            if execution_record is not None and hasattr(execution_record, "state_diff_report"):
                execution_record.state_diff_report = state_diff_report
        except Exception as exc:  # noqa: BLE001
            logger.debug("State diff annotation skipped", capability=capability, error=str(exc))
        return execution_result

    @staticmethod
    def _annotate_execution_result_structural_observation(
        *,
        state: AgentState,
        execution_result: Any,  # noqa: ANN401
        capability: str,
        parameters: dict[str, Any],
    ) -> Any:  # noqa: ANN401
        if not isinstance(execution_result, ExecutionResult):
            return execution_result
        try:
            execution_result.structured_observation = observe_structural_context(
                {
                    "capability": str(capability or ""),
                    "parameters": dict(parameters or {}),
                    "domain": str(state.get("domain") or "unknown"),
                    "success": bool(getattr(execution_result, "success", False)),
                    "result": execution_result.result if isinstance(execution_result.result, dict) else {},
                    "observation": (
                        execution_result.observation.model_dump(mode="json")
                        if hasattr(execution_result.observation, "model_dump")
                        else (execution_result.observation or {})
                    ),
                    "error": (
                        execution_result.error.model_dump(mode="json")
                        if hasattr(execution_result.error, "model_dump")
                        else {}
                    ),
                },
            )
        except Exception as exc:  # noqa: BLE001
            logger.debug("Structural observation annotation skipped", capability=capability, error=str(exc))
        return execution_result

    @staticmethod
    def _annotate_execution_result_structure_representation(
        *,
        execution_result: Any,  # noqa: ANN401
    ) -> Any:  # noqa: ANN401
        if not isinstance(execution_result, ExecutionResult):
            return execution_result
        try:
            execution_result.structure_representation = extract_structural_representation(
                execution_result.structured_observation,
            )
        except Exception as exc:  # noqa: BLE001
            logger.debug("Structure representation annotation skipped", error=str(exc))
        return execution_result

    @staticmethod
    def _annotate_execution_result_inferred_schema(
        *,
        execution_result: Any,  # noqa: ANN401
    ) -> Any:  # noqa: ANN401
        if not isinstance(execution_result, ExecutionResult):
            return execution_result
        try:
            execution_result.inferred_schema = infer_structural_schema(
                execution_result.structure_representation,
            )
        except Exception as exc:  # noqa: BLE001
            logger.debug("Schema inference annotation skipped", error=str(exc))
        return execution_result

    @staticmethod
    def _previous_structure_from_state(state: AgentState) -> dict[str, Any] | None:
        last_result = state.get("last_result")
        if not isinstance(last_result, dict):
            return None
        structure = last_result.get("structure_representation")
        if isinstance(structure, dict):
            return dict(structure)
        return None

    @classmethod
    def _annotate_execution_result_drift_report(
        cls,
        *,
        state: AgentState,
        execution_result: Any,  # noqa: ANN401
        execution_record: Any | None = None,  # noqa: ANN401
    ) -> Any:  # noqa: ANN401
        if not isinstance(execution_result, ExecutionResult):
            return execution_result
        current_structure = execution_result.structure_representation
        if current_structure is None:
            return execution_result
        previous_structure = cls._previous_structure_from_state(state)
        if previous_structure is None:
            return execution_result
        try:
            drift_report = detect_structural_drift(previous_structure, current_structure)
            execution_result.drift_report = drift_report
            if execution_record is not None and hasattr(execution_record, "drift_report"):
                execution_record.drift_report = drift_report
        except Exception as exc:  # noqa: BLE001
            logger.debug("Structural drift detection skipped", error=str(exc))
        return execution_result

    @staticmethod
    def _ensure_memory_context(state: AgentState) -> dict[str, Any]:
        memory_context = state.get("memory_context")
        if not isinstance(memory_context, dict):
            memory_context = {}
            state["memory_context"] = memory_context
        return memory_context

    @staticmethod
    def _world_model_action_descriptor(
        *,
        capability: str,
        parameters: dict[str, Any],
        state: AgentState,
    ) -> dict[str, Any]:
        intent = ""
        plan = state.get("plan")
        if plan is not None and getattr(plan, "current_step", None) is not None:
            current_step = getattr(plan, "current_step")
            intent = str(getattr(current_step, "action", "") or "")
        return {
            "kind": "capability",
            "capability": str(capability or "unknown"),
            "parameters": dict(parameters or {}),
            "intent": intent[:120] or None,
        }

    @staticmethod
    def _world_model_planned_steps(state: AgentState, *, max_steps: int = 4) -> list[Any]:  # noqa: ANN401
        plan = state.get("plan")
        if plan is None:
            return []
        steps = list(getattr(plan, "steps", []) or [])
        try:
            idx = int(getattr(plan, "current_step_index", 0))
        except (TypeError, ValueError):
            idx = 0
        if idx < 0:
            idx = 0
        return steps[idx : idx + max(1, int(max_steps))]

    @classmethod
    def _annotate_execution_result_world_model(
        cls,
        *,
        state: AgentState,
        execution_result: Any,  # noqa: ANN401
        capability: str,
        parameters: dict[str, Any],
        execution_record: Any | None = None,  # noqa: ANN401
    ) -> Any:  # noqa: ANN401
        if not isinstance(execution_result, ExecutionResult):
            return execution_result
        try:
            memory_context = cls._ensure_memory_context(state)
            raw_store = memory_context.get("world_memory")
            store = dict(raw_store) if isinstance(raw_store, dict) else {}

            action_descriptor = cls._world_model_action_descriptor(
                capability=capability,
                parameters=parameters,
                state=state,
            )
            pre_state = getattr(execution_result, "pre_action_state", None)
            post_state = getattr(execution_result, "post_action_state", None)
            state_diff_report = getattr(execution_result, "state_diff_report", None)
            drift_report = getattr(execution_result, "drift_report", None)
            inferred_schema = getattr(execution_result, "inferred_schema", None)
            structured_hints: list[str] = []
            if hasattr(inferred_schema, "domain_hints"):
                structured_hints = [str(x) for x in list(getattr(inferred_schema, "domain_hints", []) or [])]
            elif isinstance(inferred_schema, dict):
                structured_hints = [str(x) for x in list(inferred_schema.get("domain_hints") or [])]

            # Optional inter-step bridge: previous observed post-state -> current pre-state.
            previous_post_state = memory_context.get("world_model_last_post_state")
            previous_action = memory_context.get("world_model_last_action")
            if previous_post_state and pre_state is not None and previous_action:
                prev_fp = (
                    previous_post_state.get("state_fingerprint")
                    if isinstance(previous_post_state, dict)
                    else None
                )
                curr_fp = getattr(pre_state, "state_fingerprint", None)
                if isinstance(prev_fp, str) and isinstance(curr_fp, str) and prev_fp != curr_fp:
                    store = world_memory_append_transition(
                        store,
                        state=previous_post_state,
                        action=previous_action,
                        next_state=pre_state,
                        diff_report=None,
                        semantic_success=None,
                        unified_failure_type="none",
                        metadata={"transition_kind": "inter_step_context"},
                    )

            if pre_state is not None and post_state is not None:
                unified_failure = getattr(execution_result, "unified_failure_type", UnifiedFailureType.NONE)
                unified_failure_text = (
                    unified_failure.value if hasattr(unified_failure, "value") else str(unified_failure or "none")
                )
                store = world_memory_append_transition(
                    store,
                    state=pre_state,
                    action=action_descriptor,
                    next_state=post_state,
                    diff_report=state_diff_report,
                    semantic_success=bool(getattr(execution_result, "semantic_success", execution_result.success)),
                    unified_failure_type=unified_failure_text,
                    drift_report=drift_report,
                    structured_domain_hints=structured_hints,
                    metadata={
                        "execution_id": str(getattr(execution_result, "execution_id", "")),
                        "call_id": str(getattr(execution_result, "call_id", "")),
                        "step_id": str((state.get("last_action") or {}).get("step_id") or ""),
                        "transition_kind": "executed_action",
                    },
                )
                if hasattr(post_state, "model_dump"):
                    memory_context["world_model_last_post_state"] = post_state.model_dump(mode="json")
                elif isinstance(post_state, dict):
                    memory_context["world_model_last_post_state"] = dict(post_state)
                memory_context["world_model_last_action"] = {
                    "kind": str(action_descriptor.get("kind") or "capability"),
                    "capability": str(action_descriptor.get("capability") or "unknown"),
                }

            recent = world_memory_recent_transitions(store, limit=96)
            learner = WorldModelLearner()
            model_summary = learner.update_model(recent)
            current_state_for_prediction = post_state or pre_state
            similar = world_memory_query_similar_histories(
                store,
                {
                    "domain": str(state.get("domain") or "unknown"),
                    "action": action_descriptor,
                    **(
                        current_state_for_prediction.model_dump(mode="json")
                        if hasattr(current_state_for_prediction, "model_dump")
                        else (dict(current_state_for_prediction) if isinstance(current_state_for_prediction, dict) else {})
                    ),
                },
                max_items=5,
            )

            horizon = min(3, max(1, len(cls._world_model_planned_steps(state, max_steps=3))))
            candidate_sequences = generate_candidate_action_sequences(
                current_state_for_prediction,
                horizon=horizon,
                planned_steps=cls._world_model_planned_steps(state, max_steps=4),
                max_candidates=5,
            )
            predicted_trajectories = simulate_in_world_model(
                current_state_for_prediction,
                candidate_sequences,
                world_model=learner,
            )
            scored_sequences = score_predicted_outcomes(
                predicted_trajectories,
                heuristics=None,
                sequences=candidate_sequences,
            )
            if similar:
                model_summary.memory_retrieval_count = len(similar)
                model_summary.notes = list(model_summary.notes) + ["similar_history_retrieval_available"]
            model_summary.update_fingerprint = model_summary.update_fingerprint or world_memory_build_index(store).get(
                "index_fingerprint"
            )

            execution_result.predicted_trajectory_scores = scored_sequences[:5]
            execution_result.world_model_delta_summary = model_summary
            if execution_record is not None:
                if hasattr(execution_record, "predicted_trajectory_scores"):
                    execution_record.predicted_trajectory_scores = scored_sequences[:5]
                if hasattr(execution_record, "world_model_delta_summary"):
                    execution_record.world_model_delta_summary = model_summary

            memory_context["world_memory"] = store
            memory_context["world_model_advisory_runtime"] = {
                "world_model_delta_summary": model_summary.model_dump(mode="json"),
                "predicted_trajectory_scores": [row.model_dump(mode="json") for row in scored_sequences[:5]],
                "retrieved_similar_histories": similar,
            }
        except Exception as exc:  # noqa: BLE001
            logger.debug("World model annotation skipped", capability=capability, error=str(exc))
        return execution_result

    @staticmethod
    def _attach_adaptive_decision_summary(
        *,
        execution_result: Any,  # noqa: ANN401
        execution_record: Any | None,
        adaptive_decision_summary: dict[str, Any] | None,
    ) -> Any:  # noqa: ANN401
        if not isinstance(execution_result, ExecutionResult):
            return execution_result
        if isinstance(adaptive_decision_summary, dict):
            execution_result.adaptive_decision_summary = copy.deepcopy(adaptive_decision_summary)
            if execution_record is not None and hasattr(execution_record, "adaptive_decision_summary"):
                execution_record.adaptive_decision_summary = copy.deepcopy(adaptive_decision_summary)
        return execution_result

    @staticmethod
    def _attach_hierarchical_phase49_summaries(
        *,
        execution_result: Any,  # noqa: ANN401
        execution_record: Any | None,
        hierarchical_planning_summary: dict[str, Any] | None,
        simulation_divergence_summary: dict[str, Any] | None,
    ) -> Any:  # noqa: ANN401
        if not isinstance(execution_result, ExecutionResult):
            return execution_result
        if isinstance(hierarchical_planning_summary, dict):
            execution_result.hierarchical_planning_summary = copy.deepcopy(hierarchical_planning_summary)
            if execution_record is not None and hasattr(execution_record, "hierarchical_planning_summary"):
                execution_record.hierarchical_planning_summary = copy.deepcopy(hierarchical_planning_summary)
        if isinstance(simulation_divergence_summary, dict):
            execution_result.simulation_divergence_summary = copy.deepcopy(simulation_divergence_summary)
            if execution_record is not None and hasattr(execution_record, "simulation_divergence_summary"):
                execution_record.simulation_divergence_summary = copy.deepcopy(simulation_divergence_summary)
        return execution_result

    @staticmethod
    def _attach_multi_view_phase50_summaries(
        *,
        execution_result: Any,  # noqa: ANN401
        execution_record: Any | None,
        multi_view_prediction_summary: dict[str, Any] | None,
        cross_view_score_summary: dict[str, Any] | None,
    ) -> Any:  # noqa: ANN401
        if not isinstance(execution_result, ExecutionResult):
            return execution_result
        if isinstance(multi_view_prediction_summary, dict):
            execution_result.multi_view_prediction_summary = copy.deepcopy(multi_view_prediction_summary)
            if execution_record is not None and hasattr(execution_record, "multi_view_prediction_summary"):
                execution_record.multi_view_prediction_summary = copy.deepcopy(multi_view_prediction_summary)
        if isinstance(cross_view_score_summary, dict):
            execution_result.cross_view_score_summary = copy.deepcopy(cross_view_score_summary)
            if execution_record is not None and hasattr(execution_record, "cross_view_score_summary"):
                execution_record.cross_view_score_summary = copy.deepcopy(cross_view_score_summary)
        return execution_result

    @staticmethod
    def _attach_planner_policy_learning_phase51_summary(
        *,
        execution_result: Any,  # noqa: ANN401
        execution_record: Any | None,
        planner_policy_learning_summary: dict[str, Any] | None,
    ) -> Any:  # noqa: ANN401
        if not isinstance(execution_result, ExecutionResult):
            return execution_result
        if isinstance(planner_policy_learning_summary, dict):
            execution_result.planner_policy_learning_summary = copy.deepcopy(planner_policy_learning_summary)
            if execution_record is not None and hasattr(execution_record, "planner_policy_learning_summary"):
                execution_record.planner_policy_learning_summary = copy.deepcopy(planner_policy_learning_summary)
        return execution_result

    @staticmethod
    def _sanitize_planner_policy_learning_summary_phase51(
        value: Any,  # noqa: ANN401
        *,
        max_list_items: int = 8,
        max_str_chars: int = 256,
    ) -> dict[str, Any] | None:
        if not isinstance(value, dict):
            return None

        def _walk(v: Any, path: str = "root") -> Any:  # noqa: ANN401
            if isinstance(v, dict):
                return {str(k): _walk(v[k], f"{path}.{k}") for k in sorted(v.keys())}
            if isinstance(v, list):
                items = list(v)[: max(1, int(max_list_items))]
                return [_walk(x, f"{path}[]") for x in items]
            if isinstance(v, str):
                if len(v) > max(8, int(max_str_chars)):
                    return v[: max(8, int(max_str_chars)) - 3] + "..."
                return v
            if isinstance(v, (bool, int)) or v is None:
                return v
            if isinstance(v, float):
                if v != v or v in (float("inf"), float("-inf")):
                    return None
                return round(v, 6)
            return str(v)

        out = _walk(value)
        if not isinstance(out, dict):
            return None
        return out

    @staticmethod
    def _sanitize_phase52_summary(
        value: Any,  # noqa: ANN401
    ) -> dict[str, Any] | None:
        return SkillLibraryPhase52Engine.sanitize_summary(value)

    @staticmethod
    def _attach_phase52_summaries(
        *,
        execution_result: Any,  # noqa: ANN401
        execution_record: Any | None,
        skill_extraction_summary: dict[str, Any] | None = None,
        skill_admission_summary: dict[str, Any] | None = None,
        skill_retrieval_summary: dict[str, Any] | None = None,
        skill_reuse_summary: dict[str, Any] | None = None,
        skill_composition_summary: dict[str, Any] | None = None,
        api_synthesis_summary: dict[str, Any] | None = None,
    ) -> Any:  # noqa: ANN401
        if not isinstance(execution_result, ExecutionResult):
            return execution_result
        for attr_name, payload in (
            ("skill_extraction_summary", skill_extraction_summary),
            ("skill_admission_summary", skill_admission_summary),
            ("skill_retrieval_summary", skill_retrieval_summary),
            ("skill_reuse_summary", skill_reuse_summary),
            ("skill_composition_summary", skill_composition_summary),
            ("api_synthesis_summary", api_synthesis_summary),
        ):
            if not isinstance(payload, dict):
                continue
            setattr(execution_result, attr_name, copy.deepcopy(payload))
            if execution_record is not None and hasattr(execution_record, attr_name):
                setattr(execution_record, attr_name, copy.deepcopy(payload))
        return execution_result

    @classmethod
    def _annotate_execution_result_skill_library_phase52(
        cls,
        *,
        state: AgentState,
        execution_result: Any,  # noqa: ANN401
        execution_record: Any | None = None,  # noqa: ANN401
        capability: str,
        parameters: dict[str, Any] | None = None,
    ) -> Any:  # noqa: ANN401
        if not isinstance(execution_result, ExecutionResult):
            return execution_result
        try:
            cfg = load_skill_library_phase52_config(state)
            if not cfg.enabled:
                return execution_result
            engine = SkillLibraryPhase52Engine(cfg)
            memory_context = cls._ensure_memory_context(state)
            result_payload = execution_result.result if isinstance(execution_result.result, dict) else {}
            phase52 = engine.process_execution_feedback(
                state=state if isinstance(state, dict) else dict(state or {}),
                capability=str(capability or ""),
                parameters=dict(parameters or {}),
                execution_result_payload=result_payload,
                execution_success=bool(execution_result.success),
            )
            registry_key = str(phase52.get("registry_key") or cfg.registry_memory_context_key)
            registry_store = phase52.get("registry_store")
            if isinstance(registry_store, dict):
                memory_context[registry_key] = registry_store
            memory_context["skill_library_phase52"] = phase52.get("planner_phase52_summary_verbose") or {
                "enabled": True,
                "rollout_mode": cfg.rollout_mode,
                "diagnostics": phase52.get("diagnostics") or {},
            }
            for key in (
                "skill_extraction_summary_verbose",
                "skill_admission_summary_verbose",
                "skill_retrieval_summary_verbose",
                "skill_reuse_summary_verbose",
                "skill_composition_summary_verbose",
                "api_synthesis_summary_verbose",
            ):
                if isinstance(phase52.get(key), dict):
                    memory_context[key] = phase52.get(key)
            execution_result = cls._attach_phase52_summaries(
                execution_result=execution_result,
                execution_record=execution_record,
                skill_extraction_summary=cls._sanitize_phase52_summary(phase52.get("skill_extraction_summary_compact")),
                skill_admission_summary=cls._sanitize_phase52_summary(phase52.get("skill_admission_summary_compact")),
                skill_retrieval_summary=cls._sanitize_phase52_summary(phase52.get("skill_retrieval_summary_compact")),
                skill_reuse_summary=cls._sanitize_phase52_summary(phase52.get("skill_reuse_summary_compact")),
                skill_composition_summary=cls._sanitize_phase52_summary(phase52.get("skill_composition_summary_compact")),
                api_synthesis_summary=cls._sanitize_phase52_summary(phase52.get("api_synthesis_summary_compact")),
            )
            memory_context["skill_library_phase52_runtime"] = {
                "last_updated_at": datetime.now(UTC).isoformat(),
                "last_capability": str(capability or ""),
                "registry_fingerprint": str(((phase52.get("diagnostics") or {}).get("registry_fingerprint")) or ""),
                "api_synthesized_count": int(((phase52.get("diagnostics") or {}).get("api_synthesized_count")) or 0),
            }
        except Exception as exc:  # noqa: BLE001
            logger.debug("Phase52 skill library executor annotation skipped", error=str(exc))
        return execution_result

    @staticmethod
    def _sanitize_phase55_summary(
        value: Any,  # noqa: ANN401
    ) -> dict[str, Any] | None:
        return ObservationFabricEngine.sanitize_summary(value)

    @staticmethod
    def _attach_phase55_summaries(
        *,
        execution_result: Any,  # noqa: ANN401
        execution_record: Any | None,
        observation_fabric_summary: dict[str, Any] | None = None,
    ) -> Any:  # noqa: ANN401
        if not isinstance(execution_result, ExecutionResult):
            return execution_result
        if isinstance(observation_fabric_summary, dict):
            execution_result.observation_fabric_summary = copy.deepcopy(observation_fabric_summary)
            if execution_record is not None and hasattr(execution_record, "observation_fabric_summary"):
                execution_record.observation_fabric_summary = copy.deepcopy(observation_fabric_summary)
        return execution_result

    @classmethod
    def _annotate_execution_result_observation_fabric_phase55(
        cls,
        *,
        state: AgentState,
        execution_result: Any,  # noqa: ANN401
        execution_record: Any | None = None,  # noqa: ANN401
        capability: str,
        parameters: dict[str, Any] | None = None,
    ) -> Any:  # noqa: ANN401
        if not isinstance(execution_result, ExecutionResult):
            return execution_result
        try:
            cfg = load_observation_fabric_config(state)
            engine = ObservationFabricEngine(cfg)
            memory_context = cls._ensure_memory_context(state)
            result_payload = execution_result.result if isinstance(execution_result.result, dict) else {}
            enriched_payload = cls._merge_semantic_fields_into_payload(payload=result_payload, execution_result=execution_result)
            phase55 = engine.build_executor_feedback(
                state=state if isinstance(state, dict) else dict(state or {}),
                capability=str(capability or ""),
                parameters=dict(parameters or {}),
                execution_result_payload=enriched_payload,
                execution_success=bool(execution_result.success),
            )
            if isinstance(phase55.get("observation_fabric_summary_verbose"), dict):
                memory_context["observation_fabric_phase55"] = phase55.get("observation_fabric_summary_verbose")
            if isinstance(phase55.get("observation_fabric_summary_compact"), dict):
                memory_context["observation_fabric_phase55_compact"] = phase55.get("observation_fabric_summary_compact")
            if isinstance(phase55.get("observation_fabric_runtime"), dict):
                memory_context["observation_fabric_phase55_runtime"] = phase55.get("observation_fabric_runtime")
            if isinstance(phase55.get("observation_fabric_last_data"), dict):
                memory_context["observation_fabric_phase55_last_data"] = phase55.get("observation_fabric_last_data")
            execution_result = cls._attach_phase55_summaries(
                execution_result=execution_result,
                execution_record=execution_record,
                observation_fabric_summary=cls._sanitize_phase55_summary(phase55.get("observation_fabric_summary_compact")),
            )
        except Exception as exc:  # noqa: BLE001
            logger.debug("Phase55 observation fabric executor annotation skipped", error=str(exc))
        return execution_result

    @staticmethod
    def _sanitize_phase54_summary(
        value: Any,  # noqa: ANN401
    ) -> dict[str, Any] | None:
        return StateSufficiencyEngine.sanitize_summary(value)

    @staticmethod
    def _attach_phase54_summaries(
        *,
        execution_result: Any,  # noqa: ANN401
        execution_record: Any | None,
        state_sufficiency_summary: dict[str, Any] | None = None,
    ) -> Any:  # noqa: ANN401
        if not isinstance(execution_result, ExecutionResult):
            return execution_result
        if isinstance(state_sufficiency_summary, dict):
            execution_result.state_sufficiency_summary = copy.deepcopy(state_sufficiency_summary)
            if execution_record is not None and hasattr(execution_record, "state_sufficiency_summary"):
                execution_record.state_sufficiency_summary = copy.deepcopy(state_sufficiency_summary)
        return execution_result

    @classmethod
    def _annotate_execution_result_state_sufficiency_phase54(
        cls,
        *,
        state: AgentState,
        execution_result: Any,  # noqa: ANN401
        execution_record: Any | None = None,  # noqa: ANN401
        capability: str,
        parameters: dict[str, Any] | None = None,
    ) -> Any:  # noqa: ANN401
        if not isinstance(execution_result, ExecutionResult):
            return execution_result
        try:
            cfg = load_state_sufficiency_config(state)
            engine = StateSufficiencyEngine(cfg)
            memory_context = cls._ensure_memory_context(state)
            result_payload = execution_result.result if isinstance(execution_result.result, dict) else {}
            # feed structural/observable summaries already attached by phases 43-46
            enriched_payload = cls._merge_semantic_fields_into_payload(payload=result_payload, execution_result=execution_result)
            phase54 = engine.build_executor_feedback(
                state=state if isinstance(state, dict) else dict(state or {}),
                capability=str(capability or ""),
                parameters=dict(parameters or {}),
                execution_result_payload=enriched_payload,
                execution_success=bool(execution_result.success),
            )
            if isinstance(phase54.get("state_sufficiency_summary_verbose"), dict):
                memory_context["state_sufficiency_phase54"] = phase54.get("state_sufficiency_summary_verbose")
            if isinstance(phase54.get("state_sufficiency_summary_compact"), dict):
                memory_context["state_sufficiency_phase54_compact"] = phase54.get("state_sufficiency_summary_compact")
            if isinstance(phase54.get("state_sufficiency_runtime"), dict):
                memory_context["state_sufficiency_phase54_runtime"] = phase54.get("state_sufficiency_runtime")
            execution_result = cls._attach_phase54_summaries(
                execution_result=execution_result,
                execution_record=execution_record,
                state_sufficiency_summary=cls._sanitize_phase54_summary(phase54.get("state_sufficiency_summary_compact")),
            )
        except Exception as exc:  # noqa: BLE001
            logger.debug("Phase54 state sufficiency executor annotation skipped", error=str(exc))
        return execution_result

    @staticmethod
    def _sanitize_phase53_summary(
        value: Any,  # noqa: ANN401
    ) -> dict[str, Any] | None:
        return LearningDrivenPlannerPhase53Engine.sanitize_summary(value)

    @staticmethod
    def _attach_phase53_summaries(
        *,
        execution_result: Any,  # noqa: ANN401
        execution_record: Any | None,
        learning_signal_fusion_summary: dict[str, Any] | None = None,
        learning_driven_planning_summary: dict[str, Any] | None = None,
        policy_application_summary: dict[str, Any] | None = None,
        skill_influence_summary: dict[str, Any] | None = None,
        world_model_influence_summary: dict[str, Any] | None = None,
        go_no_go_readiness_summary: dict[str, Any] | None = None,
    ) -> Any:  # noqa: ANN401
        if not isinstance(execution_result, ExecutionResult):
            return execution_result
        for attr_name, payload in (
            ("learning_signal_fusion_summary", learning_signal_fusion_summary),
            ("learning_driven_planning_summary", learning_driven_planning_summary),
            ("policy_application_summary", policy_application_summary),
            ("skill_influence_summary", skill_influence_summary),
            ("world_model_influence_summary", world_model_influence_summary),
            ("go_no_go_readiness_summary", go_no_go_readiness_summary),
        ):
            if not isinstance(payload, dict):
                continue
            setattr(execution_result, attr_name, copy.deepcopy(payload))
            if execution_record is not None and hasattr(execution_record, attr_name):
                setattr(execution_record, attr_name, copy.deepcopy(payload))
        return execution_result

    @classmethod
    def _annotate_execution_result_learning_driven_phase53(
        cls,
        *,
        state: AgentState,
        execution_result: Any,  # noqa: ANN401
        execution_record: Any | None = None,  # noqa: ANN401
        capability: str,
        parameters: dict[str, Any] | None = None,
    ) -> Any:  # noqa: ANN401
        if not isinstance(execution_result, ExecutionResult):
            return execution_result
        try:
            cfg = load_learning_driven_planner_phase53_config(state)
            engine = LearningDrivenPlannerPhase53Engine(cfg)
            memory_context = cls._ensure_memory_context(state)
            result_payload = execution_result.result if isinstance(execution_result.result, dict) else {}
            phase53 = engine.build_executor_feedback(
                state=state if isinstance(state, dict) else dict(state or {}),
                capability=str(capability or ""),
                parameters=dict(parameters or {}),
                execution_result_payload=result_payload,
                execution_success=bool(execution_result.success),
            )
            for key in (
                "learning_signal_fusion_summary_verbose",
                "learning_driven_planning_summary_verbose",
                "policy_application_summary_verbose",
                "skill_influence_summary_verbose",
                "world_model_influence_summary_verbose",
                "go_no_go_readiness_summary_verbose",
            ):
                if isinstance(phase53.get(key), dict):
                    memory_context[key] = phase53.get(key)
            if isinstance(phase53.get("phase53_runtime_diagnostics"), dict):
                memory_context["learning_driven_planner_phase53_runtime"] = {
                    **dict(phase53.get("phase53_runtime_diagnostics") or {}),
                    "last_updated_at": datetime.now(UTC).isoformat(),
                }
            memory_context["learning_signal_fusion_phase53"] = (
                phase53.get("learning_signal_fusion_summary_verbose")
                if isinstance(phase53.get("learning_signal_fusion_summary_verbose"), dict)
                else memory_context.get("learning_signal_fusion_phase53")
            )
            memory_context["learning_driven_planning_phase53"] = (
                phase53.get("learning_driven_planning_summary_verbose")
                if isinstance(phase53.get("learning_driven_planning_summary_verbose"), dict)
                else memory_context.get("learning_driven_planning_phase53")
            )
            memory_context["policy_application_phase53"] = (
                phase53.get("policy_application_summary_verbose")
                if isinstance(phase53.get("policy_application_summary_verbose"), dict)
                else memory_context.get("policy_application_phase53")
            )
            memory_context["skill_influence_phase53"] = (
                phase53.get("skill_influence_summary_verbose")
                if isinstance(phase53.get("skill_influence_summary_verbose"), dict)
                else memory_context.get("skill_influence_phase53")
            )
            memory_context["world_model_influence_phase53"] = (
                phase53.get("world_model_influence_summary_verbose")
                if isinstance(phase53.get("world_model_influence_summary_verbose"), dict)
                else memory_context.get("world_model_influence_phase53")
            )
            memory_context["go_no_go_readiness_phase53"] = (
                phase53.get("go_no_go_readiness_summary_verbose")
                if isinstance(phase53.get("go_no_go_readiness_summary_verbose"), dict)
                else memory_context.get("go_no_go_readiness_phase53")
            )

            execution_result = cls._attach_phase53_summaries(
                execution_result=execution_result,
                execution_record=execution_record,
                learning_signal_fusion_summary=cls._sanitize_phase53_summary(phase53.get("learning_signal_fusion_summary_compact")),
                learning_driven_planning_summary=cls._sanitize_phase53_summary(phase53.get("learning_driven_planning_summary_compact")),
                policy_application_summary=cls._sanitize_phase53_summary(phase53.get("policy_application_summary_compact")),
                skill_influence_summary=cls._sanitize_phase53_summary(phase53.get("skill_influence_summary_compact")),
                world_model_influence_summary=cls._sanitize_phase53_summary(phase53.get("world_model_influence_summary_compact")),
                go_no_go_readiness_summary=cls._sanitize_phase53_summary(phase53.get("go_no_go_readiness_summary_compact")),
            )
        except Exception as exc:  # noqa: BLE001
            logger.debug("Phase53 learning-driven planner executor annotation skipped", error=str(exc))
        return execution_result

    @classmethod
    def _annotate_execution_result_planner_policy_learning_phase51(
        cls,
        *,
        state: AgentState,
        execution_result: Any,  # noqa: ANN401
        execution_record: Any | None = None,  # noqa: ANN401
        capability: str,
    ) -> Any:  # noqa: ANN401
        if not isinstance(execution_result, ExecutionResult):
            return execution_result
        try:
            cfg = load_policy_learning_config(state)
            if not cfg.enabled:
                return execution_result
            memory_context = cls._ensure_memory_context(state)
            planner_summary = memory_context.get("planner_policy_learning") if isinstance(memory_context.get("planner_policy_learning"), dict) else {}
            result_payload = execution_result.result if isinstance(execution_result.result, dict) else {}
            engine = PolicyLearningEngine(cfg)
            updated = engine.finalize_execution_feedback(
                state=state if isinstance(state, dict) else dict(state or {}),
                capability=str(capability or ""),
                execution_result_payload=result_payload,
                existing_summary=planner_summary if isinstance(planner_summary, dict) else {},
            )
            compact_summary = engine.compact_summary_for_payload(updated if isinstance(updated, dict) else None)
            compact_summary = cls._sanitize_planner_policy_learning_summary_phase51(compact_summary)
            memory_context["planner_policy_learning"] = updated
            if isinstance(compact_summary, dict):
                memory_context["planner_policy_learning_compact"] = compact_summary
            memory_context["planner_policy_learning_runtime"] = {
                "last_updated_at": datetime.now(UTC).isoformat(),
                "last_capability": str(capability or ""),
                "policy_fingerprint": str((updated or {}).get("policy_fingerprint") or ""),
                "reward_signal": (updated or {}).get("reward_signal") if isinstance(updated, dict) else {},
                "payload_compact_bytes": len(json.dumps(compact_summary, ensure_ascii=False, sort_keys=True).encode("utf-8"))
                if isinstance(compact_summary, dict)
                else 0,
            }
            execution_result = cls._attach_planner_policy_learning_phase51_summary(
                execution_result=execution_result,
                execution_record=execution_record,
                planner_policy_learning_summary=compact_summary if isinstance(compact_summary, dict) else updated,
            )
        except Exception as exc:  # noqa: BLE001
            logger.debug("Phase51 planner policy learning executor annotation skipped", error=str(exc))
        return execution_result

    @classmethod
    def _annotate_execution_result_hierarchical_phase49(
        cls,
        *,
        state: AgentState,
        execution_result: Any,  # noqa: ANN401
        execution_record: Any | None = None,  # noqa: ANN401
        automation_mode: bool,
    ) -> Any:  # noqa: ANN401
        if not isinstance(execution_result, ExecutionResult):
            return execution_result
        try:
            memory_context = cls._ensure_memory_context(state)
            cfg = load_hierarchical_planning_config(state)
            hierarchical_diag = (
                memory_context.get("hierarchical_planning")
                if isinstance(memory_context.get("hierarchical_planning"), dict)
                else {}
            )
            ranked_paths = list(hierarchical_diag.get("ranked_hierarchical_paths") or []) if isinstance(hierarchical_diag, dict) else []
            best_path = ranked_paths[0] if ranked_paths and isinstance(ranked_paths[0], dict) else {}
            hierarchical_summary = {
                "enabled": bool(cfg.enabled),
                "mode": str(cfg.mode),
                "ranked_hierarchical_path_count": len([x for x in ranked_paths if isinstance(x, dict)]),
                "top_hierarchical_path_id": str(best_path.get("path_id") or ""),
                "top_hierarchical_rank": int(best_path.get("hierarchical_rank") or 0),
                "top_hierarchical_composite_score": float(best_path.get("hierarchical_composite_score") or 0.0),
                "score_propagation_best_path": (
                    ((hierarchical_diag.get("score_propagation") or {}).get("best_hierarchical_path"))
                    if isinstance((hierarchical_diag.get("score_propagation") or {}), dict)
                    else None
                ),
                "world_model_planner_api_version": str(((hierarchical_diag.get("world_model_planner_api") or {}).get("interface_version")) or ""),
            }

            divergence = evaluate_simulation_divergence(
                predicted_trajectory_scores=getattr(execution_result, "predicted_trajectory_scores", None),
                semantic_success=getattr(execution_result, "semantic_success", execution_result.success),
                unified_failure_type=(
                    getattr(getattr(execution_result, "unified_failure_type", None), "value", None)
                    or str(getattr(execution_result, "unified_failure_type", "none") or "none")
                ),
                state_diff_report=getattr(execution_result, "state_diff_report", None),
                world_model_delta_summary=getattr(execution_result, "world_model_delta_summary", None),
                hierarchical_planning_summary=hierarchical_diag if isinstance(hierarchical_diag, dict) else {},
            )
            recovery = decide_recovery_strategy(
                divergence_report=divergence,
                config=cfg,
                automation_mode=bool(automation_mode),
                has_alternative_path=bool((hierarchical_diag or {}).get("ranked_low_level_candidates")),
            )
            loop_summary = update_incremental_world_model_loop(
                (memory_context.get("world_model_incremental_update_loop") if isinstance(memory_context.get("world_model_incremental_update_loop"), dict) else {}),
                world_model_delta_summary=getattr(execution_result, "world_model_delta_summary", None),
                divergence_report=divergence,
            )
            simulation_divergence_summary = {
                **divergence,
                "recovery_strategy": recovery,
                "incremental_world_model_update_loop": loop_summary,
            }

            memory_context["world_model_incremental_update_loop"] = loop_summary
            memory_context["hierarchical_runtime"] = {
                "last_divergence": divergence,
                "last_recovery_strategy": recovery,
                "last_updated_at": datetime.now(UTC).isoformat(),
            }
            memory_context["hierarchical_recovery_hint"] = {
                "pending": True,
                "selected_recovery_action": str(recovery.get("selected_recovery_action") or "none"),
                "advisory_only": bool(recovery.get("advisory_only", True)),
                "step_id": str((state.get("last_action") or {}).get("step_id") or ""),
                "divergence_score": float(divergence.get("divergence_score") or 0.0),
                "prediction_valid": bool(divergence.get("prediction_valid")),
                "reasons": list(recovery.get("reasons") or []),
            }

            execution_result = cls._attach_hierarchical_phase49_summaries(
                execution_result=execution_result,
                execution_record=execution_record,
                hierarchical_planning_summary=hierarchical_summary,
                simulation_divergence_summary=simulation_divergence_summary,
            )
        except Exception as exc:  # noqa: BLE001
            logger.debug("Phase49 hierarchical annotation skipped", error=str(exc))
        return execution_result

    @classmethod
    def _annotate_execution_result_multi_view_phase50(
        cls,
        *,
        state: AgentState,
        execution_result: Any,  # noqa: ANN401
        execution_record: Any | None = None,  # noqa: ANN401
        capability: str,
        parameters: dict[str, Any] | None = None,
    ) -> Any:  # noqa: ANN401
        if not isinstance(execution_result, ExecutionResult):
            return execution_result
        try:
            cfg = load_multi_view_world_model_config(state)
            if not cfg.enabled:
                return execution_result

            memory_context = cls._ensure_memory_context(state)
            raw_store = None
            if isinstance(memory_context.get("multi_view_world_memory"), dict):
                raw_store = memory_context.get("multi_view_world_memory")
            elif isinstance((memory_context.get("hierarchical_planning") or {}).get("multi_view_world_memory"), dict):
                raw_store = (memory_context.get("hierarchical_planning") or {}).get("multi_view_world_memory")
            elif isinstance(memory_context.get("world_memory"), dict):
                raw_store = MultiViewWorldModel.bootstrap_from_world_memory(
                    memory_context.get("world_memory"),
                    view_list=list(cfg.view_list),
                    max_transitions=int(cfg.max_view_transitions),
                ).to_store()
            model = MultiViewWorldModel.from_store(raw_store if isinstance(raw_store, dict) else None)

            pre_state = getattr(execution_result, "pre_action_state", None)
            post_state = getattr(execution_result, "post_action_state", None)
            diff_report = getattr(execution_result, "state_diff_report", None)
            drift_report = getattr(execution_result, "drift_report", None)
            unified_failure_type = getattr(execution_result, "unified_failure_type", UnifiedFailureType.NONE)
            unified_value = unified_failure_type.value if hasattr(unified_failure_type, "value") else str(unified_failure_type or "none")

            base_transition = {
                "pre_state": cls._snapshotish_to_dict(pre_state) or {},
                "post_state": cls._snapshotish_to_dict(post_state) or {},
                "action": {
                    "kind": "capability",
                    "capability": str(capability or ""),
                    "parameters": dict(parameters or {}),
                },
                "state_diff_report": cls._snapshotish_to_dict(diff_report) or {},
                "drift_report": cls._snapshotish_to_dict(drift_report) or {},
                "semantic_success": bool(getattr(execution_result, "semantic_success", execution_result.success)),
                "unified_failure_type": unified_value,
                "metadata": {
                    "step_id": str((state.get("last_action") or {}).get("step_id") or ""),
                    "execution_id": str(getattr(execution_result, "execution_id", "")),
                },
            }

            view_ids = list(cfg.view_list)
            for view_id in view_ids:
                projected = cls._phase50_project_transition_to_view(view_id=view_id, transition=base_transition)
                model.update(view_id, projected, max_transitions=int(cfg.max_view_transitions))

            hierarchical_diag = memory_context.get("hierarchical_planning") if isinstance(memory_context.get("hierarchical_planning"), dict) else {}
            ranked_paths = list((hierarchical_diag or {}).get("cross_view_ranked_paths") or (hierarchical_diag or {}).get("ranked_hierarchical_paths") or [])
            top_path = ranked_paths[0] if ranked_paths and isinstance(ranked_paths[0], dict) else {}

            sim = simulate_cross_view(
                model,
                {
                    "domain": str(state.get("domain") or "unknown"),
                    "state_fingerprint": str(
                        ((base_transition.get("post_state") or {}).get("state_fingerprint"))
                        or ((base_transition.get("pre_state") or {}).get("state_fingerprint"))
                        or "runtime"
                    ),
                    "primary_signature": str(
                        ((base_transition.get("post_state") or {}).get("primary_signature"))
                        or ((base_transition.get("pre_state") or {}).get("primary_signature"))
                        or "runtime"
                    ),
                    "affordance_signature": str(
                        ((base_transition.get("post_state") or {}).get("affordance_signature"))
                        or ((base_transition.get("pre_state") or {}).get("affordance_signature"))
                        or ""
                    ),
                    "action": base_transition.get("action"),
                },
                list(view_ids),
                int(cfg.default_horizon),
                action_sequence=[dict(base_transition.get("action") or {})],
                config=cfg,
            )

            replay = model.build_replay_batches(batch_size=16)
            memory_context["multi_view_world_memory"] = model.to_store()
            memory_context["multi_view_replay_batches"] = {
                "batch_size": replay.get("batch_size"),
                "batch_count": len(list(replay.get("batches") or [])),
                "view_batch_counts": {
                    str((b or {}).get("view_id") or "unknown"): 0 for b in list(replay.get("batches") or [])
                },
                "replay_fingerprint": replay.get("replay_fingerprint"),
            }
            view_batch_counts: dict[str, int] = {}
            for row in list(replay.get("batches") or []):
                if not isinstance(row, dict):
                    continue
                vid = str(row.get("view_id") or "unknown")
                view_batch_counts[vid] = view_batch_counts.get(vid, 0) + 1
            memory_context["multi_view_replay_batches"]["view_batch_counts"] = dict(sorted(view_batch_counts.items()))

            planner_summary = (hierarchical_diag or {}).get("multi_view_world_model")
            if not isinstance(planner_summary, dict):
                planner_summary = {}
            memory_context["multi_view_world_model"] = {
                **planner_summary,
                "runtime_last_prediction_confidence_score": sim.get("prediction_confidence_score"),
                "runtime_last_alignment_score": sim.get("cross_view_alignment_score"),
                "runtime_last_single_view_mode": sim.get("single_view_mode"),
                "runtime_last_updated_at": datetime.now(UTC).isoformat(),
            }

            telemetry_events = [dict(x) for x in list(sim.get("telemetry_events") or []) if isinstance(x, dict)]
            multi_view_prediction_summary = {
                "enabled": True,
                "mode": str(cfg.mode),
                "view_list": list(view_ids),
                "updated_views": list(view_ids),
                "prediction_confidence_score": float(sim.get("prediction_confidence_score") or 0.0),
                "cross_view_alignment_score": float(sim.get("cross_view_alignment_score") or 0.0),
                "single_view_mode": bool(sim.get("single_view_mode")),
                "fallback": dict(sim.get("fallback") or {}),
                "telemetry_event_names": [str((e or {}).get("event_name") or "") for e in telemetry_events],
                "replay_batch_count": int(len(list(replay.get("batches") or []))),
                "view_memory_index": dict((model.to_store().get("index") or {})),
            }
            cross_view_score_summary = {
                "planner_top_path_id": str((top_path or {}).get("path_id") or ""),
                "planner_cross_view_final_score": float((top_path or {}).get("cross_view_final_score") or 0.0),
                "planner_local_view_score": float((top_path or {}).get("local_view_score") or 0.0),
                "planner_global_view_score": float((top_path or {}).get("global_view_score") or 0.0),
                "planner_alignment_score": float((top_path or {}).get("cross_view_alignment_score") or 0.0),
                "planner_prediction_confidence_score": float((top_path or {}).get("prediction_confidence_score") or 0.0),
                "runtime_prediction_confidence_score": float(sim.get("prediction_confidence_score") or 0.0),
                "runtime_cross_view_alignment_score": float(sim.get("cross_view_alignment_score") or 0.0),
                "telemetry_events": telemetry_events[-8:],
            }

            execution_result = cls._attach_multi_view_phase50_summaries(
                execution_result=execution_result,
                execution_record=execution_record,
                multi_view_prediction_summary=multi_view_prediction_summary,
                cross_view_score_summary=cross_view_score_summary,
            )
        except Exception as exc:  # noqa: BLE001
            logger.debug("Phase50 multi-view annotation skipped", error=str(exc))
        return execution_result

    @staticmethod
    def _snapshotish_to_dict(value: Any) -> dict[str, Any] | None:  # noqa: ANN401
        if value is None:
            return None
        if hasattr(value, "model_dump"):
            try:
                payload = value.model_dump(mode="json")
                return payload if isinstance(payload, dict) else None
            except Exception:
                return None
        if isinstance(value, dict):
            return dict(value)
        return None

    @staticmethod
    def _phase50_project_transition_to_view(*, view_id: str, transition: dict[str, Any]) -> dict[str, Any]:
        row = dict(transition or {})
        pre = dict(row.get("pre_state") or {})
        post = dict(row.get("post_state") or {})
        action = dict(row.get("action") or {})
        diff = dict(row.get("state_diff_report") or {})
        view = str(view_id or "unknown")
        if view == "local_agent":
            return {
                **row,
                "pre_state": {**pre, "view_id": view},
                "post_state": {**post, "view_id": view},
                "metadata": {**dict(row.get("metadata") or {}), "view_id": view},
            }
        if view == "global_state":
            agg_pre = {
                "domain": f"global:{pre.get('domain') or post.get('domain') or 'unknown'}",
                "state_fingerprint": hashlib.sha256(
                    json.dumps(
                        {"view": view, "phase": "pre", "pre": pre.get("state_fingerprint"), "cap": action.get("capability")},
                        sort_keys=True,
                        default=str,
                    ).encode("utf-8")
                ).hexdigest()[:24],
                "primary_signature": str(pre.get("primary_signature") or pre.get("state_fingerprint") or ""),
                "affordance_signature": str(pre.get("affordance_signature") or ""),
                "view_id": view,
            }
            agg_post = {
                "domain": f"global:{post.get('domain') or pre.get('domain') or 'unknown'}",
                "state_fingerprint": hashlib.sha256(
                    json.dumps(
                        {"view": view, "phase": "post", "post": post.get("state_fingerprint"), "cap": action.get("capability"), "effect": diff.get("effect_occurred")},
                        sort_keys=True,
                        default=str,
                    ).encode("utf-8")
                ).hexdigest()[:24],
                "primary_signature": str(post.get("primary_signature") or post.get("state_fingerprint") or ""),
                "affordance_signature": str(post.get("affordance_signature") or ""),
                "view_id": view,
            }
            return {**row, "pre_state": agg_pre, "post_state": agg_post, "metadata": {**dict(row.get("metadata") or {}), "view_id": view}}
        if view == "external_observer":
            return {
                **row,
                "pre_state": {**pre, "state_fingerprint": hashlib.sha256(str(pre).encode("utf-8")).hexdigest()[:24], "view_id": view},
                "post_state": {**post, "state_fingerprint": hashlib.sha256(str(post).encode("utf-8")).hexdigest()[:24], "view_id": view},
                "metadata": {**dict(row.get("metadata") or {}), "view_id": view, "observer_projection": True},
            }
        if view == "latent_system":
            lat_pre = hashlib.sha256(json.dumps({"pre": pre, "cap": action.get("capability")}, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:24]
            lat_post = hashlib.sha256(json.dumps({"post": post, "cap": action.get("capability"), "diff": diff}, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:24]
            return {
                **row,
                "pre_state": {"domain": "latent_system", "state_fingerprint": lat_pre, "primary_signature": str(pre.get("state_fingerprint") or ""), "view_id": view},
                "post_state": {"domain": "latent_system", "state_fingerprint": lat_post, "primary_signature": str(post.get("state_fingerprint") or ""), "view_id": view},
                "metadata": {**dict(row.get("metadata") or {}), "view_id": view, "latent_projection": True},
            }
        return {**row, "pre_state": {**pre, "view_id": view}, "post_state": {**post, "view_id": view}, "metadata": {**dict(row.get("metadata") or {}), "view_id": view}}

    @staticmethod
    def _adaptive_candidates_from_memory_context(
        state: AgentState,
        *,
        routed_capability: str,
        routed_parameters: dict[str, Any],
    ) -> list[dict[str, Any]]:
        candidates: list[dict[str, Any]] = [
            {
                "candidate_id": "candidate_current_step",
                "is_current": True,
                "source": "executor_current",
                "candidate_kind": "step",
                "capability": str(routed_capability or ""),
                "action_sequence": [
                    {
                        "kind": "capability",
                        "capability": str(routed_capability or ""),
                        "parameters": dict(routed_parameters or {}),
                    }
                ],
            }
        ]
        memory_context = state.get("memory_context")
        if not isinstance(memory_context, dict):
            return candidates

        adaptive_diag = memory_context.get("adaptive_decision")
        if isinstance(adaptive_diag, dict):
            ranked = adaptive_diag.get("ranked_plan_list")
            if isinstance(ranked, list):
                for idx, row in enumerate(ranked[:6], start=1):
                    if not isinstance(row, dict):
                        continue
                    seq = row.get("action_sequence")
                    if not isinstance(seq, list) or not seq:
                        continue
                    first = seq[0] if isinstance(seq[0], dict) else None
                    if not isinstance(first, dict):
                        continue
                    candidates.append(
                        {
                            "candidate_id": str(row.get("candidate_id") or f"adaptive_rank_{idx}"),
                            "is_current": False,
                            "source": "planner_adaptive_ranking",
                            "candidate_kind": "step",
                            "capability": str(first.get("capability") or ""),
                            "action_sequence": [copy.deepcopy(first)],
                        }
                    )

        hierarchical_diag = memory_context.get("hierarchical_planning")
        if isinstance(hierarchical_diag, dict):
            ranked_low = hierarchical_diag.get("ranked_low_level_candidates")
            if isinstance(ranked_low, list):
                for idx, row in enumerate(ranked_low[:6], start=1):
                    if not isinstance(row, dict):
                        continue
                    seq = row.get("action_sequence")
                    if not isinstance(seq, list) or not seq:
                        continue
                    first = seq[0] if isinstance(seq[0], dict) else None
                    if not isinstance(first, dict):
                        continue
                    candidates.append(
                        {
                            "candidate_id": str(row.get("candidate_id") or f"hier_rank_{idx}"),
                            "is_current": False,
                            "source": "phase49_hierarchical_long_horizon",
                            "candidate_kind": "step",
                            "capability": str(first.get("capability") or ""),
                            "action_sequence": [copy.deepcopy(first)],
                        }
                    )

        advisory = memory_context.get("world_model_advisory") or memory_context.get("world_model_advisory_runtime")
        if isinstance(advisory, dict):
            scores = advisory.get("predicted_trajectory_scores")
            if isinstance(scores, list):
                for idx, row in enumerate(scores[:6], start=1):
                    if not isinstance(row, dict):
                        continue
                    seq = row.get("action_sequence")
                    if not isinstance(seq, list) or not seq:
                        continue
                    first = seq[0] if isinstance(seq[0], dict) else None
                    if not isinstance(first, dict):
                        continue
                    candidates.append(
                        {
                            "candidate_id": f"wm_score_{idx}",
                            "is_current": False,
                            "source": "world_model_advisory",
                            "candidate_kind": "step",
                            "capability": str(first.get("capability") or ""),
                            "action_sequence": [copy.deepcopy(first)],
                        }
                    )
        # Deduplicate by (capability, params)
        seen: set[str] = set()
        deduped: list[dict[str, Any]] = []
        for row in candidates:
            seq = row.get("action_sequence")
            first = seq[0] if isinstance(seq, list) and seq and isinstance(seq[0], dict) else {}
            try:
                sig = json.dumps(
                    {
                        "capability": str(first.get("capability") or ""),
                        "parameters": dict(first.get("parameters") or {}),
                    },
                    sort_keys=True,
                    ensure_ascii=False,
                    default=str,
                )
            except Exception:
                sig = str(first)
            if sig in seen:
                continue
            seen.add(sig)
            deduped.append(row)
        return deduped

    @staticmethod
    def _is_adaptive_branch_capability_compatible(
        original_capability: str,
        candidate_capability: str,
    ) -> bool:
        """Return whether adaptive branching may switch to candidate capability.

        Runtime guardrail:
        - keep strict semantic capabilities stable (notably web.agent/web.navigate),
        - allow broader branching for non-strict capabilities.
        """
        original = str(original_capability or "").strip().lower()
        candidate = str(candidate_capability or "").strip().lower()
        if not original or not candidate:
            return False
        if original == candidate:
            return True
        strict_capabilities = {
            "web.agent",
            "web.navigate",
        }
        if original in strict_capabilities:
            return False
        if original.startswith("brain.") or candidate.startswith("brain."):
            return False
        return True

    async def _hierarchical_recovery_pre_execution_gate_update(
        self,
        *,
        state: AgentState,
        plan: Any,  # noqa: ANN401
        step: Any,  # noqa: ANN401
        todo_list: list[TodoItem],
        todo_revision: int,
        automation_mode: bool,
    ) -> dict[str, Any]:
        cfg = load_hierarchical_planning_config(state)
        if not cfg.enabled or not bool(cfg.enable_executor_divergence_recovery):
            return {}
        if str(cfg.recovery_enforcement_mode) != "active":
            return {}
        memory_context = self._ensure_memory_context(state)
        hint = memory_context.get("hierarchical_recovery_hint")
        if not isinstance(hint, dict) or not bool(hint.get("pending")):
            return {}
        action = str(hint.get("selected_recovery_action") or "none")
        if action in {"", "none", "retry_with_alternative"}:
            return {}
        if bool(hint.get("advisory_only", True)):
            return {}
        consumed_key = f"{getattr(step, 'step_id', '')}:{action}"
        if str(memory_context.get("hierarchical_recovery_hint_last_consumed") or "") == consumed_key:
            return {}

        decision_summary = {
            "phase49_hierarchical_recovery_hint": copy.deepcopy(hint),
            "selected_action": action,
            "source": "simulation_divergence_recovery",
        }
        if action == "replan":
            update = await self._adaptive_policy_gate_update(
                state=state,
                plan=plan,
                step=step,
                todo_list=todo_list,
                todo_revision=todo_revision,
                decision_summary=decision_summary,
                action="replan",
            )
        elif action == "abort_task":
            update = await self._adaptive_policy_gate_update(
                state=state,
                plan=plan,
                step=step,
                todo_list=todo_list,
                todo_revision=todo_revision,
                decision_summary=decision_summary,
                action="abort_task",
            )
        elif action == "wait_for_human_approval" and not automation_mode:
            update = await self._adaptive_policy_gate_update(
                state=state,
                plan=plan,
                step=step,
                todo_list=todo_list,
                todo_revision=todo_revision,
                decision_summary=decision_summary,
                action="wait_for_human_approval",
            )
        elif action == "wait_for_human_approval" and automation_mode:
            update = await self._adaptive_policy_gate_update(
                state=state,
                plan=plan,
                step=step,
                todo_list=todo_list,
                todo_revision=todo_revision,
                decision_summary=decision_summary,
                action="replan",
            )
        else:
            update = {}

        if update:
            memory_context["hierarchical_recovery_hint_last_consumed"] = consumed_key
            if isinstance(memory_context.get("hierarchical_recovery_hint"), dict):
                memory_context["hierarchical_recovery_hint"]["pending"] = False
        return update

    @classmethod
    def _build_adaptive_pre_execution_decision(
        cls,
        *,
        state: AgentState,
        routed_capability: str,
        routed_parameters: dict[str, Any],
        step: Any,  # noqa: ANN401
    ) -> dict[str, Any]:
        cfg = load_adaptive_planning_config(state)
        if not cfg.enabled:
            return {
                "config": cfg,
                "enabled": False,
                "routed_capability": routed_capability,
                "routed_parameters": dict(routed_parameters or {}),
                "summary": {
                    "enabled": False,
                    "mode": cfg.mode,
                    "selected_action": "commit_current_step",
                    "reason": "adaptive_model_based_planning_disabled",
                },
            }

        current_state = cls._capture_pre_action_state_snapshot(
            state=state,
            capability=routed_capability,
            parameters=routed_parameters,
        )
        memory_context = cls._ensure_memory_context(state)
        world_memory_store = memory_context.get("world_memory") if isinstance(memory_context.get("world_memory"), dict) else {}
        learner = WorldModelLearner()
        learner.update_model(world_memory_recent_transitions(world_memory_store, limit=96))
        candidates = cls._adaptive_candidates_from_memory_context(
            state,
            routed_capability=routed_capability,
            routed_parameters=routed_parameters,
        )[: max(1, int(cfg.top_n_candidates))]
        predictive_rows: list[dict[str, Any]] = []
        simulation_trace_summaries: list[dict[str, Any]] = []
        for row in candidates:
            seq = [dict(x) for x in list(row.get("action_sequence") or []) if isinstance(x, dict)]
            if not seq:
                continue
            traj = learner.simulate_trajectory(current_state, seq[: max(1, int(cfg.simulation_horizon))])
            score_rows = score_predicted_outcomes([traj], None, sequences=[seq])
            top = score_rows[0] if score_rows else None
            predictive_rows.append(
                {
                    "candidate_id": row.get("candidate_id"),
                    "source": "executor_step_simulation",
                    "semantic_success_likelihood": float(
                        (top.semantic_success_likelihood if top is not None else traj.predicted_semantic_success_likelihood) or 0.0
                    ),
                    "unified_failure_risk": float((top.unified_failure_risk if top is not None else traj.predicted_failure_risk) or 0.0),
                    "structural_drift_risk": float((top.structural_drift_risk if top is not None else 0.0) or 0.0),
                    "environment_effect_score": float(
                        (top.environment_effect_score if top is not None else traj.predicted_effect_score) or 0.0
                    ),
                    "observable_effect_confidence": float(traj.predicted_effect_score or 0.0),
                    "observable_state_diff_significance": float(
                        sum(float((d or {}).get("structural_drift_risk") or 0.0) for d in traj.predicted_diffs)
                        / max(1, len(traj.predicted_diffs))
                    ),
                }
            )
            simulation_trace_summaries.append(
                {
                    "candidate_id": row.get("candidate_id"),
                    "trajectory_fingerprint": traj.trajectory_fingerprint,
                    "horizon": traj.horizon,
                    "predicted_semantic_success_likelihood": traj.predicted_semantic_success_likelihood,
                    "predicted_failure_risk": traj.predicted_failure_risk,
                }
            )
        rank_report = evaluate_plan_candidates(
            candidates,
            {"candidate_predictions": predictive_rows},
            world_memory_store,
            cfg,
        )
        chosen_capability = routed_capability
        chosen_parameters = dict(routed_parameters or {})
        chosen_candidate_row = None
        for row in candidates:
            if str(row.get("candidate_id") or "") == str(rank_report.selected_candidate_id or ""):
                chosen_candidate_row = row
                break
        if rank_report.selected_action in {"simulate_alternative_path", "retry_action_with_exploration"} and isinstance(
            chosen_candidate_row,
            dict,
        ):
            seq = chosen_candidate_row.get("action_sequence")
            first = seq[0] if isinstance(seq, list) and seq and isinstance(seq[0], dict) else None
            if isinstance(first, dict):
                chosen_capability = str(first.get("capability") or chosen_capability)
                params = first.get("parameters")
                if isinstance(params, dict):
                    chosen_parameters = dict(params)
        branch_compatibility_ok = cls._is_adaptive_branch_capability_compatible(
            routed_capability,
            chosen_capability,
        )
        branch_blocked_reason: str | None = None
        suggested_capability = str(chosen_capability or routed_capability)
        if not branch_compatibility_ok:
            chosen_capability = str(routed_capability or "")
            chosen_parameters = dict(routed_parameters or {})
            branch_blocked_reason = "incompatible_capability_transition"

        summary = {
            "enabled": True,
            "mode": cfg.mode,
            "selected_action": rank_report.selected_action,
            "selected_candidate_id": rank_report.selected_candidate_id,
            "selected_rank": rank_report.selected_rank,
            "top_score": rank_report.top_score,
            "current_score": rank_report.current_score,
            "score_delta_vs_current": rank_report.score_delta_vs_current,
            "thresholds_triggered": list(rank_report.thresholds_triggered),
            "ranked_candidates": [row.model_dump(mode="json") for row in rank_report.ranked_candidates[:5]],
            "simulation_trace_summaries": simulation_trace_summaries[:5],
            "weights": cfg.weights.model_dump(mode="json"),
            "thresholds": cfg.thresholds.model_dump(mode="json"),
            "step_id": str(getattr(step, "step_id", "")),
            "original_capability": str(routed_capability or ""),
            "selected_capability": str(chosen_capability or ""),
            "suggested_capability": suggested_capability,
            "branch_compatibility_ok": bool(branch_compatibility_ok),
            "branch_blocked_reason": branch_blocked_reason,
            "selected_parameters_changed": bool(dict(routed_parameters or {}) != dict(chosen_parameters or {})),
            "report_fingerprint": rank_report.report_fingerprint,
        }
        return {
            "config": cfg,
            "enabled": True,
            "routed_capability": chosen_capability,
            "routed_parameters": chosen_parameters,
            "rank_report": rank_report,
            "summary": summary,
        }

    async def _adaptive_policy_gate_update(
        self,
        *,
        state: AgentState,
        plan: Any,  # noqa: ANN401
        step: Any,  # noqa: ANN401
        todo_list: list[TodoItem],
        todo_revision: int,
        decision_summary: dict[str, Any],
        action: str,
    ) -> dict[str, Any]:
        action = str(action or "commit_current_step")
        if action == "replan":
            todo_list, todo_delta = self._mark_todo_status(
                todo_list,
                step.step_id,
                TodoStatus.PENDING,
                note="adaptive_policy_replan",
                increment_attempt=False,
            )
            todo_revision += todo_delta
            return {
                "plan": None,
                "task_status": TaskStatus.EXECUTING,
                "error": "adaptive_policy_replan",
                "error_code": "adaptive_policy_replan",
                "error_details": {"adaptive_decision_summary": decision_summary},
                "todo_items_replanned": int(state.get("todo_items_replanned", 0)) + 1,
                "todo_list": todo_list,
                "todo_revision": todo_revision,
                "last_update": datetime.now(UTC),
            }
        if action == "abort_task":
            todo_list, todo_delta = self._mark_todo_status(
                todo_list,
                step.step_id,
                TodoStatus.FAILED,
                note="adaptive_policy_abort",
                increment_attempt=False,
            )
            todo_revision += todo_delta
            return {
                "plan": plan,
                "task_status": TaskStatus.FAILED,
                "error": "adaptive_policy_abort",
                "error_code": "adaptive_policy_abort",
                "error_details": {"adaptive_decision_summary": decision_summary},
                "failed_steps": state.get("failed_steps", 0) + 1,
                "todo_list": todo_list,
                "todo_revision": todo_revision,
                "last_update": datetime.now(UTC),
            }
        if action == "wait_for_human_approval":
            todo_list, todo_delta = self._mark_todo_status(
                todo_list,
                step.step_id,
                TodoStatus.PENDING,
                note="adaptive_policy_wait_human",
                increment_attempt=False,
            )
            todo_revision += todo_delta
            return {
                "task_status": TaskStatus.WAITING_HUMAN,
                "human_interventions": state.get("human_interventions", 0) + 1,
                "hitl_request": HITLRequest(
                    request_id=str(uuid4()),
                    reason="adaptive_policy_wait_human",
                    context={"adaptive_decision_summary": decision_summary},
                    timeout_seconds=300,
                    user_explanation="Adaptive policy marked this step as high-risk and requests review.",
                    action_summary=str(getattr(step, "action", "") or getattr(step, "capability", "")),
                    risk_description="Model-based risk thresholds exceeded.",
                    if_approved="The agent will continue with the selected step.",
                    if_rejected="The agent will replan or abort this step.",
                ),
                "error_details": {"adaptive_decision_summary": decision_summary},
                "todo_list": todo_list,
                "todo_revision": todo_revision,
                "last_update": datetime.now(UTC),
            }
        return {}

    @classmethod
    def _annotate_execution_result_semantics(
        cls,
        *,
        state: AgentState,
        execution_result: Any,  # noqa: ANN401
        capability: str,
        parameters: dict[str, Any],
        expected_output_keys: list[str] | None = None,
    ) -> Any:  # noqa: ANN401
        if not isinstance(execution_result, ExecutionResult):
            return execution_result
        semantic_state = cls._semantic_eval_state(
            state,
            capability=capability,
            parameters=parameters,
            expected_output_keys=expected_output_keys,
        )
        try:
            return evaluate_semantic_outcome(execution_result, semantic_state)
        except Exception as exc:  # noqa: BLE001
            logger.debug(
                "Semantic outcome annotation skipped",
                capability=capability,
                error=str(exc),
            )
            return execution_result

    @staticmethod
    def _annotate_unified_failure_type(
        *,
        state: AgentState,
        execution_result: Any,  # noqa: ANN401
        planner_context: dict[str, Any] | None,
    ) -> Any:  # noqa: ANN401
        if not isinstance(execution_result, ExecutionResult):
            return execution_result
        try:
            execution_result.unified_failure_type = classify_unified_failure(execution_result, planner_context, state)
        except Exception as exc:  # noqa: BLE001
            logger.debug("Unified failure classification skipped", error=str(exc))
            execution_result.unified_failure_type = UnifiedFailureType.NONE
        return execution_result

    @classmethod
    def _classify_capability_result_unified_failure(
        cls,
        *,
        state: AgentState,
        step: Any,  # noqa: ANN401
        result: CapabilityResult,
        planner_context: dict[str, Any] | None = None,
    ) -> UnifiedFailureType:
        synthetic = ExecutionResult(
            call_id=f"capability:{getattr(step, 'step_id', 'unknown')}",
            success=bool(result.success),
            status="completed" if bool(result.success) else "failed",
            result=dict(result.data or {}),
            error=(
                None
                if bool(result.success)
                else ExecutionError(
                    code="EXECUTION_FAILED",
                    message=str(result.error or "Capability execution failed"),
                    recoverable=True,
                    category=ErrorCategory.UNKNOWN,
                )
            ),
        )
        synthetic.mark_completed(success=bool(result.success))
        payload = synthetic.result if isinstance(synthetic.result, dict) else {}
        existing_unified = str(payload.get("unified_failure_type") or "").strip().lower()
        semantic_success = payload.get("semantic_success")
        if isinstance(semantic_success, bool):
            synthetic.semantic_success = semantic_success
        semantic_score = payload.get("semantic_score")
        try:
            if semantic_score is not None:
                synthetic.semantic_score = float(semantic_score)
        except (TypeError, ValueError):
            pass
        semantic_reason = payload.get("semantic_reason")
        if semantic_reason is None or isinstance(semantic_reason, str):
            synthetic.semantic_reason = semantic_reason
        summary = payload.get("structured_outcome_summary")
        if isinstance(summary, dict):
            synthetic.structured_outcome_summary = dict(summary)
        structured_observation = payload.get("structured_observation")
        if isinstance(structured_observation, dict):
            synthetic.structured_observation = structured_observation
        structure_representation = payload.get("structure_representation")
        if isinstance(structure_representation, dict):
            synthetic.structure_representation = structure_representation
        inferred_schema = payload.get("inferred_schema")
        if isinstance(inferred_schema, dict):
            synthetic.inferred_schema = inferred_schema
        drift_report = payload.get("drift_report")
        if isinstance(drift_report, dict):
            synthetic.drift_report = drift_report
        pre_action_state = payload.get("pre_action_state")
        if isinstance(pre_action_state, dict):
            synthetic.pre_action_state = pre_action_state
        post_action_state = payload.get("post_action_state")
        if isinstance(post_action_state, dict):
            synthetic.post_action_state = post_action_state
        state_diff_report = payload.get("state_diff_report")
        if isinstance(state_diff_report, dict):
            synthetic.state_diff_report = state_diff_report
        predicted_scores = payload.get("predicted_trajectory_scores")
        if isinstance(predicted_scores, list):
            synthetic.predicted_trajectory_scores = [dict(x) for x in predicted_scores if isinstance(x, dict)]
        world_model_summary = payload.get("world_model_delta_summary")
        if isinstance(world_model_summary, dict):
            synthetic.world_model_delta_summary = dict(world_model_summary)
        adaptive_decision_summary = payload.get("adaptive_decision_summary")
        if isinstance(adaptive_decision_summary, dict):
            synthetic.adaptive_decision_summary = dict(adaptive_decision_summary)
        hierarchical_planning_summary = payload.get("hierarchical_planning_summary")
        if isinstance(hierarchical_planning_summary, dict):
            synthetic.hierarchical_planning_summary = dict(hierarchical_planning_summary)
        simulation_divergence_summary = payload.get("simulation_divergence_summary")
        if isinstance(simulation_divergence_summary, dict):
            synthetic.simulation_divergence_summary = dict(simulation_divergence_summary)
        multi_view_prediction_summary = payload.get("multi_view_prediction_summary")
        if isinstance(multi_view_prediction_summary, dict):
            synthetic.multi_view_prediction_summary = dict(multi_view_prediction_summary)
        cross_view_score_summary = payload.get("cross_view_score_summary")
        if isinstance(cross_view_score_summary, dict):
            synthetic.cross_view_score_summary = dict(cross_view_score_summary)
        planner_policy_learning_summary = payload.get("planner_policy_learning_summary")
        sanitized_planner_policy_learning = ExecutorNode._sanitize_planner_policy_learning_summary_phase51(
            planner_policy_learning_summary,
        )
        if isinstance(sanitized_planner_policy_learning, dict):
            synthetic.planner_policy_learning_summary = sanitized_planner_policy_learning
        for field_name in (
            "skill_extraction_summary",
            "skill_admission_summary",
            "skill_retrieval_summary",
            "skill_reuse_summary",
            "skill_composition_summary",
            "api_synthesis_summary",
        ):
            sanitized = ExecutorNode._sanitize_phase52_summary(payload.get(field_name))
            if isinstance(sanitized, dict):
                setattr(synthetic, field_name, sanitized)
        for field_name in (
            "learning_signal_fusion_summary",
            "learning_driven_planning_summary",
            "policy_application_summary",
            "skill_influence_summary",
            "world_model_influence_summary",
            "go_no_go_readiness_summary",
        ):
            sanitized = ExecutorNode._sanitize_phase53_summary(payload.get(field_name))
            if isinstance(sanitized, dict):
                setattr(synthetic, field_name, sanitized)
        state_sufficiency_summary = payload.get("state_sufficiency_summary")
        sanitized_state_sufficiency = ExecutorNode._sanitize_phase54_summary(state_sufficiency_summary)
        if isinstance(sanitized_state_sufficiency, dict):
            synthetic.state_sufficiency_summary = sanitized_state_sufficiency
        observation_fabric_summary = payload.get("observation_fabric_summary")
        sanitized_observation_fabric = ExecutorNode._sanitize_phase55_summary(observation_fabric_summary)
        if isinstance(sanitized_observation_fabric, dict):
            synthetic.observation_fabric_summary = sanitized_observation_fabric
        evidence_bundle_ref = payload.get("evidence_bundle_ref")
        if isinstance(evidence_bundle_ref, dict):
            synthetic.evidence_bundle_ref = dict(evidence_bundle_ref)
        decision_context_summary = payload.get("decision_context_summary")
        if isinstance(decision_context_summary, dict):
            synthetic.decision_context_summary = dict(decision_context_summary)
        root_cause_features = payload.get("root_cause_features")
        if isinstance(root_cause_features, dict):
            synthetic.root_cause_features = dict(root_cause_features)
        teacher_trigger_summary = payload.get("teacher_trigger_summary")
        if isinstance(teacher_trigger_summary, dict):
            synthetic.teacher_trigger_summary = dict(teacher_trigger_summary)
        teacher_critique_consumption = payload.get("teacher_critique_consumption")
        if isinstance(teacher_critique_consumption, dict):
            synthetic.teacher_critique_consumption = dict(teacher_critique_consumption)
        learning_effect_record = payload.get("learning_effect_record")
        if isinstance(learning_effect_record, dict):
            synthetic.learning_effect_record = dict(learning_effect_record)
        producer_compliance_summary = payload.get("producer_compliance_summary")
        if isinstance(producer_compliance_summary, dict):
            synthetic.producer_compliance_summary = dict(producer_compliance_summary)

        error_code = str(payload.get("error_code") or "").strip().lower()
        if existing_unified and existing_unified not in {"", UnifiedFailureType.NONE.value} and not error_code.startswith(
            "runtime_domain"
        ):
            try:
                return UnifiedFailureType(existing_unified)
            except ValueError:
                pass
        if error_code:
            if "anti_bot" in error_code:
                if isinstance(synthetic.result, dict):
                    synthetic.result["anti_bot_detected"] = True
            if "runtime_domain" in error_code:
                synthetic.error = ExecutionError(
                    code="RUNTIME_DOMAIN_VIOLATION",
                    message=str(result.error or "Runtime domain violation"),
                    recoverable=True,
                    category=ErrorCategory.PERMISSION,
                )
            if error_code in {"safety_block", "policy_block"}:
                synthetic.error = ExecutionError(
                    code=error_code.upper(),
                    message=str(result.error or error_code),
                    recoverable=True,
                    category=ErrorCategory.PERMISSION,
                )
        if synthetic.error is None and not synthetic.success:
            synthetic.error = ExecutionError(
                code="EXECUTION_FAILED",
                message=str(result.error or "Capability execution failed"),
                recoverable=True,
                category=ErrorCategory.UNKNOWN,
            )
        synthetic = cls._annotate_unified_failure_type(
            state=state,
            execution_result=synthetic,
            planner_context=planner_context,
        )
        return synthetic.unified_failure_type

    @staticmethod
    def _merge_semantic_fields_into_payload(
        *,
        payload: dict[str, Any] | None,
        execution_result: Any,  # noqa: ANN401
    ) -> dict[str, Any]:
        data = dict(payload or {})
        data["semantic_success"] = bool(getattr(execution_result, "semantic_success", True))
        raw_score = getattr(execution_result, "semantic_score", 1.0)
        try:
            data["semantic_score"] = float(raw_score)
        except (TypeError, ValueError):
            data["semantic_score"] = 1.0
        data["semantic_reason"] = getattr(execution_result, "semantic_reason", None)
        summary = getattr(execution_result, "structured_outcome_summary", None)
        data["structured_outcome_summary"] = dict(summary) if isinstance(summary, dict) else None
        unified_failure_type = getattr(execution_result, "unified_failure_type", UnifiedFailureType.NONE)
        data["unified_failure_type"] = (
            unified_failure_type.value if hasattr(unified_failure_type, "value") else str(unified_failure_type or "none")
        )
        structured_observation = getattr(execution_result, "structured_observation", None)
        data["structured_observation"] = (
            structured_observation.model_dump(mode="json")
            if hasattr(structured_observation, "model_dump")
            else (dict(structured_observation) if isinstance(structured_observation, dict) else None)
        )
        structure_representation = getattr(execution_result, "structure_representation", None)
        data["structure_representation"] = (
            structure_representation.model_dump(mode="json")
            if hasattr(structure_representation, "model_dump")
            else (dict(structure_representation) if isinstance(structure_representation, dict) else None)
        )
        inferred_schema = getattr(execution_result, "inferred_schema", None)
        data["inferred_schema"] = (
            inferred_schema.model_dump(mode="json")
            if hasattr(inferred_schema, "model_dump")
            else (dict(inferred_schema) if isinstance(inferred_schema, dict) else None)
        )
        drift_report = getattr(execution_result, "drift_report", None)
        data["drift_report"] = (
            drift_report.model_dump(mode="json")
            if hasattr(drift_report, "model_dump")
            else (dict(drift_report) if isinstance(drift_report, dict) else None)
        )
        pre_action_state = getattr(execution_result, "pre_action_state", None)
        data["pre_action_state"] = (
            pre_action_state.model_dump(mode="json")
            if hasattr(pre_action_state, "model_dump")
            else (dict(pre_action_state) if isinstance(pre_action_state, dict) else None)
        )
        post_action_state = getattr(execution_result, "post_action_state", None)
        data["post_action_state"] = (
            post_action_state.model_dump(mode="json")
            if hasattr(post_action_state, "model_dump")
            else (dict(post_action_state) if isinstance(post_action_state, dict) else None)
        )
        state_diff_report = getattr(execution_result, "state_diff_report", None)
        data["state_diff_report"] = (
            state_diff_report.model_dump(mode="json")
            if hasattr(state_diff_report, "model_dump")
            else (dict(state_diff_report) if isinstance(state_diff_report, dict) else None)
        )
        predicted_scores = getattr(execution_result, "predicted_trajectory_scores", None)
        if isinstance(predicted_scores, list):
            data["predicted_trajectory_scores"] = [
                row.model_dump(mode="json") if hasattr(row, "model_dump") else (dict(row) if isinstance(row, dict) else row)
                for row in predicted_scores
            ]
        else:
            data["predicted_trajectory_scores"] = []
        world_model_summary = getattr(execution_result, "world_model_delta_summary", None)
        data["world_model_delta_summary"] = (
            world_model_summary.model_dump(mode="json")
            if hasattr(world_model_summary, "model_dump")
            else (dict(world_model_summary) if isinstance(world_model_summary, dict) else None)
        )
        adaptive_decision_summary = getattr(execution_result, "adaptive_decision_summary", None)
        data["adaptive_decision_summary"] = (
            dict(adaptive_decision_summary) if isinstance(adaptive_decision_summary, dict) else None
        )
        hierarchical_planning_summary = getattr(execution_result, "hierarchical_planning_summary", None)
        data["hierarchical_planning_summary"] = (
            dict(hierarchical_planning_summary) if isinstance(hierarchical_planning_summary, dict) else None
        )
        simulation_divergence_summary = getattr(execution_result, "simulation_divergence_summary", None)
        data["simulation_divergence_summary"] = (
            dict(simulation_divergence_summary) if isinstance(simulation_divergence_summary, dict) else None
        )
        multi_view_prediction_summary = getattr(execution_result, "multi_view_prediction_summary", None)
        data["multi_view_prediction_summary"] = (
            dict(multi_view_prediction_summary) if isinstance(multi_view_prediction_summary, dict) else None
        )
        cross_view_score_summary = getattr(execution_result, "cross_view_score_summary", None)
        data["cross_view_score_summary"] = (
            dict(cross_view_score_summary) if isinstance(cross_view_score_summary, dict) else None
        )
        planner_policy_learning_summary = getattr(execution_result, "planner_policy_learning_summary", None)
        data["planner_policy_learning_summary"] = ExecutorNode._sanitize_planner_policy_learning_summary_phase51(
            planner_policy_learning_summary,
        )
        for field_name in (
            "skill_extraction_summary",
            "skill_admission_summary",
            "skill_retrieval_summary",
            "skill_reuse_summary",
            "skill_composition_summary",
            "api_synthesis_summary",
        ):
            data[field_name] = ExecutorNode._sanitize_phase52_summary(getattr(execution_result, field_name, None))
        for field_name in (
            "learning_signal_fusion_summary",
            "learning_driven_planning_summary",
            "policy_application_summary",
            "skill_influence_summary",
            "world_model_influence_summary",
            "go_no_go_readiness_summary",
        ):
            data[field_name] = ExecutorNode._sanitize_phase53_summary(getattr(execution_result, field_name, None))
        data["state_sufficiency_summary"] = ExecutorNode._sanitize_phase54_summary(
            getattr(execution_result, "state_sufficiency_summary", None),
        )
        data["observation_fabric_summary"] = ExecutorNode._sanitize_phase55_summary(
            getattr(execution_result, "observation_fabric_summary", None),
        )
        for field_name in (
            "evidence_bundle_ref",
            "decision_context_summary",
            "root_cause_features",
            "teacher_trigger_summary",
            "teacher_critique_consumption",
            "learning_effect_record",
            "producer_compliance_summary",
        ):
            value = getattr(execution_result, field_name, None)
            data[field_name] = (
                value.model_dump(mode="json")
                if hasattr(value, "model_dump")
                else (dict(value) if isinstance(value, dict) else None)
            )
        return data

    @staticmethod
    def _merge_error_details_into_result_payload(
        *,
        payload: dict[str, Any] | None,
        error_details: dict[str, Any] | None,
    ) -> dict[str, Any]:
        data = dict(payload or {})
        details = dict(error_details or {})
        if not details:
            return data

        for key in (
            "safety_decision",
            "hitl_request",
            "error_code",
            "effect_unknown",
            "trust_resolution",
            "policy_evaluation",
            "sandbox_decision",
        ):
            if key not in data and key in details:
                data[key] = details[key]

        if "safety_decision" not in data and isinstance(data.get("hitl_request"), dict):
            data["safety_decision"] = "require_human"
        return data

    @staticmethod
    def _append_learning_outcome_event(
        *,
        state: AgentState,
        capability: str,
        success: bool,
        result_payload: dict[str, Any] | None,
        error_text: str | None,
    ) -> None:
        try:
            from aria.core.learning.lessons import append_learning_event  # noqa: PLC0415

            append_learning_event(
                path=ExecutorNode._learning_log_path(state),
                payload={
                    "type": "capability_outcome",
                    "action": str(capability),
                    "success": bool(success),
                    "error": str(error_text or ""),
                    "unified_failure_type": str((result_payload or {}).get("unified_failure_type") or "none"),
                    "semantic_success": (result_payload or {}).get("semantic_success"),
                    "semantic_reason": (result_payload or {}).get("semantic_reason"),
                    "structural_observation_domain": ((result_payload or {}).get("structured_observation") or {}).get("domain"),
                    "structural_top_affinity": (((result_payload or {}).get("structure_representation") or {}).get("summary") or {}).get(
                        "top_affinity"
                    ),
                    "structural_domain_hints": ((result_payload or {}).get("inferred_schema") or {}).get("domain_hints"),
                    "structural_drift_kind": ((result_payload or {}).get("drift_report") or {}).get("drift_kind"),
                    "structural_drift_significance": ((result_payload or {}).get("drift_report") or {}).get(
                        "significance_score"
                    ),
                    "observable_effect_occurred": ((result_payload or {}).get("state_diff_report") or {}).get("effect_occurred"),
                    "observable_state_diff_type": ((result_payload or {}).get("state_diff_report") or {}).get("diff_type"),
                    "observable_state_diff_significance": ((result_payload or {}).get("state_diff_report") or {}).get(
                        "significance_score"
                    ),
                    "world_model_transition_count": ((result_payload or {}).get("world_model_delta_summary") or {}).get(
                        "transition_count"
                    ),
                    "world_model_mean_prediction_similarity": (
                        (result_payload or {}).get("world_model_delta_summary") or {}
                    ).get("mean_prediction_similarity"),
                    "world_model_memory_retrieval_count": ((result_payload or {}).get("world_model_delta_summary") or {}).get(
                        "memory_retrieval_count"
                    ),
                    "predictive_planner_best_score": (
                        ((result_payload or {}).get("predicted_trajectory_scores") or [{}])[0] or {}
                    ).get("score"),
                    "predictive_planner_best_semantic_success": (
                        ((result_payload or {}).get("predicted_trajectory_scores") or [{}])[0] or {}
                    ).get("semantic_success_likelihood"),
                    "adaptive_decision_action": ((result_payload or {}).get("adaptive_decision_summary") or {}).get("selected_action"),
                    "adaptive_decision_chosen_rank": ((result_payload or {}).get("adaptive_decision_summary") or {}).get("selected_rank"),
                    "adaptive_decision_top_score": ((result_payload or {}).get("adaptive_decision_summary") or {}).get("top_score"),
                    "adaptive_decision_score_delta": ((result_payload or {}).get("adaptive_decision_summary") or {}).get(
                        "score_delta_vs_current"
                    ),
                    "hierarchical_top_path_id": ((result_payload or {}).get("hierarchical_planning_summary") or {}).get(
                        "top_hierarchical_path_id"
                    ),
                    "hierarchical_top_path_score": ((result_payload or {}).get("hierarchical_planning_summary") or {}).get(
                        "top_hierarchical_composite_score"
                    ),
                    "hierarchical_ranked_path_count": ((result_payload or {}).get("hierarchical_planning_summary") or {}).get(
                        "ranked_hierarchical_path_count"
                    ),
                    "simulation_divergence_score": ((result_payload or {}).get("simulation_divergence_summary") or {}).get(
                        "divergence_score"
                    ),
                    "simulation_divergence_severity": (
                        ((result_payload or {}).get("simulation_divergence_summary") or {}).get("divergence_severity")
                    ),
                    "simulation_recovery_action": (
                        (((result_payload or {}).get("simulation_divergence_summary") or {}).get("recovery_strategy") or {}).get(
                            "selected_recovery_action"
                        )
                    ),
                    "multi_view_prediction_confidence_score": (
                        ((result_payload or {}).get("multi_view_prediction_summary") or {}).get("prediction_confidence_score")
                    ),
                    "multi_view_cross_view_alignment_score": (
                        ((result_payload or {}).get("multi_view_prediction_summary") or {}).get("cross_view_alignment_score")
                    ),
                    "multi_view_single_view_mode": (
                        ((result_payload or {}).get("multi_view_prediction_summary") or {}).get("single_view_mode")
                    ),
                    "multi_view_fallback_type": (
                        (((result_payload or {}).get("multi_view_prediction_summary") or {}).get("fallback") or {}).get("type")
                    ),
                    "cross_view_planner_top_score": (
                        ((result_payload or {}).get("cross_view_score_summary") or {}).get("planner_cross_view_final_score")
                    ),
                    "cross_view_planner_alignment_score": (
                        ((result_payload or {}).get("cross_view_score_summary") or {}).get("planner_alignment_score")
                    ),
                    "policy_learning_reward_score": (
                        ((result_payload or {}).get("planner_policy_learning_summary") or {}).get("reward_signal") or {}
                    ).get("planner_reward_score"),
                    "policy_learning_executor_reward_score": (
                        ((result_payload or {}).get("planner_policy_learning_summary") or {}).get("reward_signal") or {}
                    ).get("executor_reward_score"),
                    "policy_learning_feedback_confidence": (
                        ((result_payload or {}).get("planner_policy_learning_summary") or {}).get("confidence_propagation") or {}
                    ).get("planner_feedback_confidence"),
                    "policy_learning_executor_feedback_confidence": (
                        ((result_payload or {}).get("planner_policy_learning_summary") or {}).get("confidence_propagation") or {}
                    ).get("executor_feedback_confidence"),
                    "policy_learning_td_error": (
                        ((result_payload or {}).get("planner_policy_learning_summary") or {}).get("td_update") or {}
                    ).get("td_error"),
                    "policy_learning_executor_td_error": (
                        ((result_payload or {}).get("planner_policy_learning_summary") or {}).get("executor_td_update") or {}
                    ).get("td_error"),
                    "policy_learning_safe_bias_active": (
                        (((result_payload or {}).get("planner_policy_learning_summary") or {}).get("policy_state") or {}).get("guardrails") or {}
                    ).get("safe_bias_active"),
                    "phase52_skill_extraction_candidate_count": (
                        ((result_payload or {}).get("skill_extraction_summary") or {}).get("totals") or {}
                    ).get("candidate_skill_count"),
                    "phase52_skill_negative_signal_count": (
                        ((result_payload or {}).get("skill_extraction_summary") or {}).get("totals") or {}
                    ).get("negative_signal_count"),
                    "phase52_skill_admission_active_count": (
                        ((result_payload or {}).get("skill_admission_summary") or {}).get("totals") or {}
                    ).get("active_count"),
                    "phase52_skill_admission_shadow_count": (
                        ((result_payload or {}).get("skill_admission_summary") or {}).get("totals") or {}
                    ).get("shadow_count"),
                    "phase52_skill_retrieval_selected_id": (
                        ((result_payload or {}).get("skill_retrieval_summary") or {}).get("decision") or {}
                    ).get("selected_skill_id"),
                    "phase52_skill_reuse_binding_success": ((result_payload or {}).get("skill_reuse_summary") or {}).get(
                        "binding_success"
                    ),
                    "phase52_skill_composition_valid": ((result_payload or {}).get("skill_composition_summary") or {}).get(
                        "composition_valid"
                    ),
                    "phase52_api_synthesis_applied": ((result_payload or {}).get("api_synthesis_summary") or {}).get(
                        "synthesis_applied"
                    ),
                    "phase52_api_synthesis_contract_status": (
                        ((result_payload or {}).get("api_synthesis_summary") or {}).get("contract_verification_status")
                    ),
                    "phase53_mode": ((result_payload or {}).get("learning_driven_planning_summary") or {}).get("mode"),
                    "phase53_selected_action": (
                        (((result_payload or {}).get("learning_driven_planning_summary") or {}).get("decision") or {}).get(
                            "selected_action"
                        )
                    ),
                    "phase53_policy_applied": (
                        (((result_payload or {}).get("policy_application_summary") or {}).get("decision") or {}).get("applied")
                    ),
                    "phase53_policy_freeze_reason": (
                        (((result_payload or {}).get("policy_application_summary") or {}).get("decision") or {}).get("freeze_reason")
                    ),
                    "phase53_skill_selected": (
                        (((result_payload or {}).get("skill_influence_summary") or {}).get("decision") or {}).get("selected_skill_id")
                    ),
                    "phase53_world_model_influence_used": (
                        (((result_payload or {}).get("world_model_influence_summary") or {}).get("decision") or {}).get("used")
                    ),
                    "phase53_go_no_go": (
                        (((result_payload or {}).get("go_no_go_readiness_summary") or {}).get("decision") or {}).get("go_no_go")
                    ),
                    "phase54_sufficiency_profile": ((result_payload or {}).get("state_sufficiency_summary") or {}).get("profile"),
                    "phase54_sufficiency_verdict": ((((result_payload or {}).get("state_sufficiency_summary") or {}).get("assessment") or {}).get("verdict")),
                    "phase54_sufficiency_score": ((((result_payload or {}).get("state_sufficiency_summary") or {}).get("assessment") or {}).get("sufficiency_score")),
                    "phase54_sufficiency_blockers": ((((result_payload or {}).get("state_sufficiency_summary") or {}).get("assessment") or {}).get("blocking_reasons")),
                    "phase54_guard_action": ((((result_payload or {}).get("state_sufficiency_summary") or {}).get("decision") or {}).get("selected_action")),
                    "phase55_observation_env": ((result_payload or {}).get("observation_fabric_summary") or {}).get("environment_family"),
                    "phase55_observation_bundle_fp": ((result_payload or {}).get("observation_fabric_summary") or {}).get("bundle_fingerprint"),
                    "phase55_observation_channel_count": ((result_payload or {}).get("observation_fabric_summary") or {}).get("channel_count"),
                    "phase55_observation_consistency_score": ((((result_payload or {}).get("observation_fabric_summary") or {}).get("stability") or {}).get("consistency_score")),
                    "phase55_observation_convergence_verdict": ((((result_payload or {}).get("observation_fabric_summary") or {}).get("stability") or {}).get("convergence_verdict")),
                    "phase55_observation_truncated": ((((result_payload or {}).get("observation_fabric_summary") or {}).get("summary_compaction") or {}).get("truncated")),
                    "decision_type": ((result_payload or {}).get("decision_context_summary") or {}).get("decision_type"),
                    "decision_selection_confidence": ((result_payload or {}).get("decision_context_summary") or {}).get("selection_confidence"),
                    "root_cause_failure_type": ((result_payload or {}).get("root_cause_features") or {}).get("failure_type"),
                    "root_cause_stage": ((result_payload or {}).get("root_cause_features") or {}).get("failure_stage"),
                    "root_cause_readiness_state": ((result_payload or {}).get("root_cause_features") or {}).get("readiness_state"),
                    "teacher_trigger_should_trigger": ((result_payload or {}).get("teacher_trigger_summary") or {}).get("should_trigger"),
                    "teacher_trigger_selected_reason": ((result_payload or {}).get("teacher_trigger_summary") or {}).get("selected_trigger_reason"),
                    "teacher_trigger_suppressed_backoff": ((result_payload or {}).get("teacher_trigger_summary") or {}).get("suppressed_by_backoff"),
                    "teacher_trigger_suppressed_run_limit": ((result_payload or {}).get("teacher_trigger_summary") or {}).get("suppressed_by_run_limit"),
                    "teacher_trigger_confidence": ((result_payload or {}).get("teacher_trigger_summary") or {}).get("confidence"),
                    "teacher_trigger_reason": ((result_payload or {}).get("teacher_critique_consumption") or {}).get("trigger_reason"),
                    "teacher_consumed_by_brain": ((result_payload or {}).get("teacher_critique_consumption") or {}).get("consumed_by_brain"),
                    "learning_effect_verdict": ((result_payload or {}).get("learning_effect_record") or {}).get("effect_verdict"),
                    "producer_compliance_score": ((result_payload or {}).get("producer_compliance_summary") or {}).get("compliance_score"),
                    "evidence_bundle_id": ((result_payload or {}).get("evidence_bundle_ref") or {}).get("evidence_bundle_id"),
                },
            )
        except Exception:
            return

    @staticmethod
    def _extract_goal_domains(goal: str) -> list[str]:
        """Extract user-requested domains from goal text for contextual safety checks."""
        return extract_domains(goal)

    async def _evaluate_policies(
        self,
        state: AgentState,
        capability: str,
        parameters: dict[str, Any],
        retry_count: int,
    ) -> Any:  # noqa: ANN401
        from aria.core.brain.controlled_demo import is_controlled_page_title_step  # noqa: PLC0415

        if is_controlled_page_title_step(
            goal=str(state.get("goal") or ""),
            capability=capability,
            parameters=parameters,
        ):
            logger.info(
                "Skipping advisory semantic policy lookup for controlled demo step",
                capability=capability,
                step_id=str(getattr(getattr(state.get("plan"), "current_step", None), "step_id", "")),
            )
            return None

        evaluator = get_policy_evaluator()
        return await evaluator.evaluate(
            capability=capability,
            parameters=parameters,
            context={
                "domain": state["domain"],
                "session_id": state["session_id"],
                "retry_count": retry_count,
                "risk_level": state.get("current_risk_level"),
                "blockers": (state.get("current_observation") or {}).get("blockers"),
                "match_score": (state.get("memory_context") or {}).get("match_score"),
            },
        )

    async def _apply_policy_actions(
        self,
        policy_match: Any,
        state: AgentState,
        plan: Any,
        step: Any,
    ) -> dict | None:
        """Apply policy actions. Return state update if execution should stop."""
        for action in policy_match.actions:
            action_type = action.get("type")
            params = action.get("parameters") or {}

            if action_type in {PolicyActionType.BLOCK.value, PolicyActionType.SKIP.value}:
                step.status = StepStatus.SKIPPED
                step.error = f"Blocked by policy: {policy_match.reason}"
                plan.current_step_index += 1
                return {
                    "plan": plan,
                    "last_result": {"blocked_by_policy": policy_match.policy_id},
                    "last_update": datetime.now(UTC),
                }

            if action_type == PolicyActionType.REQUIRE_HUMAN.value:
                action_desc = step.action or step.capability
                return {
                    "task_status": TaskStatus.WAITING_HUMAN,
                    "human_interventions": state.get("human_interventions", 0) + 1,
                    "hitl_request": HITLRequest(
                        request_id=str(uuid4()),
                        reason="policy_requires_human",
                        context={
                            "policy_id": policy_match.policy_id,
                            "policy_reason": policy_match.reason,
                            "capability": step.capability,
                            "parameters": step.parameters,
                            "message": action.get("message"),
                        },
                        timeout_seconds=params.get("timeout_seconds", 300),
                        user_explanation=action.get("message") or "A policy requires human approval for this action.",
                        action_summary=action_desc,
                        risk_description=policy_match.reason or "Policy requires review.",
                        if_approved="The agent will proceed with the action.",
                        if_rejected="The action will be skipped or blocked.",
                    ),
                    "last_update": datetime.now(UTC),
                }

            if action_type == PolicyActionType.PREFER_SKILL.value:
                step.parameters = {**step.parameters, **params}
                continue

            if action_type == PolicyActionType.INCREASE_TIMEOUT.value:
                timeout_ms = params.get("timeout_ms")
                try:
                    parsed_timeout_ms = int(timeout_ms)
                except (TypeError, ValueError):
                    parsed_timeout_ms = 0
                if parsed_timeout_ms > 0:
                    current_cfg = self._core.coerce_execution_config(step.execution_config) or ExecutionConfig()
                    current_cfg.timeout_ms = parsed_timeout_ms
                    step.execution_config = current_cfg
                continue

            if action_type == PolicyActionType.SET_FLAG.value:
                flag = params.get("flag")
                value = params.get("value")
                if flag:
                    ctx = dict(state.get("memory_context") or {})
                    flags = dict(ctx.get("flags") or {})
                    flags[flag] = value
                    ctx["flags"] = flags
                    # Note: this will be merged on next return; store temporarily
                    state["memory_context"] = ctx
                continue

            if action_type == PolicyActionType.LOG_WARNING.value:
                logger.warning(
                    "Policy warning",
                    policy_id=policy_match.policy_id,
                    message=action.get("message"),
                )
                continue

        return None
