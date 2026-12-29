"""Cost-controlled evaluation ladder for teacher/judge orchestration."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from aria.teacher.judge import JudgeDecision, TogetherJudgeClient


@dataclass(slots=True)
class LadderContext:
    """Signals that decide which evaluation stages should run."""

    severity: str = "low"
    repeated_failures: int = 0
    high_impact_action: bool = False
    apply_policy_patch: bool = False
    commit_learning: bool = False


@dataclass(slots=True)
class LadderResult:
    """Execution result of the ladder policy."""

    stages_executed: list[str] = field(default_factory=list)
    judge_decision: JudgeDecision | None = None


class EvaluationLadderPolicy:
    """Selects a minimal-cost evaluation stack with explicit judge gates."""

    def select_stages(self, context: LadderContext) -> list[str]:
        stages = ["local_self_check"]
        severity = str(context.severity or "low").lower()

        if context.repeated_failures > 0 or severity in {"med", "high"}:
            stages.append("teacher_lite")
        if context.high_impact_action or context.repeated_failures >= 2 or severity == "high":
            stages.append("teacher_heavy")
        if self.should_call_judge(context):
            stages.append("judge")
        return stages

    @staticmethod
    def should_call_judge(context: LadderContext) -> bool:
        return bool(
            context.apply_policy_patch
            or context.commit_learning
            or context.high_impact_action
        )

    async def execute(
        self,
        context: LadderContext,
        *,
        judge_client: TogetherJudgeClient,
        judge_payload: dict[str, Any],
    ) -> LadderResult:
        """Execute ladder and call judge only when gate conditions are met."""
        stages = self.select_stages(context)
        result = LadderResult(stages_executed=stages)
        if "judge" in stages:
            result.judge_decision = await judge_client.evaluate(judge_payload)
        return result

