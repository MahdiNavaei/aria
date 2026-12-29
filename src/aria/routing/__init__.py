"""ETAC — Explicit Tool Activation Contract routing."""

from __future__ import annotations

from aria.routing.capabilities import (
    CAPABILITIES,
    CapabilityType,
    RoutingCapability,
    Tool,
    get_capabilities_by_type,
    get_capabilities_for_tool,
    get_capability,
)
from aria.routing.intent import Intent, IntentBuilder, IntentType, UIKnowledge
from aria.routing.records import ActivationRecordStore, ToolActivationRecord, get_record_store
from aria.routing.router import ETACRouter, RoutingDecision, get_router, route_intent

__all__ = [
    "CAPABILITIES",
    "ActivationRecordStore",
    "CapabilityType",
    "ETACRouter",
    "Intent",
    "IntentBuilder",
    "IntentType",
    "RoutingCapability",
    "RoutingDecision",
    "Tool",
    "ToolActivationRecord",
    "UIKnowledge",
    "get_capabilities_by_type",
    "get_capabilities_for_tool",
    "get_capability",
    "get_record_store",
    "get_router",
    "route_intent",
]
