---
title: "Phase 16: ETAC — Explicit Tool Activation Contract"
version: v1
date: "2026-02-05"
status: pending
priority: critical
depends_on: ["phase-15"]
enables: ["phase-17", "phase-18"]
is_new: true
---

# فاز ۱۶: ETAC (Explicit Tool Activation Contract) 🆕

## 🎯 هدف فاز

پیاده‌سازی **ETAC** — تنها نقطه انتخاب ابزار که:
- **Deterministic** است (بدون LLM در تصمیم نهایی)
- **Auditable** است (هر تصمیم قابل بازبینی)
- **Trust-aware** است (محدودیت‌های Trust Envelope را رعایت می‌کند)
- **Explainable** است (دلیل انتخاب/عدم انتخاب هر ابزار مشخص است)

## 🧠 مفهوم کلیدی

### مشکل فعلی

در حال حاضر انتخاب ابزار **پراکنده** و **implicit** است:

```
Brain → (حدس) → Eye / Hand / Coder
        ↑
        مبتنی بر prompt
        غیرقابل پیش‌بینی
        غیرقابل توضیح
```

### راه‌حل: ETAC

```
Brain → Intent → ETAC → Tool Activation
                   │
                   ├── Deterministic Rules
                   ├── Trust Constraints
                   ├── Skill Availability
                   └── Environment State
                   │
                   ↓
           Tool Activation Record
           (Why this tool? Why NOT others?)
```

## 📐 معماری

```
┌─────────────────────────────────────────────────────────────────┐
│                              ETAC                                │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌─────────────┐                                                 │
│  │   Intent    │ ← خروجی Brain (هدف، نه action)                 │
│  └──────┬──────┘                                                 │
│         │                                                         │
│         ▼                                                         │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │                 Routing Evaluation                       │    │
│  │                 (LLM-Free, Rule-Based)                   │    │
│  └─────────────────────────────────────────────────────────┘    │
│         │                                                         │
│         ├── Check Trust Constraints (Phase 15)                   │
│         ├── Check Skill Availability                             │
│         ├── Check Environment State                              │
│         └── Check Safety Policies                                │
│         │                                                         │
│         ▼                                                         │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │              Tool Selection Decision                     │    │
│  │  • Selected Tool: EYE                                    │    │
│  │  • Alternatives: [HAND, CODER]                          │    │
│  │  • Rejected: HAND (UI_UNKNOWN), CODER (NOT_NEEDED)      │    │
│  └─────────────────────────────────────────────────────────┘    │
│         │                                                         │
│         ▼                                                         │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │           Tool Activation Record (Artifact)              │    │
│  │  • Feeds "Why NOT?" Inspector                           │    │
│  │  • Enables Deterministic Replay                         │    │
│  └─────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
```

## 📋 پیش‌نیازها

```bash
# ✅ فاز ۱۵ (Trust Envelope) تکمیل شده باشد
python -c "from aria.core.trust import get_trust_envelope; print('Trust OK')"
```

### فایل‌های جدید

```
WorkFinder/
├── src/aria/
│   └── routing/
│       ├── __init__.py
│       ├── intent.py           # Intent schema
│       ├── capabilities.py     # Tool capabilities registry
│       ├── router.py           # Core routing logic
│       ├── constraints.py      # Constraint evaluators
│       └── records.py          # Tool Activation Records
└── config/
    └── routing.yaml            # Routing configuration
```

---

## گام ۱: Intent Schema

### توضیح

**Intent** خروجی Brain است که **هدف** را بیان می‌کند، نه action مستقیم.

Brain نباید بگوید: `click("submit")` 
Brain باید بگوید: `Intent(goal="submit_form", required_effect="form_submitted")`

### پرامپت Codex

```
Create Intent schema in src/aria/routing/intent.py:

Reference: Goal-Oriented Action Planning (GOAP)

```python
"""
Intent Schema for ARIA.

Intent represents Brain's goal, not a direct action.
This decouples planning from tool selection.
"""

from enum import Enum
from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, Field
from uuid import uuid4


