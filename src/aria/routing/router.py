"""ETAC routing engine — deterministic, LLM-free tool selection."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from aria.core.trust import get_trust_envelope
from aria.routing.capabilities import (
    CAPABILITIES,
    CapabilityType,
    RoutingCapability,
    Tool,
    get_capabilities_by_type,
)
from aria.routing.constraints import ConstraintResult, RejectionReason, evaluate_constraints
from aria.routing.intent import Intent, IntentType, UIKnowledge
from aria.routing.records import ToolActivationRecord
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class RoutingDecision:
    """Result of an ETAC routing evaluation."""

    def __init__(
        self,
        intent: Intent,
        selected_tool: Tool | None,
        selected_capability: RoutingCapability | None,
        alternatives: list[tuple[Tool, RoutingCapability]],
        rejections: dict[Tool, list[RejectionReason]],
    ) -> None:
        self.intent = intent
        self.selected_tool = selected_tool
        self.selected_capability = selected_capability
        self.alternatives = alternatives
        self.rejections = rejections
        self.timestamp = datetime.now(UTC)
        self.decision_id = str(uuid4())

    @property
    def success(self) -> bool:
        return self.selected_tool is not None

    def to_record(self) -> ToolActivationRecord:
        return ToolActivationRecord(
            decision_id=self.decision_id,
            intent_id=self.intent.intent_id,
            intent_type=self.intent.intent_type.value,
            intent_goal=self.intent.goal,
            timestamp=self.timestamp,
            selected_tool=self.selected_tool.value if self.selected_tool else None,
            selected_capability=self.selected_capability.capability_id if self.selected_capability else None,
            alternatives=[{"tool": t.value, "capability": c.capability_id} for t, c in self.alternatives],
            rejections={tool.value: [r.to_dict() for r in reasons] for tool, reasons in self.rejections.items()},
            trace_id=self.intent.trace_id,
            step_id=self.intent.step_id,
        )


# ---------------------------------------------------------------------------
# Intent → CapabilityType mapping
# ---------------------------------------------------------------------------

_INTENT_CAP_MAP: dict[IntentType, CapabilityType] = {
    IntentType.OBSERVE: CapabilityType.OBSERVE,
    IntentType.VERIFY: CapabilityType.OBSERVE,
    IntentType.EXTRACT: CapabilityType.OBSERVE,
    IntentType.INTERACT: CapabilityType.INTERACT,
    IntentType.INPUT: CapabilityType.INTERACT,
    IntentType.SUBMIT: CapabilityType.INTERACT,
    IntentType.NAVIGATE: CapabilityType.INTERACT,
    IntentType.GENERATE: CapabilityType.GENERATE,
    IntentType.WAIT: CapabilityType.OBSERVE,
}


class ETACRouter:
    """Explicit Tool Activation Contract router — the only place tool selection happens."""

    def __init__(self) -> None:
        self._trust = get_trust_envelope()
        self._config = self._load_config()

    @staticmethod
    def _load_config() -> dict:
        """Load routing config from routing.yaml."""
        from pathlib import Path  # noqa: PLC0415

        config_path = Path("config/routing.yaml")
        if not config_path.exists():
            return {}

        try:
            import yaml  # noqa: PLC0415
        except ImportError as exc:
            logger.warning("Routing config unavailable: PyYAML not installed", error=str(exc))
            return {}

        try:
            data = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError) as exc:
            logger.warning(
                "Failed to load routing config",
                path=str(config_path),
                error=str(exc),
            )
            return {}

        if not isinstance(data, dict):
            logger.warning(
                "Routing config root is not a mapping",
                path=str(config_path),
            )
            return {}

        routing_cfg = data.get("routing", {})
        if not isinstance(routing_cfg, dict):
            logger.warning(
                "Routing config 'routing' key is not a mapping",
                path=str(config_path),
            )
            return {}
        return routing_cfg

    async def route(self, intent: Intent) -> RoutingDecision:
        logger.info("ETAC routing", intent_id=intent.intent_id, type=intent.intent_type.value, goal=intent.goal)

        rejections: dict[Tool, list[RejectionReason]] = {}
        candidates: list[tuple[Tool, RoutingCapability, float]] = []

        cap_type = _INTENT_CAP_MAP.get(intent.intent_type, CapabilityType.OBSERVE)
        potential = get_capabilities_by_type(cap_type)

        for cap in potential:
            result = await evaluate_constraints(intent, cap, self._trust)
            if not result.passed and result.rejection_reason:
                rejections.setdefault(cap.tool, []).append(result.rejection_reason)
                continue
            score = self._score(intent, cap)
            candidates.append((cap.tool, cap, score))

        candidates.sort(key=lambda x: x[2], reverse=True)

        if candidates:
            sel_tool, sel_cap, _ = candidates[0]
            alts = [(t, c) for t, c, _ in candidates[1:]]
        else:
            sel_tool, sel_cap, alts = None, None, []

        decision = RoutingDecision(intent, sel_tool, sel_cap, alts, rejections)
        logger.info(
            "ETAC decision",
            decision_id=decision.decision_id,
            tool=sel_tool.value if sel_tool else "NONE",
            alts=len(alts),
            rejections=sum(len(r) for r in rejections.values()),
        )
        return decision

    @staticmethod
    def _score(intent: Intent, cap: RoutingCapability) -> float:
        score = 0.5
        if intent.ui_knowledge == UIKnowledge.KNOWN:
            score += 0.3 if cap.tool == Tool.HAND else 0.1 if cap.tool == Tool.EYE else 0.0
        elif intent.ui_knowledge == UIKnowledge.UNKNOWN:
            score += 0.3 if cap.tool == Tool.EYE else (-0.1 if cap.tool == Tool.HAND else 0.0)
        score -= (cap.estimated_latency_ms / 10_000) * 0.1
        if intent.intent_type == IntentType.OBSERVE and cap.capability_id == "eye.analyze":
            score += 0.2
        elif intent.intent_type == IntentType.INTERACT and cap.capability_id == "hand.click":
            score += 0.2
        elif intent.intent_type == IntentType.INPUT and cap.capability_id == "hand.fill":
            score += 0.2
        elif intent.intent_type == IntentType.GENERATE and cap.capability_id.startswith("coder."):
            score += 0.2
        return min(1.0, max(0.0, score))


_router: ETACRouter | None = None


def get_router() -> ETACRouter:
    global _router  # noqa: PLW0603
    if _router is None:
        _router = ETACRouter()
    return _router


async def route_intent(intent: Intent) -> RoutingDecision:
    return await get_router().route(intent)
