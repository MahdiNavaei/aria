"""Intent schema for ETAC — Brain's expression of goals."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field


class IntentType(str, Enum):
    """Types of intents Brain can express."""

    OBSERVE = "observe"
    INTERACT = "interact"
    NAVIGATE = "navigate"
    INPUT = "input"
    SUBMIT = "submit"
    WAIT = "wait"
    VERIFY = "verify"
    EXTRACT = "extract"
    GENERATE = "generate"


class UIKnowledge(str, Enum):
    """Level of UI knowledge for the target element."""

    KNOWN = "known"
    PARTIAL = "partial"
    UNKNOWN = "unknown"


class Intent(BaseModel):
    """Brain's goal — routed to a tool by ETAC."""

    intent_id: str = Field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))

    intent_type: IntentType

    goal: str
    required_effect: str

    domain: str
    page_context: str | None = None

    ui_knowledge: UIKnowledge = UIKnowledge.UNKNOWN
    target_uiref_id: str | None = None
    target_description: str | None = None

    data_to_input: dict[str, Any] | None = None
    generation_prompt: str | None = None

    timeout_ms: int = 30_000
    max_retries: int = 3
    priority: Literal["low", "normal", "high", "critical"] = "normal"

    trace_id: str | None = None
    step_id: str | None = None

    def requires_ui_interaction(self) -> bool:
        return self.intent_type in {
            IntentType.INTERACT,
            IntentType.INPUT,
            IntentType.SUBMIT,
            IntentType.NAVIGATE,
        }

    def requires_ui_observation(self) -> bool:
        return self.intent_type in {
            IntentType.OBSERVE,
            IntentType.VERIFY,
            IntentType.EXTRACT,
        }

    def requires_generation(self) -> bool:
        return self.intent_type == IntentType.GENERATE


class IntentBuilder:
    """Factory helpers for building common intents."""

    @staticmethod
    def observe(goal: str, domain: str, **kwargs: Any) -> Intent:
        return Intent(
            intent_type=IntentType.OBSERVE,
            goal=goal,
            required_effect="observation_captured",
            domain=domain,
            ui_knowledge=UIKnowledge.UNKNOWN,
            **kwargs,
        )

    @staticmethod
    def interact(
        goal: str,
        domain: str,
        target_uiref_id: str | None = None,
        target_description: str | None = None,
        **kwargs: Any,
    ) -> Intent:
        return Intent(
            intent_type=IntentType.INTERACT,
            goal=goal,
            required_effect="element_interacted",
            domain=domain,
            target_uiref_id=target_uiref_id,
            target_description=target_description,
            ui_knowledge=UIKnowledge.KNOWN if target_uiref_id else UIKnowledge.UNKNOWN,
            **kwargs,
        )

    @staticmethod
    def input(goal: str, domain: str, data: dict[str, Any], target_uiref_id: str | None = None, **kwargs: Any) -> Intent:
        return Intent(
            intent_type=IntentType.INPUT,
            goal=goal,
            required_effect="data_entered",
            domain=domain,
            data_to_input=data,
            target_uiref_id=target_uiref_id,
            ui_knowledge=UIKnowledge.KNOWN if target_uiref_id else UIKnowledge.UNKNOWN,
            **kwargs,
        )

    @staticmethod
    def submit(goal: str, domain: str, target_uiref_id: str | None = None, **kwargs: Any) -> Intent:
        return Intent(
            intent_type=IntentType.SUBMIT,
            goal=goal,
            required_effect="form_submitted",
            domain=domain,
            target_uiref_id=target_uiref_id,
            ui_knowledge=UIKnowledge.KNOWN if target_uiref_id else UIKnowledge.UNKNOWN,
            priority="high",
            **kwargs,
        )

    @staticmethod
    def generate(goal: str, domain: str, generation_prompt: str, **kwargs: Any) -> Intent:
        return Intent(
            intent_type=IntentType.GENERATE,
            goal=goal,
            required_effect="content_generated",
            domain=domain,
            generation_prompt=generation_prompt,
            **kwargs,
        )

    @staticmethod
    def from_step(step: Any) -> Intent | None:
        """Build an Intent from a Brain Step object.

        Maps step.capability to IntentType for ETAC routing.
        Returns None if the capability cannot be mapped.
        """
        cap = getattr(step, "capability", "") or ""
        domain = getattr(step, "domain", "general") or "general"
        goal = getattr(step, "action", cap) or cap
        params = getattr(step, "parameters", {}) or {}

        # Map capability prefix to IntentType
        cap_lower = cap.lower()
        if "navigate" in cap_lower:
            intent_type = IntentType.NAVIGATE
        elif "click" in cap_lower or "submit" in cap_lower:
            intent_type = IntentType.INTERACT
        elif "fill" in cap_lower or "type" in cap_lower or "input" in cap_lower:
            intent_type = IntentType.INPUT
        elif "screenshot" in cap_lower or "observe" in cap_lower or "eye" in cap_lower:
            intent_type = IntentType.OBSERVE
        elif "extract" in cap_lower or "read" in cap_lower:
            intent_type = IntentType.EXTRACT
        elif "wait" in cap_lower:
            intent_type = IntentType.WAIT
        elif "verify" in cap_lower or "check" in cap_lower:
            intent_type = IntentType.VERIFY
        elif "generate" in cap_lower or "coder" in cap_lower:
            intent_type = IntentType.GENERATE
        else:
            intent_type = IntentType.INTERACT  # default

        target_uiref_id = params.get("uiref_id")
        target_description = params.get("selector") or params.get("text")
        data_to_input = None
        generation_prompt = None

        if intent_type == IntentType.INPUT:
            value = params.get("value")
            if value is None:
                value = params.get("text")
            if value is not None:
                data_to_input = {"value": value}

        if intent_type == IntentType.GENERATE:
            generation_prompt = params.get("prompt") or str(params)

        return Intent(
            intent_type=intent_type,
            goal=goal,
            required_effect=f"{cap}_completed",
            domain=domain,
            ui_knowledge=UIKnowledge.KNOWN if target_uiref_id else UIKnowledge.UNKNOWN,
            target_uiref_id=target_uiref_id,
            target_description=target_description,
            data_to_input=data_to_input,
            generation_prompt=generation_prompt,
            trace_id=params.get("trace_id"),
            step_id=getattr(step, "step_id", None),
        )