class IntentType(str, Enum):
    """Types of intents Brain can express."""
    OBSERVE = "observe"           # Need to see/understand something
    INTERACT = "interact"         # Need to interact with UI element
    NAVIGATE = "navigate"         # Need to go somewhere
    INPUT = "input"               # Need to enter data
    SUBMIT = "submit"             # Need to submit/confirm something
    WAIT = "wait"                 # Need to wait for something
    VERIFY = "verify"             # Need to verify a state
    EXTRACT = "extract"           # Need to extract information
    GENERATE = "generate"         # Need to generate content (code, text)


class UIKnowledge(str, Enum):
    """Level of UI knowledge."""
    KNOWN = "known"               # We have UIRef with high confidence
    PARTIAL = "partial"           # We have UIRef but low confidence
    UNKNOWN = "unknown"           # No UIRef, need to discover


class Intent(BaseModel):
    """
    Brain's expression of what it wants to achieve.
    
    This is NOT an action command.
    This is a goal that ETAC will route to the appropriate tool.
    """
    # Identity
    intent_id: str = Field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    # Classification
    intent_type: IntentType
    
    # Goal description
    goal: str                     # Human-readable goal
    required_effect: str          # What should change after completion
    
    # Context
    domain: str
    page_context: str | None = None
    
    # UI Knowledge
    ui_knowledge: UIKnowledge = UIKnowledge.UNKNOWN
    target_uiref_id: str | None = None
    target_description: str | None = None
    
    # Data (for input/generate intents)
    data_to_input: dict[str, Any] | None = None
    generation_prompt: str | None = None
    
    # Constraints
    timeout_ms: int = 30000
    max_retries: int = 3
    
    # Priority
    priority: Literal["low", "normal", "high", "critical"] = "normal"
    
    # Trace
    trace_id: str | None = None
    step_id: str | None = None
    
    def requires_ui_interaction(self) -> bool:
        """Check if this intent requires UI interaction."""
        return self.intent_type in [
            IntentType.INTERACT,
            IntentType.INPUT,
            IntentType.SUBMIT,
            IntentType.NAVIGATE,
        ]
    
    def requires_ui_observation(self) -> bool:
        """Check if this intent requires UI observation."""
        return self.intent_type in [
            IntentType.OBSERVE,
            IntentType.VERIFY,
            IntentType.EXTRACT,
        ]
    
    def requires_generation(self) -> bool:
        """Check if this intent requires content generation."""
        return self.intent_type == IntentType.GENERATE


class IntentBuilder:
    """
    Helper to build intents with validation.
    
    Usage:
        intent = IntentBuilder.observe(
            goal="Find the Apply button",
            domain="job_apply",
        )
    """
    
    @staticmethod
    def observe(
        goal: str,
        domain: str,
        page_context: str | None = None,
        **kwargs
    ) -> Intent:
        """Build an OBSERVE intent."""
        return Intent(
            intent_type=IntentType.OBSERVE,
            goal=goal,
            required_effect="observation_captured",
            domain=domain,
            page_context=page_context,
            ui_knowledge=UIKnowledge.UNKNOWN,
            **kwargs,
        )
    
    @staticmethod
    def interact(
        goal: str,
        domain: str,
        target_uiref_id: str | None = None,
        target_description: str | None = None,
        **kwargs
    ) -> Intent:
        """Build an INTERACT intent."""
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
    def input(
        goal: str,
        domain: str,
        data: dict[str, Any],
        target_uiref_id: str | None = None,
        **kwargs
    ) -> Intent:
        """Build an INPUT intent."""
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
    def submit(
        goal: str,
        domain: str,
        target_uiref_id: str | None = None,
        **kwargs
    ) -> Intent:
        """Build a SUBMIT intent."""
        return Intent(
            intent_type=IntentType.SUBMIT,
            goal=goal,
            required_effect="form_submitted",
            domain=domain,
            target_uiref_id=target_uiref_id,
            ui_knowledge=UIKnowledge.KNOWN if target_uiref_id else UIKnowledge.UNKNOWN,
            priority="high",  # Submits are typically important
            **kwargs,
        )
    
    @staticmethod
    def generate(
        goal: str,
        domain: str,
        generation_prompt: str,
        **kwargs
    ) -> Intent:
        """Build a GENERATE intent."""
        return Intent(
            intent_type=IntentType.GENERATE,
            goal=goal,
            required_effect="content_generated",
            domain=domain,
            generation_prompt=generation_prompt,
            **kwargs,
        )
