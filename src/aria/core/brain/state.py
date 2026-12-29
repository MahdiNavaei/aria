"""Agent state definitions for ARIA Brain."""

from __future__ import annotations

from collections.abc import Sequence  # noqa: TC003
from datetime import UTC, datetime
from enum import Enum
from typing import Annotated, Any, TypedDict, cast
from uuid import uuid4

from langgraph.graph import add_messages
from pydantic import BaseModel, Field

from aria.core.schemas.execution import (
    ActionSequenceScore,
    DecisionContextSummary,
    DriftReport,
    EvidenceBundleRef,
    ExecutionConfig,
    LearningEffectRecord,
    ProducerComplianceSummary,
    RootCauseFeatures,
    StateDiffReport,
    TeacherTriggerSummary,
    TeacherCritiqueConsumptionRecord,
    UnifiedFailureType,
    WorldModelSummary,
)


class TaskStatus(str, Enum):
    """Task execution status."""

    PENDING = "pending"
    PLANNING = "planning"
    EXECUTING = "executing"
    WAITING_HUMAN = "waiting_human"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class StepStatus(str, Enum):
    """Step execution status."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class TaskClass(str, Enum):
    """High-level class of user request understood by Brain."""

    WEB = "web"
    CODING = "coding"
    WINDOWS = "windows"
    HYBRID = "hybrid"
    GENERIC = "generic"


class TodoStatus(str, Enum):
    """Status for Brain-maintained todo items."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class Step(BaseModel):
    """Single step in an execution plan."""

    step_id: str
    action: str
    capability: str
    parameters: dict[str, Any]
    priority: int = 0
    status: StepStatus = StepStatus.PENDING
    result: dict[str, Any] | None = None
    error: str | None = None
    requires_human: bool = False
    execution_config: ExecutionConfig | None = None
    retries: int = 0
    max_retries: int = 5


class ExecutionRecord(BaseModel):
    """Record of a single step execution."""

    step_id: str
    capability: str
    parameters: dict[str, Any]
    started_at: datetime
    completed_at: datetime | None = None
    success: bool | None = None
    result: dict[str, Any] | None = None
    error: str | None = None
    retry_count: int = 0
    duration_ms: int | None = None

    safety_decision: str | None = None
    risk_level: str | None = None
    screenshot_ref: str | None = None
    observation_ref: str | None = None
    unified_failure_type: UnifiedFailureType | None = None
    drift_report: DriftReport | None = None
    state_diff_report: StateDiffReport | None = None
    predicted_trajectory_scores: list[ActionSequenceScore] = Field(default_factory=list)
    world_model_delta_summary: WorldModelSummary | None = None
    adaptive_decision_summary: dict[str, Any] | None = None
    hierarchical_planning_summary: dict[str, Any] | None = None
    simulation_divergence_summary: dict[str, Any] | None = None
    multi_view_prediction_summary: dict[str, Any] | None = None
    cross_view_score_summary: dict[str, Any] | None = None
    planner_policy_learning_summary: dict[str, Any] | None = None
    skill_extraction_summary: dict[str, Any] | None = None
    skill_admission_summary: dict[str, Any] | None = None
    skill_retrieval_summary: dict[str, Any] | None = None
    skill_reuse_summary: dict[str, Any] | None = None
    skill_composition_summary: dict[str, Any] | None = None
    api_synthesis_summary: dict[str, Any] | None = None
    learning_signal_fusion_summary: dict[str, Any] | None = None
    learning_driven_planning_summary: dict[str, Any] | None = None
    policy_application_summary: dict[str, Any] | None = None
    skill_influence_summary: dict[str, Any] | None = None
    world_model_influence_summary: dict[str, Any] | None = None
    go_no_go_readiness_summary: dict[str, Any] | None = None
    state_sufficiency_summary: dict[str, Any] | None = None
    observation_fabric_summary: dict[str, Any] | None = None
    evidence_bundle_ref: EvidenceBundleRef | None = None
    decision_context_summary: DecisionContextSummary | None = None
    root_cause_features: RootCauseFeatures | None = None
    teacher_trigger_summary: TeacherTriggerSummary | None = None
    teacher_critique_consumption: TeacherCritiqueConsumptionRecord | None = None
    learning_effect_record: LearningEffectRecord | None = None
    producer_compliance_summary: ProducerComplianceSummary | None = None

    def mark_completed(
        self,
        success: bool,
        result: dict[str, Any] | None = None,
        error: str | None = None,
    ) -> None:
        """Mark this execution as completed."""
        self.completed_at = datetime.now(UTC)
        self.success = success
        self.result = result
        self.error = error

        if self.started_at and self.completed_at:
            self.duration_ms = int(
                (self.completed_at - self.started_at).total_seconds() * 1000,
            )


