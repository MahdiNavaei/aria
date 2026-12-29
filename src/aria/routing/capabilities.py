"""Tool capabilities registry for ETAC."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class Tool(str, Enum):
    """Available tools in ARIA."""

    EYE = "eye"
    HAND = "hand"
    CODER = "coder"
    MEMORY = "memory"
    BRAIN = "brain"


class CapabilityType(str, Enum):
    OBSERVE = "observe"
    INTERACT = "interact"
    GENERATE = "generate"
    RETRIEVE = "retrieve"


class RoutingCapability(BaseModel):
    """A capability a tool provides, with preconditions and cost."""

    capability_id: str
    tool: Tool
    capability_type: CapabilityType
    description: str

    preconditions: list[str] = Field(default_factory=list)
    postconditions: list[str] = Field(default_factory=list)

    estimated_latency_ms: int = 1000
    estimated_cost: float = 0.0
    min_trust_level: str = "low"


# ---------------------------------------------------------------------------
# Pre-defined capability registry
# ---------------------------------------------------------------------------

CAPABILITIES: dict[str, RoutingCapability] = {
    "eye.screenshot": RoutingCapability(
        capability_id="eye.screenshot",
        tool=Tool.EYE,
        capability_type=CapabilityType.OBSERVE,
        description="Capture current screen state",
        postconditions=["screenshot_captured"],
        estimated_latency_ms=500,
    ),
    "eye.analyze": RoutingCapability(
        capability_id="eye.analyze",
        tool=Tool.EYE,
        capability_type=CapabilityType.OBSERVE,
        description="Analyze screen with VLM",
        preconditions=["screenshot_captured"],
        postconditions=["ui_elements_detected", "page_understood"],
        estimated_latency_ms=3000,
    ),
    "eye.find_element": RoutingCapability(
        capability_id="eye.find_element",
        tool=Tool.EYE,
        capability_type=CapabilityType.OBSERVE,
        description="Find specific element using VLM",
        preconditions=["screenshot_captured"],
        postconditions=["element_located"],
        estimated_latency_ms=2000,
    ),
    "hand.click": RoutingCapability(
        capability_id="hand.click",
        tool=Tool.HAND,
        capability_type=CapabilityType.INTERACT,
        description="Click on UI element",
        preconditions=["element_located", "element_clickable"],
        postconditions=["element_clicked"],
        estimated_latency_ms=500,
        min_trust_level="medium",
    ),
    "hand.fill": RoutingCapability(
        capability_id="hand.fill",
        tool=Tool.HAND,
        capability_type=CapabilityType.INTERACT,
        description="Fill text into input field",
        preconditions=["element_located", "element_fillable"],
        postconditions=["text_entered"],
        estimated_latency_ms=1000,
        min_trust_level="medium",
    ),
    "hand.navigate": RoutingCapability(
        capability_id="hand.navigate",
        tool=Tool.HAND,
        capability_type=CapabilityType.INTERACT,
        description="Navigate to URL",
        postconditions=["page_navigated"],
        estimated_latency_ms=3000,
    ),
    "coder.generate_code": RoutingCapability(
        capability_id="coder.generate_code",
        tool=Tool.CODER,
        capability_type=CapabilityType.GENERATE,
        description="Generate code snippet",
        preconditions=["generation_prompt_provided"],
        postconditions=["code_generated"],
        estimated_latency_ms=5000,
        min_trust_level="medium",
    ),
    "coder.generate_text": RoutingCapability(
        capability_id="coder.generate_text",
        tool=Tool.CODER,
        capability_type=CapabilityType.GENERATE,
        description="Generate text content",
        preconditions=["generation_prompt_provided"],
        postconditions=["text_generated"],
        estimated_latency_ms=3000,
    ),
    "memory.retrieve_skill": RoutingCapability(
        capability_id="memory.retrieve_skill",
        tool=Tool.MEMORY,
        capability_type=CapabilityType.RETRIEVE,
        description="Retrieve matching skill from memory",
        postconditions=["skill_retrieved"],
        estimated_latency_ms=100,
    ),
    "memory.retrieve_uiref": RoutingCapability(
        capability_id="memory.retrieve_uiref",
        tool=Tool.MEMORY,
        capability_type=CapabilityType.RETRIEVE,
        description="Retrieve UIRef from semantic memory for element resolution",
        postconditions=["uiref_retrieved"],
        estimated_latency_ms=100,
    ),
}


def get_capability(capability_id: str) -> RoutingCapability | None:
    return CAPABILITIES.get(capability_id)


def get_capabilities_for_tool(tool: Tool) -> list[RoutingCapability]:
    return [c for c in CAPABILITIES.values() if c.tool == tool]


def get_capabilities_by_type(cap_type: CapabilityType) -> list[RoutingCapability]:
    return [c for c in CAPABILITIES.values() if c.capability_type == cap_type]
