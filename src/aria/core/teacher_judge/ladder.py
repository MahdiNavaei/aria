"""On-demand, cost-aware decision ladder for teacher/judge escalation."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import ClassVar

from aria.config import get_settings
from aria.core.teacher_judge.modes import OperatingMode, get_mode_config


class LadderStage(StrEnum):
    """Canonical escalation stages (A1..A6)."""

    A1_LOCAL_SELF_CHECK = "A1_LOCAL_SELF_CHECK"
    A2_ASK_USER = "A2_ASK_USER"
    A3_TEACHER_LITE = "A3_TEACHER_LITE"
    A4_TEACHER_HEAVY = "A4_TEACHER_HEAVY"
    A5_JUDGE = "A5_JUDGE"
    A6_SAFE_STOP = "A6_SAFE_STOP"


class LadderAction(StrEnum):
    """Possible ladder outcomes for one planning step."""

    LOCAL_QUICK_CHECK = "local_quick_check"
    SAFE_FALLBACK = "safe_fallback"
    TEACHER_LITE = "teacher_lite"
    TEACHER_HEAVY = "teacher_heavy"
    JUDGE = "judge"
    ASK_USER = "ask_user"
    SAFE_STOP = "safe_stop"


@dataclass(slots=True)
class LadderInput:
    """Inputs that control escalation."""

    severity: str = "LOW"
    local_checks_passed: bool = True
    safe_fallback_available: bool = True
    high_impact_action: bool = False
    irreversible_action: bool = False
    apply_policy_patch: bool = False
    commit_learning: bool = False
    requires_user_confirm: bool = False


@dataclass(slots=True)
class LadderState:
    """Per-run call budgets and counters."""

    teacher_call_limit: int = 2
    judge_call_limit: int = 1
    teacher_calls: int = 0
    judge_calls: int = 0
    judge_rejections: int = 0
    history: list[str] = field(default_factory=list)


@dataclass(slots=True)
class LadderDecision:
    """Decision produced by the ladder."""

    action: LadderAction
    stage: LadderStage
    reason: str


class DecisionLadder:
    """Implements local->teacher->judge escalation with strict caps."""

    _MED_SEVERITY: ClassVar[frozenset[str]] = frozenset({"MED"})
    _HIGH_SEVERITY: ClassVar[frozenset[str]] = frozenset({"HIGH", "CRITICAL"})
    _JUDGE_REJECTION_ESCALATION_LIMIT: ClassVar[int] = 2

    def __init__(self) -> None:
        settings = get_settings().teacher_judge
        mode = str(settings.aria_mode or OperatingMode.NORMAL).strip().lower()
        mode_cfg = get_mode_config(mode)
        self._confirm_high_impact = bool(
            mode_cfg.require_confirmation_for_high_impact
            if mode == OperatingMode.SAFE
            else settings.high_impact_requires_user_confirm,
        )
        self._irreversible_requires_judge = bool(
            mode_cfg.irreversible_requires_judge
            if mode in {OperatingMode.SAFE, OperatingMode.NORMAL}
            else settings.irreversible_requires_judge,
        )
        self._double_reject_action = (
            LadderAction.ASK_USER if not mode_cfg.allow_autonomy else LadderAction.SAFE_STOP
        )
        self._double_reject_reason = "judge_rejected_twice"
        self._default_teacher_limit = max(0, int(settings.teacher.max_calls_per_run))
        self._default_judge_limit = max(0, int(settings.judge.max_calls_per_run))

    def next_action(self, *, context: LadderInput, state: LadderState) -> LadderDecision:
        """Select one action deterministically."""
        decision = LadderDecision(
            action=LadderAction.LOCAL_QUICK_CHECK,
            stage=LadderStage.A1_LOCAL_SELF_CHECK,
            reason="local_checks_only",
        )

        if state.teacher_call_limit <= 0:
            state.teacher_call_limit = self._default_teacher_limit
        if state.judge_call_limit <= 0:
            state.judge_call_limit = self._default_judge_limit

        if state.judge_rejections >= self._JUDGE_REJECTION_ESCALATION_LIMIT:
            decision = LadderDecision(
                action=self._double_reject_action,
                stage=(
                    LadderStage.A2_ASK_USER
                    if self._double_reject_action is LadderAction.ASK_USER
                    else LadderStage.A6_SAFE_STOP
                ),
                reason=self._double_reject_reason,
            )
        elif not context.local_checks_passed:
            decision = self._local_check_failure_decision(context)
        else:
            severity = str(context.severity or "LOW").strip().upper()
            if context.high_impact_action and (self._confirm_high_impact or context.requires_user_confirm):
                return LadderDecision(
                    action=LadderAction.ASK_USER,
                    stage=LadderStage.A2_ASK_USER,
                    reason="high_impact_requires_user_confirmation",
                )
            should_call_judge = bool(
                context.apply_policy_patch
                or context.commit_learning
                or context.irreversible_action
                or (context.high_impact_action and self._irreversible_requires_judge)
            )
            if should_call_judge:
                decision = self._judge_decision(state)
            elif severity in self._HIGH_SEVERITY or context.high_impact_action:
                decision = self._teacher_decision(
                    state=state,
                    budget_reason="teacher_call_budget_exhausted_high_severity",
                    success_action=LadderAction.TEACHER_HEAVY,
                    success_reason="high_or_critical_severity",
                )
            elif severity in self._MED_SEVERITY:
                decision = self._teacher_decision(
                    state=state,
                    budget_reason="teacher_call_budget_exhausted_med_severity",
                    success_action=LadderAction.TEACHER_LITE,
                    success_reason="med_severity",
                )
        return decision

    def default_state(self) -> LadderState:
        """Build a runtime-governed ladder state with configured budgets."""
        return LadderState(
            teacher_call_limit=self._default_teacher_limit,
            judge_call_limit=self._default_judge_limit,
        )

    @staticmethod
    def _local_check_failure_decision(context: LadderInput) -> LadderDecision:
        if context.safe_fallback_available:
            return LadderDecision(
                action=LadderAction.SAFE_FALLBACK,
                stage=LadderStage.A1_LOCAL_SELF_CHECK,
                reason="local_checks_failed_safe_fallback",
            )
        return LadderDecision(
            action=LadderAction.SAFE_STOP,
            stage=LadderStage.A6_SAFE_STOP,
            reason="local_checks_failed_no_fallback",
        )

    @staticmethod
    def _judge_decision(state: LadderState) -> LadderDecision:
        if state.judge_calls >= state.judge_call_limit:
            return LadderDecision(
                action=LadderAction.ASK_USER,
                stage=LadderStage.A2_ASK_USER,
                reason="judge_call_budget_exhausted",
            )
        return LadderDecision(
            action=LadderAction.JUDGE,
            stage=LadderStage.A5_JUDGE,
            reason="judge_required_for_patch_learning_or_high_impact",
        )

    @staticmethod
    def _teacher_decision(
        *,
        state: LadderState,
        budget_reason: str,
        success_action: LadderAction,
        success_reason: str,
    ) -> LadderDecision:
        if state.teacher_calls >= state.teacher_call_limit:
            return LadderDecision(
                action=LadderAction.SAFE_STOP,
                stage=LadderStage.A6_SAFE_STOP,
                reason=budget_reason,
            )
        return LadderDecision(
            action=success_action,
            stage=(
                LadderStage.A3_TEACHER_LITE
                if success_action == LadderAction.TEACHER_LITE
                else LadderStage.A4_TEACHER_HEAVY
            ),
            reason=success_reason,
        )

    @staticmethod
    def record_teacher_call(state: LadderState) -> LadderState:
        """Increment teacher calls and return mutated state."""
        state.teacher_calls += 1
        state.history.append(LadderAction.TEACHER_HEAVY.value)
        return state

    @staticmethod
    def record_judge_call(state: LadderState, *, accepted: bool) -> LadderState:
        """Increment judge calls and track rejection count."""
        state.judge_calls += 1
        if not accepted:
            state.judge_rejections += 1
        state.history.append(LadderAction.JUDGE.value)
        return state