```
```

---

## گام ۲: Tool Capabilities Registry

### پرامپت Codex

```
Create tool capabilities registry in src/aria/routing/capabilities.py:

```python
"""
Tool Capabilities Registry for ETAC.

Defines what each tool can do and its preconditions.
"""

from enum import Enum
from typing import Any, Callable, Awaitable
from pydantic import BaseModel, Field


class Tool(str, Enum):
    """Available tools in ARIA."""
    EYE = "eye"           # VLM-based perception
    HAND = "hand"         # UI interaction
    CODER = "coder"       # Code generation
    MEMORY = "memory"     # Memory retrieval
    BRAIN = "brain"       # Planning/reasoning (recursive)


class CapabilityType(str, Enum):
    """Types of capabilities."""
    OBSERVE = "observe"
    INTERACT = "interact"
    GENERATE = "generate"
    RETRIEVE = "retrieve"


class Capability(BaseModel):
    """
    A capability that a tool provides.
    
    Each tool has multiple capabilities with preconditions.
    """
    capability_id: str
    tool: Tool
    capability_type: CapabilityType
    description: str
    
    # Preconditions (must all be true to use this capability)
    preconditions: list[str] = Field(default_factory=list)
    
    # Postconditions (guaranteed after successful use)
    postconditions: list[str] = Field(default_factory=list)
    
    # Cost (for optimization)
    estimated_latency_ms: int = 1000
    estimated_cost: float = 0.0  # For paid APIs
    
    # Trust requirements
    min_trust_level: str = "low"  # low, medium, high


# Define all capabilities

CAPABILITIES = {
    # Eye capabilities
    "eye.screenshot": Capability(
        capability_id="eye.screenshot",
        tool=Tool.EYE,
        capability_type=CapabilityType.OBSERVE,
        description="Capture current screen state",
        preconditions=[],
        postconditions=["screenshot_captured"],
        estimated_latency_ms=500,
    ),
    "eye.analyze": Capability(
        capability_id="eye.analyze",
        tool=Tool.EYE,
        capability_type=CapabilityType.OBSERVE,
        description="Analyze screen with VLM",
        preconditions=["screenshot_captured"],
        postconditions=["ui_elements_detected", "page_understood"],
        estimated_latency_ms=3000,
    ),
    "eye.find_element": Capability(
        capability_id="eye.find_element",
        tool=Tool.EYE,
        capability_type=CapabilityType.OBSERVE,
        description="Find specific element using VLM",
        preconditions=["screenshot_captured"],
        postconditions=["element_located"],
        estimated_latency_ms=2000,
    ),
    
    # Hand capabilities
    "hand.click": Capability(
        capability_id="hand.click",
        tool=Tool.HAND,
        capability_type=CapabilityType.INTERACT,
        description="Click on UI element",
        preconditions=["element_located", "element_clickable"],
        postconditions=["element_clicked"],
        estimated_latency_ms=500,
        min_trust_level="medium",
    ),
    "hand.fill": Capability(
        capability_id="hand.fill",
        tool=Tool.HAND,
        capability_type=CapabilityType.INTERACT,
        description="Fill text into input field",
        preconditions=["element_located", "element_fillable"],
        postconditions=["text_entered"],
        estimated_latency_ms=1000,
        min_trust_level="medium",
    ),
    "hand.navigate": Capability(
        capability_id="hand.navigate",
        tool=Tool.HAND,
        capability_type=CapabilityType.INTERACT,
        description="Navigate to URL",
        preconditions=[],
        postconditions=["page_navigated"],
        estimated_latency_ms=3000,
    ),
    
    # Coder capabilities
    "coder.generate_code": Capability(
        capability_id="coder.generate_code",
        tool=Tool.CODER,
        capability_type=CapabilityType.GENERATE,
        description="Generate code snippet",
        preconditions=["generation_prompt_provided"],
        postconditions=["code_generated"],
        estimated_latency_ms=5000,
        min_trust_level="medium",
    ),
    "coder.generate_text": Capability(
        capability_id="coder.generate_text",
        tool=Tool.CODER,
        capability_type=CapabilityType.GENERATE,
        description="Generate text content",
        preconditions=["generation_prompt_provided"],
        postconditions=["text_generated"],
        estimated_latency_ms=3000,
    ),
    
    # Memory capabilities
    "memory.retrieve_skill": Capability(
        capability_id="memory.retrieve_skill",
        tool=Tool.MEMORY,
        capability_type=CapabilityType.RETRIEVE,
        description="Retrieve matching skill from memory",
        preconditions=[],
        postconditions=["skill_retrieved"],
        estimated_latency_ms=100,
    ),
    "memory.retrieve_uiref": Capability(
        capability_id="memory.retrieve_uiref",
        tool=Tool.MEMORY,
        capability_type=CapabilityType.RETRIEVE,
        description="Retrieve UIRef from memory",
        preconditions=[],
        postconditions=["uiref_retrieved"],
        estimated_latency_ms=100,
    ),
}