class Plan(BaseModel):
    """Execution plan with ordered steps."""

    plan_id: str
    goal: str
    steps: list[Step]
    current_step_index: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @property
    def current_step(self) -> Step | None:
        """Get current step in plan."""
        if 0 <= self.current_step_index < len(self.steps):
            return self.steps[self.current_step_index]
        return None

    @property
    def is_complete(self) -> bool:
        """Check if all steps are completed or skipped."""
        return all(
            step.status in {StepStatus.COMPLETED, StepStatus.SKIPPED}
            for step in self.steps
        )

    @property
    def has_failed(self) -> bool:
        """Check if any step has failed permanently."""
        return any(
            step.status == StepStatus.FAILED and step.retries >= step.max_retries
            for step in self.steps
        )


class HITLRequest(BaseModel):
    """Request for human intervention."""

    request_id: str
    reason: str
    context: dict[str, Any]
    options: list[str] | None = None
    timeout_seconds: int = 300
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    # User-facing explanation fields for HITL UI
    user_explanation: str | None = None
    action_summary: str | None = None
    risk_description: str | None = None
    if_approved: str | None = None
    if_rejected: str | None = None


class TodoItem(BaseModel):
    """A Brain-managed todo item derived from user goal and plan."""

    todo_id: str
    title: str
    source_step_id: str | None = None
    capability: str | None = None
    status: TodoStatus = TodoStatus.PENDING
    attempts: int = 0
    notes: list[str] = Field(default_factory=list)
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ResumeDirective(TypedDict, total=False):
    """Deterministic resume instruction emitted by HITL node.

    This directive is single-step scoped and allows graph routing to resume
    executor directly after human approval without re-entering reasoner.
    """

    target: str
    step_id: str
    capability: str
    issued_at: str
    nonce: str


class AgentState(TypedDict):
    """Main state for ARIA Brain."""

    session_id: str
    user_id: str
    domain: str
    trace_id: str
    user_preferences: dict[str, Any]
    automation_mode: bool

    goal: str
    task_status: TaskStatus
    task_class: TaskClass

    plan: Plan | None
    plan_attempts: int
    max_plan_attempts: int
    todo_list: list[TodoItem]
    todo_revision: int
    todo_items_replanned: int

    current_observation: dict[str, Any] | None
    observations_history: Annotated[Sequence[dict[str, Any]], add_messages]
    execution_history: list[ExecutionRecord]

    memory_context: dict[str, Any] | None

    hitl_request: HITLRequest | None
    hitl_response: dict[str, Any] | None
    resume_directive: ResumeDirective | None
    consumed_hitl_approval_nonces: list[str]
    reasoner_no_progress_fingerprint: str | None
    reasoner_no_progress_replan_count: int
    reasoner_recovery_attempt: int

    last_action: dict[str, Any] | None
    last_result: dict[str, Any] | None

    error: str | None
    retry_count: int

    # ReAct reasoning trace
    reasoning_trace: str | None

    # Run-level artifact paths (all JSON-serializable strings).
    run_output_dir: str | None
    learning_events_path: str | None
    partial_results_jsonl_path: str | None
    excel_absolute_path: str | None
    excel_sha256: str | None
    expected_artifacts: list[str]
    infra_health_status: dict[str, Any] | None

    error_code: str | None
    error_details: dict[str, Any] | None

    start_time: datetime
    last_update: datetime

    total_steps_executed: int
    successful_steps: int
    failed_steps: int
    human_interventions: int
    llm_call_count: int
    llm_tokens_used: int

    # Attempt tracking for learning application verification.
    # - current_attempt_execution_start: index into execution_history for the current plan attempt.
    # - attempt_summaries: list of lightweight, JSON-serializable attempt summaries.
    current_attempt_execution_start: int
    attempt_summaries: list[dict[str, Any]]


