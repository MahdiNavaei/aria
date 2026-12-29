"""Teacher on-demand triggers with severity and evidence refs."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class TriggerCategory(StrEnum):
    """Trigger categories."""

    PLANNER_UNCERTAINTY = "planner_uncertainty"
    EXECUTION_TOOLS = "execution_tools"
    PERCEPTION = "perception"
    SAFETY_POLICY = "safety_policy"


class TriggerName(StrEnum):
    """Exact trigger names from spec."""

    LOW_CONFIDENCE = "LOW_CONFIDENCE"
    PLAN_INSTABILITY = "PLAN_INSTABILITY"
    GOAL_DRIFT = "GOAL_DRIFT"
    REPEATED_TOOL_FAILURE = "REPEATED_TOOL_FAILURE"
    PERMISSION_DENIED = "PERMISSION_DENIED"
    BLOCKED_OR_CAPTCHA = "BLOCKED_OR_CAPTCHA"
    IRREVERSIBLE_ACTION = "IRREVERSIBLE_ACTION"
    LOW_OCR_QUALITY = "LOW_OCR_QUALITY"
    AMBIGUOUS_SCREEN_STATE = "AMBIGUOUS_SCREEN_STATE"
    PRIVACY_RISK = "PRIVACY_RISK"
    HIGH_IMPACT = "HIGH_IMPACT"
    UNKNOWN_TOOL = "UNKNOWN_TOOL"


class TriggerSeverity(StrEnum):
    """Normalized severity levels."""

    LOW = "LOW"
    MED = "MED"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


@dataclass(slots=True)
class TriggerEvent:
    """One trigger with privacy-safe evidence refs."""

    trigger_name: str
    severity: str
    category: str
    reason_codes: list[str] = field(default_factory=list)
    evidence_refs: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class TriggerSnapshot:
    """Runtime snapshot used for trigger evaluation."""

    planner_confidence: float = 1.0
    replans_without_progress: int = 0
    goal_drift: bool = False
    consecutive_tool_failures: int = 0
    permission_denied_count: int = 0
    blocked_or_captcha: bool = False
    irreversible_action_pending: bool = False
    ocr_quality: float = 1.0
    ambiguous_screen_state: bool = False
    privacy_risk: bool = False
    high_impact: bool = False
    unknown_tool_used: bool = False
    run_id: str = ""
    step_ids: list[str] = field(default_factory=list)
    action_ids: list[str] = field(default_factory=list)
    tool_errors: list[str] = field(default_factory=list)
    metrics_refs: dict[str, Any] = field(default_factory=dict)


class TriggerEngine:
    """Evaluate all trigger categories and produce deterministic events."""

    _REPLAN_LIMIT = 2
    _FAILURE_LIMIT = 2
    _HIGH_PERMISSION_DENIED_LIMIT = 2
    _OCR_HIGH_RISK_THRESHOLD = 0.35

    def __init__(
        self,
        *,
        low_conf_threshold: float = 0.45,
        low_ocr_threshold: float = 0.55,
    ) -> None:
        """Initialize thresholds for uncertainty/perception triggers."""
        self._low_conf_threshold = float(low_conf_threshold)
        self._low_ocr_threshold = float(low_ocr_threshold)

    def evaluate(self, snapshot: TriggerSnapshot) -> list[TriggerEvent]:
        """Return all triggered events with severity mapping."""
        events: list[TriggerEvent] = []
        evidence = self._evidence(snapshot)
        events.extend(self._planner_events(snapshot, evidence))
        events.extend(self._execution_events(snapshot, evidence))
        events.extend(self._perception_events(snapshot, evidence))
        events.extend(self._safety_events(snapshot, evidence))
        return events

    def _planner_events(
        self,
        snapshot: TriggerSnapshot,
        evidence: dict[str, Any],
    ) -> list[TriggerEvent]:
        events: list[TriggerEvent] = []
        if snapshot.planner_confidence < self._low_conf_threshold:
            events.append(
                self._event(
                    TriggerName.LOW_CONFIDENCE,
                    TriggerSeverity.MED,
                    TriggerCategory.PLANNER_UNCERTAINTY,
                    ["low_confidence"],
                    evidence,
                ),
            )
        if snapshot.replans_without_progress >= self._REPLAN_LIMIT:
            events.append(
                self._event(
                    TriggerName.PLAN_INSTABILITY,
                    TriggerSeverity.HIGH,
                    TriggerCategory.PLANNER_UNCERTAINTY,
                    ["plan_instability"],
                    evidence,
                ),
            )
        if snapshot.goal_drift:
            events.append(
                self._event(
                    TriggerName.GOAL_DRIFT,
                    TriggerSeverity.HIGH,
                    TriggerCategory.PLANNER_UNCERTAINTY,
                    ["goal_drift"],
                    evidence,
                ),
            )
        return events

    def _execution_events(
        self,
        snapshot: TriggerSnapshot,
        evidence: dict[str, Any],
    ) -> list[TriggerEvent]:
        events: list[TriggerEvent] = []
        if snapshot.consecutive_tool_failures >= self._FAILURE_LIMIT:
            events.append(
                self._event(
                    TriggerName.REPEATED_TOOL_FAILURE,
                    TriggerSeverity.HIGH,
                    TriggerCategory.EXECUTION_TOOLS,
                    ["repeated_tool_failure"],
                    evidence,
                ),
            )
        if snapshot.permission_denied_count >= 1:
            severity = (
                TriggerSeverity.HIGH
                if snapshot.permission_denied_count >= self._HIGH_PERMISSION_DENIED_LIMIT
                else TriggerSeverity.MED
            )
            events.append(
                self._event(
                    TriggerName.PERMISSION_DENIED,
                    severity,
                    TriggerCategory.EXECUTION_TOOLS,
                    ["permission_denied"],
                    evidence,
                ),
            )
        if snapshot.blocked_or_captcha:
            events.append(
                self._event(
                    TriggerName.BLOCKED_OR_CAPTCHA,
                    TriggerSeverity.HIGH,
                    TriggerCategory.EXECUTION_TOOLS,
                    ["blocked_or_captcha"],
                    evidence,
                ),
            )
        if snapshot.irreversible_action_pending:
            events.append(
                self._event(
                    TriggerName.IRREVERSIBLE_ACTION,
                    TriggerSeverity.CRITICAL,
                    TriggerCategory.EXECUTION_TOOLS,
                    ["irreversible_action"],
                    evidence,
                ),
            )
        return events

    def _perception_events(
        self,
        snapshot: TriggerSnapshot,
        evidence: dict[str, Any],
    ) -> list[TriggerEvent]:
        events: list[TriggerEvent] = []
        if snapshot.ocr_quality < self._low_ocr_threshold:
            severity = (
                TriggerSeverity.MED
                if snapshot.ocr_quality >= self._OCR_HIGH_RISK_THRESHOLD
                else TriggerSeverity.HIGH
            )
            events.append(
                self._event(
                    TriggerName.LOW_OCR_QUALITY,
                    severity,
                    TriggerCategory.PERCEPTION,
                    ["low_ocr_quality"],
                    evidence,
                ),
            )
        if snapshot.ambiguous_screen_state:
            events.append(
                self._event(
                    TriggerName.AMBIGUOUS_SCREEN_STATE,
                    TriggerSeverity.MED,
                    TriggerCategory.PERCEPTION,
                    ["ambiguous_screen_state"],
                    evidence,
                ),
            )
        return events

    def _safety_events(
        self,
        snapshot: TriggerSnapshot,
        evidence: dict[str, Any],
    ) -> list[TriggerEvent]:
        events: list[TriggerEvent] = []
        if snapshot.privacy_risk:
            events.append(
                self._event(
                    TriggerName.PRIVACY_RISK,
                    TriggerSeverity.CRITICAL,
                    TriggerCategory.SAFETY_POLICY,
                    ["privacy_risk"],
                    evidence,
                ),
            )
        if snapshot.high_impact:
            events.append(
                self._event(
                    TriggerName.HIGH_IMPACT,
                    TriggerSeverity.HIGH,
                    TriggerCategory.SAFETY_POLICY,
                    ["high_impact"],
                    evidence,
                ),
            )
        if snapshot.unknown_tool_used:
            events.append(
                self._event(
                    TriggerName.UNKNOWN_TOOL,
                    TriggerSeverity.HIGH,
                    TriggerCategory.SAFETY_POLICY,
                    ["unknown_tool"],
                    evidence,
                ),
            )
        return events

    @staticmethod
    def _event(
        trigger_name: TriggerName,
        severity: TriggerSeverity,
        category: TriggerCategory,
        reason_codes: list[str],
        evidence_refs: dict[str, Any],
    ) -> TriggerEvent:
        return TriggerEvent(
            trigger_name=trigger_name,
            severity=severity,
            category=category,
            reason_codes=[str(item) for item in reason_codes],
            evidence_refs=evidence_refs,
        )

    @staticmethod
    def _evidence(snapshot: TriggerSnapshot) -> dict[str, Any]:
        return {
            "run_id": str(snapshot.run_id or "").strip(),
            "step_ids": list(snapshot.step_ids)[:10],
            "action_ids": list(snapshot.action_ids)[:10],
            "tool_errors": [str(item)[:120] for item in snapshot.tool_errors[:8]],
            "metrics": dict(snapshot.metrics_refs or {}),
        }
