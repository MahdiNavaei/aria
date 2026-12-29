"""Coordination guardrails for Brain runtime."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any, cast

from aria.core.brain.state import AgentState, TaskStatus


class DecisionPriority(str, Enum):
    """Deterministic priority levels for conflict resolution."""

    SAFETY = "safety"
    USER_INTENT = "user_intent"
    COST = "cost"
    SPEED = "speed"


_PRIORITY_ORDER: dict[DecisionPriority, int] = {
    DecisionPriority.SAFETY: 0,
    DecisionPriority.USER_INTENT: 1,
    DecisionPriority.COST: 2,
    DecisionPriority.SPEED: 3,
}


@dataclass(slots=True)
class ActionProposal:
    """One action proposal from a planner/router/safety component."""

    source: str
    capability: str
    parameters: dict[str, Any]
    priority: DecisionPriority = DecisionPriority.USER_INTENT
    confidence: float = 0.5
    metadata: dict[str, Any] = field(default_factory=dict)

    def signature(self) -> str:
        """Stable signature used for conflict checks."""
        params = self.parameters if isinstance(self.parameters, dict) else {}
        return f"{self.capability}::{json.dumps(params, ensure_ascii=False, sort_keys=True, default=str)}"


@dataclass(slots=True)
class FinalDecision:
    """Final action selected by the decider."""

    allowed: bool
    capability: str
    parameters: dict[str, Any]
    selected_source: str
    rationale: str
    conflicts: list[dict[str, Any]] = field(default_factory=list)
    rejected: list[dict[str, Any]] = field(default_factory=list)

    def to_log_dict(self) -> dict[str, Any]:
        return {
            "allowed": self.allowed,
            "capability": self.capability,
            "selected_source": self.selected_source,
            "rationale": self.rationale,
            "conflicts": self.conflicts,
            "rejected": self.rejected,
        }


class FinalDecider:
    """Single source of truth for final action decisions."""

    def __init__(self, *, supported_capabilities: set[str] | None = None) -> None:
        self._supported_capabilities = set(supported_capabilities or set())

    def decide(self, proposals: list[ActionProposal]) -> FinalDecision:
        """Choose one final proposal using deterministic priority policy."""
        if not proposals:
            return FinalDecision(
                allowed=False,
                capability="",
                parameters={},
                selected_source="none",
                rationale="No proposals provided to FinalDecider",
            )

        accepted: list[ActionProposal] = []
        rejected: list[dict[str, Any]] = []
        by_signature: dict[str, list[ActionProposal]] = {}

        for proposal in proposals:
            capability = str(proposal.capability or "").strip()
            params = proposal.parameters if isinstance(proposal.parameters, dict) else {}
            normalized = ActionProposal(
                source=str(proposal.source or "unknown"),
                capability=capability,
                parameters=params,
                priority=proposal.priority,
                confidence=float(proposal.confidence),
                metadata=dict(proposal.metadata or {}),
            )
            if not capability:
                rejected.append({"source": normalized.source, "reason": "missing_capability"})
                continue
            if self._supported_capabilities and capability not in self._supported_capabilities:
                rejected.append(
                    {
                        "source": normalized.source,
                        "capability": capability,
                        "reason": "unsupported_capability",
                    },
                )
                continue
            accepted.append(normalized)
            by_signature.setdefault(normalized.signature(), []).append(normalized)

        conflicts: list[dict[str, Any]] = []
        if len(by_signature) > 1:
            for signature, items in by_signature.items():
                conflicts.append(
                    {
                        "signature": signature,
                        "sources": [item.source for item in items],
                    },
                )

        if not accepted:
            return FinalDecision(
                allowed=False,
                capability="",
                parameters={},
                selected_source="none",
                rationale="All proposals rejected by FinalDecider validation",
                conflicts=conflicts,
                rejected=rejected,
            )

        accepted.sort(
            key=lambda item: (
                _PRIORITY_ORDER.get(item.priority, 99),
                -item.confidence,
                item.source,
                item.capability,
            ),
        )
        chosen = accepted[0]
        rationale = (
            "Selected by deterministic policy "
            "(Safety > User Intent > Cost > Speed)"
        )
        if conflicts:
            rationale += f"; resolved {len(conflicts)} conflict set(s)"

        return FinalDecision(
            allowed=True,
            capability=chosen.capability,
            parameters=chosen.parameters,
            selected_source=chosen.source,
            rationale=rationale,
            conflicts=conflicts,
            rejected=rejected,
        )


@dataclass(slots=True)
class LoopBudget:
    """Runtime budgets to prevent orchestration loops."""

    max_graph_iterations: int = 80
    max_planner_iterations: int = 8
    max_tool_calls_per_run: int = 40
    max_self_reflections: int = 20
    max_wall_clock_seconds: int = 1800
    max_repeated_tool_signature: int = 8
    max_repeated_state_signature: int = 8
    max_llm_calls: int = 40
    max_total_tokens: int = 20_000

    @classmethod
    def from_state(cls, state: AgentState) -> LoopBudget:
        prefs = dict(state.get("user_preferences") or {})
        return cls(
            max_graph_iterations=int(prefs.get("max_graph_iterations", 80)),
            max_planner_iterations=int(prefs.get("max_planner_iterations", 8)),
            max_tool_calls_per_run=int(prefs.get("max_tool_calls_per_run", 40)),
            max_self_reflections=int(prefs.get("max_self_reflections", 20)),
            max_wall_clock_seconds=int(prefs.get("max_wall_clock_seconds", 1800)),
            max_repeated_tool_signature=int(prefs.get("max_repeated_tool_signature", 8)),
            max_repeated_state_signature=int(prefs.get("max_repeated_state_signature", 8)),
            max_llm_calls=int(prefs.get("max_llm_calls", 40)),
            max_total_tokens=int(prefs.get("max_total_tokens", 20_000)),
        )


class LoopGuard:
    """Tracks state evolution and enforces loop/budget hard stops."""

    def __init__(self, budget: LoopBudget) -> None:
        self._budget = budget
        self._started = time.monotonic()
        self._graph_iterations = 0
        self._self_reflections = 0
        self._last_reasoning: str | None = None
        self._last_reflection_progress_marker: tuple[int, int, int] | None = None
        self._last_state_signature: str | None = None
        self._repeated_state = 0
        self._last_tool_signature: str | None = None
        self._repeated_tool = 0
        self._last_tool_history_size = 0

    def observe(self, state: AgentState) -> dict[str, Any] | None:
        """Observe one graph state; return violation details when exceeded."""
        self._graph_iterations += 1

        status = state.get("task_status")
        if status in {TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED}:
            return None

        planner_iterations = int(state.get("plan_attempts", 0))
        tool_calls = len(state.get("execution_history", []))
        plan = state.get("plan")
        current_step_index = int(getattr(plan, "current_step_index", -1) if plan is not None else -1)
        steps_executed = int(state.get("total_steps_executed", 0) or 0)
        llm_calls = int(state.get("llm_call_count", 0) or 0)
        total_tokens = int(state.get("llm_tokens_used", 0) or 0)
        elapsed = int(max(0.0, time.monotonic() - self._started))

        reasoning = str(state.get("reasoning_trace") or "").strip()
        reflection_progress_marker = (tool_calls, steps_executed, current_step_index)
        if reasoning and reasoning != self._last_reasoning:
            if reflection_progress_marker != self._last_reflection_progress_marker:
                self._self_reflections = 1
            else:
                self._self_reflections += 1
            self._last_reasoning = reasoning
            self._last_reflection_progress_marker = reflection_progress_marker

        state_signature = self._state_signature(state)
        if state_signature == self._last_state_signature:
            self._repeated_state += 1
        else:
            self._last_state_signature = state_signature
            self._repeated_state = 1

        # Only update repeated-tool detection when a new execution record is added.
        # Without this guard, observe cycles can falsely increment repeats while no
        # new tool call happened and the latest history item is unchanged.
        if tool_calls > self._last_tool_history_size:
            tool_signature = self._latest_tool_signature(state)
            if tool_signature:
                if tool_signature == self._last_tool_signature:
                    self._repeated_tool += 1
                else:
                    self._last_tool_signature = tool_signature
                    self._repeated_tool = 1
            self._last_tool_history_size = tool_calls
        elif tool_calls < self._last_tool_history_size:
            # History can be compacted/reset between attempts; re-baseline counters.
            self._last_tool_history_size = tool_calls
            self._last_tool_signature = self._latest_tool_signature(state)
            self._repeated_tool = 1 if self._last_tool_signature else 0

        if self._graph_iterations > self._budget.max_graph_iterations:
            return self._budget_error(
                "max_graph_iterations",
                self._graph_iterations,
                self._budget.max_graph_iterations,
            )
        if planner_iterations > self._budget.max_planner_iterations:
            return self._budget_error(
                "max_planner_iterations",
                planner_iterations,
                self._budget.max_planner_iterations,
            )
        if tool_calls > self._budget.max_tool_calls_per_run:
            return self._budget_error(
                "max_tool_calls_per_run",
                tool_calls,
                self._budget.max_tool_calls_per_run,
            )
        if self._self_reflections > self._budget.max_self_reflections:
            return self._budget_error(
                "max_self_reflections",
                self._self_reflections,
                self._budget.max_self_reflections,
            )
        if elapsed > self._budget.max_wall_clock_seconds:
            return self._budget_error(
                "max_wall_clock_seconds",
                elapsed,
                self._budget.max_wall_clock_seconds,
            )
        if llm_calls > self._budget.max_llm_calls:
            return self._budget_error("max_llm_calls", llm_calls, self._budget.max_llm_calls)
        if total_tokens > self._budget.max_total_tokens:
            return self._budget_error(
                "max_total_tokens",
                total_tokens,
                self._budget.max_total_tokens,
            )

        if self._repeated_tool >= self._budget.max_repeated_tool_signature:
            return {
                "code": "loop_detected",
                "message": "Repeated identical tool call signature detected",
                "details": {
                    "repeated_tool_signature": self._last_tool_signature,
                    "repeat_count": self._repeated_tool,
                    "suggestion": "Needs human input or additional constraints.",
                },
            }
        if self._repeated_state >= self._budget.max_repeated_state_signature:
            return {
                "code": "loop_detected",
                "message": "Repeated identical brain state signature detected",
                "details": {
                    "repeated_state_signature": self._last_state_signature,
                    "repeat_count": self._repeated_state,
                    "suggestion": "Needs human input or clearer goal.",
                },
            }
        return None

    @staticmethod
    def _state_signature(state: AgentState) -> str:
        plan = state.get("plan")
        current_idx = getattr(plan, "current_step_index", -1) if plan is not None else -1
        current_step = getattr(plan, "current_step", None) if plan is not None else None
        capability = getattr(current_step, "capability", "") if current_step is not None else ""
        params = getattr(current_step, "parameters", {}) if current_step is not None else {}
        payload = {
            "status": str(state.get("task_status") or ""),
            "plan_index": current_idx,
            "capability": str(capability or ""),
            "parameters": params if isinstance(params, dict) else {},
            "error": str(state.get("error") or ""),
            # Progress counters prevent false loop positives during retries/replans.
            "retry_count": int(state.get("retry_count", 0) or 0),
            "plan_attempts": int(state.get("plan_attempts", 0) or 0),
            "total_steps_executed": int(state.get("total_steps_executed", 0) or 0),
            "todo_revision": int(state.get("todo_revision", 0) or 0),
        }
        return json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str)

    @staticmethod
    def _latest_tool_signature(state: AgentState) -> str | None:
        history = state.get("execution_history", [])
        if not history:
            return None
        last = history[-1]
        capability = str(getattr(last, "capability", "") or "")
        params = getattr(last, "parameters", {}) or {}
        return json.dumps(
            {"capability": capability, "parameters": params},
            ensure_ascii=False,
            sort_keys=True,
            default=str,
        )

    @staticmethod
    def _budget_error(name: str, actual: int, limit: int) -> dict[str, Any]:
        return {
            "code": "budget_exhausted",
            "message": f"Run exceeded {name}",
            "details": {
                "budget": name,
                "actual": actual,
                "limit": limit,
                "suggestion": "Reduce task scope or provide more specific constraints.",
            },
        }


def apply_guardrail_failure(state: AgentState, violation: dict[str, Any]) -> AgentState:
    """Convert guardrail violation into terminal FAILED state."""
    failed = dict(state)
    failed["task_status"] = TaskStatus.FAILED
    failed["error"] = str(violation.get("message") or violation.get("code") or "guardrail_failure")
    failed["error_code"] = str(violation.get("code") or "guardrail_failure")
    failed["error_details"] = dict(violation.get("details") or {})
    failed["last_update"] = datetime.now(UTC)
    return cast("AgentState", failed)