def get_capability(capability_id: str) -> Capability | None:
    """Get capability by ID."""
    return CAPABILITIES.get(capability_id)


def get_capabilities_for_tool(tool: Tool) -> list[Capability]:
    """Get all capabilities for a tool."""
    return [c for c in CAPABILITIES.values() if c.tool == tool]


def get_capabilities_by_type(cap_type: CapabilityType) -> list[Capability]:
    """Get capabilities by type."""
    return [c for c in CAPABILITIES.values() if c.capability_type == cap_type]
```
```

---

## گام ۳: Routing Engine (Core ETAC Logic)

### پرامپت Codex

```
Create routing engine in src/aria/routing/router.py:

```python
"""
ETAC Routing Engine.

The core logic for deterministic tool selection.
NO LLM calls in this module - pure rule-based routing.
"""

from typing import Any
from datetime import datetime
from uuid import uuid4

from aria.utils.logging import get_logger
from aria.core.trust import get_trust_envelope, TrustLevel
from .intent import Intent, IntentType, UIKnowledge
from .capabilities import Tool, Capability, CAPABILITIES, get_capabilities_by_type, CapabilityType
from .records import ToolActivationRecord, RejectionReason
from .constraints import evaluate_constraints, ConstraintResult

logger = get_logger(__name__)


class RoutingDecision:
    """
    Result of ETAC routing.
    
    Contains the selected tool, alternatives, and rejection reasons.
    """
    
    def __init__(
        self,
        intent: Intent,
        selected_tool: Tool | None,
        selected_capability: Capability | None,
        alternatives: list[tuple[Tool, Capability]],
        rejections: dict[Tool, list[RejectionReason]],
    ):
        self.intent = intent
        self.selected_tool = selected_tool
        self.selected_capability = selected_capability
        self.alternatives = alternatives
        self.rejections = rejections
        self.timestamp = datetime.utcnow()
        self.decision_id = str(uuid4())
    
    @property
    def success(self) -> bool:
        """Whether a tool was selected."""
        return self.selected_tool is not None
    
    def to_record(self) -> "ToolActivationRecord":
        """Convert to activation record for storage."""
        return ToolActivationRecord(
            decision_id=self.decision_id,
            intent_id=self.intent.intent_id,
            intent_type=self.intent.intent_type.value,
            intent_goal=self.intent.goal,
            timestamp=self.timestamp,
            selected_tool=self.selected_tool.value if self.selected_tool else None,
            selected_capability=self.selected_capability.capability_id if self.selected_capability else None,
            alternatives=[
                {"tool": t.value, "capability": c.capability_id}
                for t, c in self.alternatives
            ],
            rejections={
                tool.value: [r.to_dict() for r in reasons]
                for tool, reasons in self.rejections.items()
            },
            trace_id=self.intent.trace_id,
        )


