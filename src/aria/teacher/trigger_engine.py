"""Deterministic trigger engine for teacher requests."""

from __future__ import annotations

from dataclasses import dataclass, field


class TeacherRequestType(str):
    """Teacher request classes."""

    CLARIFICATION_NEEDED = "clarification_needed"
    SAFE_ALTERNATIVE = "safe_alternative"
    TOOL_RECOVERY = "tool_recovery"
    POLICY_CHECK = "policy_check"
    HIGH_IMPACT_REVIEW = "high_impact_review"


@dataclass(slots=True)
class RunTraceSnapshot:
    """Compact run telemetry used for trigger evaluation."""

    planner_confidence: float = 1.0
    consecutive_tool_failures: int = 0
    timeout_count: int = 0
    captcha_count: int = 0
    permission_denied_count: int = 0
    replans_without_progress: int = 0
    contradiction_detected: bool = False
    high_impact_action_pending: bool = False
    steps_used: int = 0
    steps_budget: int = 1
    wall_seconds_used: int = 0
    wall_seconds_budget: int = 1


@dataclass(slots=True)
class TriggerDecision:
    """Trigger decision output."""

    fired: bool
    request_type: str | None = None
    reasons: list[str] = field(default_factory=list)


class TeacherTriggerEngine:
    """Evaluate explicit stuck/uncertain triggers."""

    def __init__(self, *, low_conf_threshold: float = 0.45, budget_near_ratio: float = 0.85) -> None:
        self._low_conf_threshold = float(low_conf_threshold)
        self._budget_near_ratio = float(budget_near_ratio)

    def evaluate(self, trace: RunTraceSnapshot) -> TriggerDecision:
        """Evaluate triggers in deterministic priority order."""
        reasons: list[str] = []
        if trace.high_impact_action_pending:
            reasons.append("high_impact_action_pending")
            return TriggerDecision(
                fired=True,
                request_type=TeacherRequestType.HIGH_IMPACT_REVIEW,
                reasons=reasons,
            )

        if trace.permission_denied_count >= 2:
            reasons.append("permission_denied_repeated")
            return TriggerDecision(
                fired=True,
                request_type=TeacherRequestType.POLICY_CHECK,
                reasons=reasons,
            )

        fail_cluster = (
            trace.consecutive_tool_failures >= 2
            or trace.timeout_count >= 2
            or trace.captcha_count >= 1
        )
        if fail_cluster:
            if trace.consecutive_tool_failures >= 2:
                reasons.append("consecutive_tool_failures")
            if trace.timeout_count >= 2:
                reasons.append("timeout_cluster")
            if trace.captcha_count >= 1:
                reasons.append("captcha_blocker")
            return TriggerDecision(
                fired=True,
                request_type=TeacherRequestType.TOOL_RECOVERY,
                reasons=reasons,
            )

        if trace.contradiction_detected:
            reasons.append("goal_contradiction_detected")
            return TriggerDecision(
                fired=True,
                request_type=TeacherRequestType.CLARIFICATION_NEEDED,
                reasons=reasons,
            )

        if trace.planner_confidence < self._low_conf_threshold:
            reasons.append("planner_low_confidence")
            return TriggerDecision(
                fired=True,
                request_type=TeacherRequestType.CLARIFICATION_NEEDED,
                reasons=reasons,
            )

        step_ratio = float(trace.steps_used) / max(1, int(trace.steps_budget))
        wall_ratio = float(trace.wall_seconds_used) / max(1, int(trace.wall_seconds_budget))
        if (
            trace.replans_without_progress >= 2
            or step_ratio >= self._budget_near_ratio
            or wall_ratio >= self._budget_near_ratio
        ):
            if trace.replans_without_progress >= 2:
                reasons.append("plan_instability_without_progress")
            if step_ratio >= self._budget_near_ratio:
                reasons.append("step_budget_nearing")
            if wall_ratio >= self._budget_near_ratio:
                reasons.append("wall_budget_nearing")
            return TriggerDecision(
                fired=True,
                request_type=TeacherRequestType.SAFE_ALTERNATIVE,
                reasons=reasons,
            )

        return TriggerDecision(fired=False, request_type=None, reasons=[])

