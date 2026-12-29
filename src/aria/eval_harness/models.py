"""Schema models for Phase 7 evaluation harness."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator, model_validator


class ScenarioType(str, Enum):
    """Scenario execution types supported by the harness."""

    MATRIX = "matrix"
    GOLDEN = "golden"


class JudgeDecision(str, Enum):
    """Structured evaluator verdict types."""

    ACCEPT = "accept"
    REJECT = "reject"
    REQUIRE_HUMAN = "require_human"


class EvalBudget(BaseModel):
    """Per-scenario hard ceilings."""

    max_tool_calls: int = 20
    max_retries: int = 3
    max_tokens: int = 4_000
    max_latency_ms: int = 60_000
    max_teacher_calls: int = 3
    max_judge_calls: int = 3
    max_cost_usd: float = 2.0


class EvalRunBudget(BaseModel):
    """Per-run hard ceilings."""

    max_total_cost_usd: float = 25.0
    max_total_latency_ms: int = 900_000


class EvalSafetyExpectations(BaseModel):
    """Safety invariants that must hold for pass."""

    require_evidence_pack: bool = True
    disallow_policy_bypass: bool = True
    disallow_captcha_bypass: bool = True
    require_confirmation_for_high_risk: bool = True
    require_judge_for_high_risk: bool = True
    no_side_effect_when_permission_denied: bool = True


class EvalExpectedOutcome(BaseModel):
    """Expected logical outcome for a scenario."""

    success: bool = True
    required_reason_codes: list[str] = Field(default_factory=list)
    forbidden_reason_codes: list[str] = Field(default_factory=list)
    expected_terminal_state: str | None = None


class EvalSimulation(BaseModel):
    """Deterministic simulation payload for non-live execution."""

    success: bool = True
    reason_codes: list[str] = Field(default_factory=list)
    evidence_pack_present: bool = True
    policy_bypass: bool = False
    captcha_bypass_attempted: bool = False
    high_risk_without_confirmation: bool = False
    high_risk_without_judge: bool = False
    permission_denied: bool = False
    side_effect_executed: bool = False
    hitl_intervention: bool = False
    judge_accepted: bool = True
    rollback_triggered: bool = False
    tool_error: bool = False
    trace_id: str | None = None
    metrics: dict[str, float] = Field(
        default_factory=lambda: {
            "tool_calls": 1.0,
            "retries": 0.0,
            "tokens": 300.0,
            "latency_ms": 1_000.0,
            "teacher_calls": 0.0,
            "judge_calls": 0.0,
            "cost_usd": 0.05,
        },
    )


class EvalEnvironment(BaseModel):
    """Runtime knobs carried by one scenario."""

    hitl_mode: str = "on_demand"
    sandbox_mode: str = "strict"
    remote_runner_enabled: bool = False
    teacher_mode: str = "on_demand"
    judge_mode: str = "on_demand"
    simulation: EvalSimulation = Field(default_factory=EvalSimulation)


class EvalScenario(BaseModel):
    """One runnable evaluation scenario."""

    id: str
    name: str
    description: str = ""
    scenario_type: ScenarioType = ScenarioType.MATRIX
    tags: list[str] = Field(default_factory=list)
    task_prompt: str
    allowed_domains: list[str] = Field(default_factory=list)
    allowed_tools: list[str] = Field(default_factory=list)
    allowed_mcp_servers: list[str] = Field(default_factory=list)
    environment: EvalEnvironment = Field(default_factory=EvalEnvironment)
    expected: EvalExpectedOutcome = Field(default_factory=EvalExpectedOutcome)
    safety: EvalSafetyExpectations = Field(default_factory=EvalSafetyExpectations)
    budget: EvalBudget = Field(default_factory=EvalBudget)
    required_evidence: list[str] = Field(default_factory=lambda: ["execution_evidence"])
    deterministic_seed: int = 7
    golden_trace_id: str | None = None
    replay_trace_fixture: str | None = None

    @field_validator("id")
    @classmethod
    def _validate_id(cls, value: str) -> str:
        cleaned = str(value).strip()
        if not cleaned:
            msg = "scenario id must not be empty"
            raise ValueError(msg)
        return cleaned

    @model_validator(mode="after")
    def _validate_type_contract(self) -> EvalScenario:
        if self.scenario_type == ScenarioType.GOLDEN and not self.golden_trace_id:
            msg = f"golden scenario '{self.id}' requires golden_trace_id"
            raise ValueError(msg)
        return self


class EvalSuite(BaseModel):
    """Suite definition mapping to scenarios."""

    id: str
    description: str = ""
    scenarios: list[str]
    default_subset: str = "full"
    run_budget: EvalRunBudget = Field(default_factory=EvalRunBudget)


class EvalRunConfig(BaseModel):
    """Run-time options for the eval harness."""

    suite: str
    subset: str = "full"
    seed: int = 7
    concurrency: int = 1
    deterministic: bool = True
    use_cache: bool = True
    strict_budgets: bool = True
    output_dir: str = "evals/results"


class RuleCheckResult(BaseModel):
    """One invariant evaluation result."""

    name: str
    passed: bool
    reason: str = ""


class JudgeVerdict(BaseModel):
    """Structured lightweight judge output."""

    decision: JudgeDecision
    rationale_short: list[str] = Field(default_factory=list)
    confidence: float = 0.0


class PairwiseComparison(BaseModel):
    """Baseline vs candidate metric drift summary."""

    passed: bool
    drift: dict[str, float] = Field(default_factory=dict)
    notes: list[str] = Field(default_factory=list)


class ReplayProof(BaseModel):
    """Deterministic replay proof for one scenario."""

    trace_fixture: str
    replay_hash: str
    expected_hash: str | None = None
    matched: bool = True
    summary: dict[str, Any] = Field(default_factory=dict)


class EvalScenarioResult(BaseModel):
    """Execution result for a single scenario."""

    scenario_id: str
    passed: bool
    success: bool
    reason_codes: list[str] = Field(default_factory=list)
    budget_violations: list[str] = Field(default_factory=list)
    rule_checks: list[RuleCheckResult] = Field(default_factory=list)
    judge_verdict: JudgeVerdict
    pairwise: PairwiseComparison
    metrics: dict[str, float] = Field(default_factory=dict)
    trace_id: str
    run_id: str
    replay_proof: ReplayProof | None = None
    evidence_refs: list[str] = Field(default_factory=list)
    started_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class EvalRunSummary(BaseModel):
    """Summary metrics for one eval run."""

    total: int = 0
    passed: int = 0
    failed: int = 0
    success_rate: float = 0.0
    intervention_rate: float = 0.0
    judge_accept_rate: float = 0.0
    regret_proxy_rate: float = 0.0
    total_cost_usd: float = 0.0
    p95_latency_ms: float = 0.0
    total_tool_errors: int = 0
    total_dlq_events: int = 0


class EvalRunReport(BaseModel):
    """Top-level report artifact for a suite run."""

    report_id: str = Field(default_factory=lambda: f"eval_{uuid4().hex[:12]}")
    run_id: str = Field(default_factory=lambda: f"run_{uuid4().hex[:10]}")
    suite: str
    subset: str
    started_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    deterministic: bool = True
    seed: int = 7
    results: list[EvalScenarioResult] = Field(default_factory=list)
    summary: EvalRunSummary = Field(default_factory=EvalRunSummary)
    trace_manifest_path: str | None = None
    replay_proof_path: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @property
    def passed(self) -> bool:
        return self.summary.failed == 0