class ETACRouter:
    """
    Explicit Tool Activation Contract Router.
    
    This is the ONLY place where tool selection happens.
    All decisions are:
    - Deterministic (same inputs → same outputs)
    - Auditable (recorded for replay)
    - Trust-aware (respects Trust Envelope)
    """
    
    def __init__(self):
        self._trust_envelope = get_trust_envelope()
    
    async def route(self, intent: Intent) -> RoutingDecision:
        """
        Route an intent to the appropriate tool.
        
        This is the main entry point for ETAC.
        """
        logger.info(
            "ETAC routing intent",
            intent_id=intent.intent_id,
            intent_type=intent.intent_type.value,
            goal=intent.goal,
        )
        
        # Collect rejections
        rejections: dict[Tool, list[RejectionReason]] = {}
        candidates: list[tuple[Tool, Capability, float]] = []  # (tool, capability, score)
        
        # Get potential capabilities based on intent type
        required_cap_type = self._intent_to_capability_type(intent)
        potential_capabilities = get_capabilities_by_type(required_cap_type)
        
        # Evaluate each capability
        for capability in potential_capabilities:
            tool = capability.tool
            
            # Check constraints
            constraint_result = await evaluate_constraints(
                intent=intent,
                capability=capability,
                trust_envelope=self._trust_envelope,
            )
            
            if not constraint_result.passed:
                if tool not in rejections:
                    rejections[tool] = []
                rejections[tool].append(constraint_result.rejection_reason)
                continue
            
            # Calculate score
            score = self._calculate_score(intent, capability)
            candidates.append((tool, capability, score))
        
        # Sort by score (descending)
        candidates.sort(key=lambda x: x[2], reverse=True)
        
        # Select best candidate
        if candidates:
            selected_tool, selected_capability, _ = candidates[0]
            alternatives = [(t, c) for t, c, _ in candidates[1:]]
        else:
            selected_tool = None
            selected_capability = None
            alternatives = []
        
        decision = RoutingDecision(
            intent=intent,
            selected_tool=selected_tool,
            selected_capability=selected_capability,
            alternatives=alternatives,
            rejections=rejections,
        )
        
        logger.info(
            "ETAC decision made",
            decision_id=decision.decision_id,
            selected_tool=selected_tool.value if selected_tool else "NONE",
            alternatives_count=len(alternatives),
            rejections_count=sum(len(r) for r in rejections.values()),
        )
        
        return decision
    
    def _intent_to_capability_type(self, intent: Intent) -> CapabilityType:
        """Map intent type to capability type."""
        mapping = {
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
        return mapping.get(intent.intent_type, CapabilityType.OBSERVE)
    
    def _calculate_score(self, intent: Intent, capability: Capability) -> float:
        """
        Calculate suitability score for a capability.
        
        Higher score = better match.
        """
        score = 0.5  # Base score
        
        # UI knowledge bonus
        if intent.ui_knowledge == UIKnowledge.KNOWN:
            # We know the UI, prefer Hand over Eye
            if capability.tool == Tool.HAND:
                score += 0.3
            elif capability.tool == Tool.EYE:
                score += 0.1
        elif intent.ui_knowledge == UIKnowledge.UNKNOWN:
            # We don't know the UI, prefer Eye
            if capability.tool == Tool.EYE:
                score += 0.3
            elif capability.tool == Tool.HAND:
                score -= 0.1  # Penalty for using Hand without UI knowledge
        
        # Latency consideration
        # Lower latency = slightly higher score
        latency_penalty = capability.estimated_latency_ms / 10000  # Normalize
        score -= latency_penalty * 0.1
        
        # Specific intent-capability matching
        if intent.intent_type == IntentType.OBSERVE:
            if capability.capability_id == "eye.analyze":
                score += 0.2
        elif intent.intent_type == IntentType.INTERACT:
            if capability.capability_id == "hand.click":
                score += 0.2
        elif intent.intent_type == IntentType.INPUT:
            if capability.capability_id == "hand.fill":
                score += 0.2
        elif intent.intent_type == IntentType.GENERATE:
            if capability.capability_id.startswith("coder."):
                score += 0.2
        
        return min(1.0, max(0.0, score))


# Singleton
_router: ETACRouter | None = None


def get_router() -> ETACRouter:
    """Get the ETAC router singleton."""
    global _router
    if _router is None:
        _router = ETACRouter()
    return _router


async def route_intent(intent: Intent) -> RoutingDecision:
    """Convenience function to route an intent."""
    router = get_router()
    return await router.route(intent)
```
```

---

## گام ۴: Constraint Evaluators

### پرامپت Codex

```
Create constraint evaluators in src/aria/routing/constraints.py:

```python
"""
Constraint Evaluators for ETAC.

Evaluate whether a capability can be used given current constraints.
"""

from typing import Any
from pydantic import BaseModel

from aria.utils.logging import get_logger
from aria.core.trust import TrustEnvelope, TrustLevel
from .intent import Intent, UIKnowledge
from .capabilities import Capability, Tool

logger = get_logger(__name__)


class RejectionReason(BaseModel):
    """Reason why a tool/capability was rejected."""
    constraint_type: str
    message: str
    details: dict[str, Any] = {}
    
    def to_dict(self) -> dict:
        return {
            "constraint_type": self.constraint_type,
            "message": self.message,
            "details": self.details,
        }


class ConstraintResult(BaseModel):
    """Result of constraint evaluation."""
    passed: bool
    rejection_reason: RejectionReason | None = None


async def evaluate_constraints(
    intent: Intent,
    capability: Capability,
    trust_envelope: TrustEnvelope,
) -> ConstraintResult:
    """
    Evaluate all constraints for a capability.
    
    Returns ConstraintResult indicating if capability can be used.
    """
    # Check trust level constraint
    trust_result = _check_trust_constraint(capability, trust_envelope)
    if not trust_result.passed:
        return trust_result
    
    # Check precondition constraints
    precond_result = _check_preconditions(intent, capability)
    if not precond_result.passed:
        return precond_result
    
    # Check UI knowledge constraint
    ui_result = _check_ui_knowledge(intent, capability)
    if not ui_result.passed:
        return ui_result
    
    # Check safety constraint
    safety_result = await _check_safety(intent, capability)
    if not safety_result.passed:
        return safety_result
    
    # All constraints passed
    return ConstraintResult(passed=True)


def _check_trust_constraint(
    capability: Capability,
    trust_envelope: TrustEnvelope,
) -> ConstraintResult:
    """Check if trust level allows this capability."""
    current_level = trust_envelope.level
    required_level = capability.min_trust_level
    
    # Level ordering: low < medium < high
    level_order = {"low": 0, "medium": 1, "high": 2}
    
    current_order = level_order.get(current_level.value, 0)
    required_order = level_order.get(required_level, 0)
    
    if current_order < required_order:
        return ConstraintResult(
            passed=False,
            rejection_reason=RejectionReason(
                constraint_type="TRUST_LEVEL",
                message=f"Trust level {current_level.value} insufficient for {capability.capability_id}",
                details={
                    "current_trust": current_level.value,
                    "required_trust": required_level,
                }
            )
        )
    
    return ConstraintResult(passed=True)


def _check_preconditions(
    intent: Intent,
    capability: Capability,
) -> ConstraintResult:
    """Check if preconditions for capability are met."""
    # This would check against actual state
    # For now, basic checks based on intent
    
    for precond in capability.preconditions:
        if precond == "element_located":
            if intent.ui_knowledge == UIKnowledge.UNKNOWN and intent.target_uiref_id is None:
                return ConstraintResult(
                    passed=False,
                    rejection_reason=RejectionReason(
                        constraint_type="PRECONDITION",
                        message=f"Precondition '{precond}' not met: UI element not located",
                        details={"precondition": precond}
                    )
                )
        
        elif precond == "element_clickable":
            # Would need actual element state to check
            pass
        
        elif precond == "screenshot_captured":
            # Typically always met, Eye can capture
            pass
        
        elif precond == "generation_prompt_provided":
            if not intent.generation_prompt:
                return ConstraintResult(
                    passed=False,
                    rejection_reason=RejectionReason(
                        constraint_type="PRECONDITION",
                        message=f"Precondition '{precond}' not met: No generation prompt",
                        details={"precondition": precond}
                    )
                )
    
    return ConstraintResult(passed=True)


def _check_ui_knowledge(
    intent: Intent,
    capability: Capability,
) -> ConstraintResult:
    """Check if UI knowledge is sufficient for capability."""
    # Hand interactions require UI knowledge
    if capability.tool == Tool.HAND:
        if capability.capability_id in ["hand.click", "hand.fill"]:
            if intent.ui_knowledge == UIKnowledge.UNKNOWN and not intent.target_uiref_id:
                return ConstraintResult(
                    passed=False,
                    rejection_reason=RejectionReason(
                        constraint_type="UI_UNKNOWN",
                        message="Hand interaction requires UI knowledge",
                        details={
                            "ui_knowledge": intent.ui_knowledge.value,
                            "has_uiref": bool(intent.target_uiref_id),
                        }
                    )
                )
    
    return ConstraintResult(passed=True)


async def _check_safety(
    intent: Intent,
    capability: Capability,
) -> ConstraintResult:
    """Check safety constraints."""
    try:
        from aria.core.safety import get_safety_gate
        
        safety_gate = get_safety_gate()
        
        # Check if action is safe
        is_safe = await safety_gate.check_action(
            action_type=capability.capability_id,
            parameters={},
            context={"domain": intent.domain},
        )
        
        if not is_safe:
            return ConstraintResult(
                passed=False,
                rejection_reason=RejectionReason(
                    constraint_type="SAFETY",
                    message=f"Capability {capability.capability_id} blocked by safety gate",
                    details={"capability": capability.capability_id}
                )
            )
    except ImportError:
        # Safety module not available
        pass
    
    return ConstraintResult(passed=True)
```
```

---

## گام ۵: Tool Activation Records

### پرامپت Codex

```
Create tool activation records in src/aria/routing/records.py:

```python
"""
Tool Activation Records for ETAC.

These records are artifacts that:
1. Enable "Why NOT?" inspector
2. Enable deterministic replay
3. Provide audit trail
"""

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field
from uuid import uuid4

from aria.utils.logging import get_logger
from aria.events.bus import get_event_bus

logger = get_logger(__name__)


class ToolActivationRecord(BaseModel):
    """
    Immutable record of a tool activation decision.
    
    This is the key artifact that makes ETAC auditable and replayable.
    """
    # Identity
    record_id: str = Field(default_factory=lambda: str(uuid4()))
    decision_id: str
    timestamp: datetime
    
    # Intent context
    intent_id: str
    intent_type: str
    intent_goal: str
    
    # Decision
    selected_tool: str | None
    selected_capability: str | None
    
    # Alternatives (tools that could have been selected)
    alternatives: list[dict] = Field(default_factory=list)
    
    # Rejections (tools that were rejected and why)
    rejections: dict[str, list[dict]] = Field(default_factory=dict)
    
    # Trace correlation
    trace_id: str | None = None
    step_id: str | None = None
    
    def get_rejection_reasons(self, tool: str) -> list[str]:
        """Get human-readable rejection reasons for a tool."""
        reasons = self.rejections.get(tool, [])
        return [r.get("message", "Unknown reason") for r in reasons]
    
    def was_tool_considered(self, tool: str) -> bool:
        """Check if a tool was considered (either selected or rejected)."""
        if self.selected_tool == tool:
            return True
        if tool in self.rejections:
            return True
        return any(alt.get("tool") == tool for alt in self.alternatives)
    
    def to_why_not_response(self, tool: str) -> dict[str, Any]:
        """
        Generate "Why NOT?" response for a specific tool.
        
        This is used by the Why NOT? Inspector (Phase 17).
        """
        if self.selected_tool == tool:
            return {
                "tool": tool,
                "status": "SELECTED",
                "reasons": [],
                "message": f"{tool} was selected for this intent",
            }
        
        if tool in self.rejections:
            reasons = self.rejections[tool]
            return {
                "tool": tool,
                "status": "REJECTED",
                "reasons": reasons,
                "message": f"{tool} was rejected: {'; '.join(r.get('message', '') for r in reasons)}",
            }
        
        for alt in self.alternatives:
            if alt.get("tool") == tool:
                return {
                    "tool": tool,
                    "status": "ALTERNATIVE",
                    "reasons": [],
                    "message": f"{tool} was considered but not selected (lower score)",
                }
        
        return {
            "tool": tool,
            "status": "NOT_APPLICABLE",
            "reasons": [],
            "message": f"{tool} was not considered for this intent type",
        }


class ActivationRecordStore:
    """
    Storage for Tool Activation Records.
    
    Enables querying and replay.
    """
    
    def __init__(self):
        self._records: dict[str, ToolActivationRecord] = {}
        self._by_trace: dict[str, list[str]] = {}  # trace_id -> record_ids
    
    async def store(self, record: ToolActivationRecord) -> None:
        """Store a record."""
        self._records[record.record_id] = record
        
        if record.trace_id:
            if record.trace_id not in self._by_trace:
                self._by_trace[record.trace_id] = []
            self._by_trace[record.trace_id].append(record.record_id)
        
        # Emit event
        try:
            bus = await get_event_bus()
            await bus.publish(
                topic="aria.routing",
                event_type="routing.decision_recorded",
                payload=record.model_dump(mode="json"),
                source="etac",
                trace_id=record.trace_id,
            )
        except Exception as e:
            logger.warning(f"Failed to emit routing event: {e}")
    
    def get(self, record_id: str) -> ToolActivationRecord | None:
        """Get a record by ID."""
        return self._records.get(record_id)
    
    def get_for_trace(self, trace_id: str) -> list[ToolActivationRecord]:
        """Get all records for a trace."""
        record_ids = self._by_trace.get(trace_id, [])
        return [self._records[rid] for rid in record_ids if rid in self._records]
    
    def get_rejections_for_tool(
        self,
        tool: str,
        limit: int = 100,
    ) -> list[tuple[ToolActivationRecord, list[dict]]]:
        """Get recent rejections for a specific tool."""
        results = []
        
        for record in list(self._records.values())[-limit:]:
            if tool in record.rejections:
                results.append((record, record.rejections[tool]))
        
        return results


# Singleton
_record_store: ActivationRecordStore | None = None


def get_record_store() -> ActivationRecordStore:
    """Get the activation record store."""
    global _record_store
    if _record_store is None:
        _record_store = ActivationRecordStore()
    return _record_store
```
```

---

## ✅ چک‌لیست تکمیل فاز ۱۶

- [ ] Intent schema تعریف شده با IntentType, UIKnowledge
- [ ] IntentBuilder برای ساخت intents
- [ ] Capability registry با همه capabilities
- [ ] ETACRouter با routing logic
- [ ] Constraint evaluators (Trust, Precondition, UI, Safety)
- [ ] RoutingDecision با selected/alternatives/rejections
- [ ] ToolActivationRecord برای audit trail
- [ ] ActivationRecordStore برای ذخیره‌سازی
- [ ] Integration با Brain (Brain → Intent → ETAC)
- [ ] Events برای routing decisions emit می‌شوند
- [ ] تست‌ها پاس می‌شوند

---

## 📎 خروجی‌های فاز

```
src/aria/routing/
├── __init__.py
├── intent.py             # Intent schema, IntentBuilder
├── capabilities.py       # Tool capabilities registry
├── router.py             # ETACRouter core logic
├── constraints.py        # Constraint evaluators
└── records.py            # ToolActivationRecord, store

src/aria/core/brain/
└── nodes/
    └── planner.py        # به‌روز شده - produces Intents

config/
└── routing.yaml          # Routing configuration
```

---

## 🔗 وابستگی‌ها

| این فاز | نیاز دارد به | فعال می‌کند |
|---------|-------------|------------|
| Phase 16 | Phase 15 (Trust Envelope) | Phase 17 (Why NOT?) |
| | | Phase 18 (Replay) |

---

## ➡️ فاز بعدی

[Phase 17: Why NOT? Inspector](phase-17-why-not-inspector.md) 🆕