def create_initial_state(
    session_id: str,
    user_id: str,
    goal: str,
    domain: str,
    user_preferences: dict[str, Any] | None = None,
    automation_mode: bool = False,
) -> AgentState:
    """Create initial state for a new task."""
    now = datetime.now(UTC)
    return AgentState(
        session_id=session_id,
        user_id=user_id,
        domain=domain,
        trace_id=str(uuid4()),
        user_preferences=dict(user_preferences or {}),
        automation_mode=bool(automation_mode),
        goal=goal,
        task_status=TaskStatus.PENDING,
        task_class=TaskClass.GENERIC,
        plan=None,
        plan_attempts=0,
        max_plan_attempts=5,
        todo_list=[],
        todo_revision=0,
        todo_items_replanned=0,
        current_observation=None,
        observations_history=[],
        execution_history=[],
        memory_context=None,
        hitl_request=None,
        hitl_response=None,
        resume_directive=None,
        consumed_hitl_approval_nonces=[],
        reasoner_no_progress_fingerprint=None,
        reasoner_no_progress_replan_count=0,
        reasoner_recovery_attempt=0,
        last_action=None,
        last_result=None,
        error=None,
        retry_count=0,
        reasoning_trace=None,
        run_output_dir=None,
        learning_events_path=None,
        partial_results_jsonl_path=None,
        excel_absolute_path=None,
        excel_sha256=None,
        expected_artifacts=[],
        infra_health_status=None,
        error_code=None,
        error_details=None,
        start_time=now,
        last_update=now,
        total_steps_executed=0,
        successful_steps=0,
        failed_steps=0,
        human_interventions=0,
        llm_call_count=0,
        llm_tokens_used=0,
        current_attempt_execution_start=0,
        attempt_summaries=[],
    )


def record_execution(
    state: AgentState,
    step_id: str,
    capability: str,
    parameters: dict[str, Any],
) -> ExecutionRecord:
    """Create and add execution record to state."""
    record = ExecutionRecord(
        step_id=step_id,
        capability=capability,
        parameters=parameters,
        started_at=datetime.now(UTC),
    )
    state["execution_history"].append(record)
    state["total_steps_executed"] += 1
    return record


def _message_to_dict(obj: Any) -> dict[str, Any]:
    """Convert LangChain/LangGraph message to JSON-safe dict."""
    if hasattr(obj, "model_dump"):
        return obj.model_dump(mode="json")
    if hasattr(obj, "dict"):
        return obj.dict()
    if isinstance(obj, dict):
        return dict(obj)
    return {"content": str(obj), "type": type(obj).__name__}


def serialize_state(state: AgentState) -> dict[str, Any]:
    """Serialize agent state to a JSON-friendly dict."""
    data: dict[str, Any] = dict(state)
    plan = data.get("plan")
    if isinstance(plan, Plan):
        data["plan"] = plan.model_dump(mode="json")

    hitl = data.get("hitl_request")
    if isinstance(hitl, HITLRequest):
        data["hitl_request"] = hitl.model_dump(mode="json")

    todos = data.get("todo_list")
    if isinstance(todos, list):
        data["todo_list"] = [
            item.model_dump(mode="json") if isinstance(item, TodoItem) else item
            for item in todos
        ]

    task_class = data.get("task_class")
    if isinstance(task_class, TaskClass):
        data["task_class"] = task_class.value

    for key in ("start_time", "last_update"):
        value = data.get(key)
        if isinstance(value, datetime):
            data[key] = value.isoformat()

    history = data.get("execution_history")
    if history:
        data["execution_history"] = [
            record.model_dump(mode="json") if isinstance(record, ExecutionRecord) else record
            for record in history
        ]

    obs = data.get("observations_history")
    if obs:
        data["observations_history"] = [
            _message_to_dict(m) if not isinstance(m, dict) else m for m in obs
        ]

    return data


def deserialize_state(data: dict[str, Any]) -> AgentState:
    """Deserialize state dictionary into AgentState."""
    payload = dict(data)
    plan_data = payload.get("plan")
    if isinstance(plan_data, dict):
        payload["plan"] = Plan.model_validate(plan_data)

    hitl_data = payload.get("hitl_request")
    if isinstance(hitl_data, dict):
        payload["hitl_request"] = HITLRequest.model_validate(hitl_data)

    todos = payload.get("todo_list")
    if isinstance(todos, list):
        payload["todo_list"] = [
            TodoItem.model_validate(item) if isinstance(item, dict) else item
            for item in todos
        ]

    task_class = payload.get("task_class")
    if isinstance(task_class, str):
        try:
            payload["task_class"] = TaskClass(task_class)
        except ValueError:
            payload["task_class"] = TaskClass.GENERIC

    for key in ("start_time", "last_update"):
        value = payload.get(key)
        if isinstance(value, str):
            payload[key] = datetime.fromisoformat(value)

    history = payload.get("execution_history")
    if isinstance(history, list):
        payload["execution_history"] = [
            ExecutionRecord.model_validate(item) if isinstance(item, dict) else item
            for item in history
        ]

    return cast("AgentState", payload)
