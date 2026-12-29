"""Hand component exports."""

from __future__ import annotations

from typing import Any

from aria.core.hand.capability import Capability, CapabilityAdapter, CapabilityCategory, CapabilityResult
from aria.core.schemas.execution import (
    CapabilityCall,
    ErrorCategory,
    ExecutionConfig,
    ExecutionContext,
    ExecutionError,
    ExecutionResult,
    Observation,
    UnifiedFailureType,
)

__all__ = [
    "BrowserAdapter",
    "Capability",
    "CapabilityAdapter",
    "CapabilityCall",
    "CapabilityCategory",
    "CapabilityResult",
    "DesktopAdapter",
    "ErrorCategory",
    "ExecutionConfig",
    "ExecutionContext",
    "ExecutionError",
    "ExecutionResult",
    "FormFiller",
    "Hand",
    "HandExecutor",
    "MLAdapter",
    "Observation",
    "UnifiedFailureType",
    "UIRefResolver",
    "build_execution_result_from_capability_result",
    "categorize_error",
    "build_execution_evidence_pack",
    "ensure_evidence_pack",
    "get_remote_runner_gateway",
    "get_sandbox_enforcer",
    "get_tool_trust_registry",
    "get_hand",
    "get_hand_executor",
    "get_uiref_resolver",
]


def __getattr__(name: str) -> Any:  # noqa: ANN401, pragma: no cover - lazy imports
    if name == "BrowserAdapter":
        from aria.adapters.browser import BrowserAdapter  # noqa: PLC0415

        return BrowserAdapter
    if name == "FormFiller":
        from aria.adapters.browser import FormFiller  # noqa: PLC0415

        return FormFiller
    if name == "DesktopAdapter":
        from aria.adapters.desktop import DesktopAdapter  # noqa: PLC0415

        return DesktopAdapter
    if name == "MLAdapter":
        from aria.adapters.ml import MLAdapter  # noqa: PLC0415

        return MLAdapter
    if name == "Hand":
        from aria.core.hand.hand import Hand  # noqa: PLC0415

        return Hand
    if name == "HandExecutor":
        from aria.core.hand.executor import HandExecutor  # noqa: PLC0415

        return HandExecutor
    if name == "get_hand":
        from aria.core.hand.hand import get_hand  # noqa: PLC0415

        return get_hand
    if name == "get_hand_executor":
        from aria.core.hand.executor import get_hand_executor  # noqa: PLC0415

        return get_hand_executor
    if name == "UIRefResolver":
        from aria.core.hand.uiref_resolver import UIRefResolver  # noqa: PLC0415

        return UIRefResolver
    if name == "get_uiref_resolver":
        from aria.core.hand.uiref_resolver import get_uiref_resolver  # noqa: PLC0415

        return get_uiref_resolver
    if name == "build_execution_result_from_capability_result":
        from aria.core.hand.contracts import build_execution_result_from_capability_result  # noqa: PLC0415

        return build_execution_result_from_capability_result
    if name == "categorize_error":
        from aria.core.hand.contracts import categorize_error  # noqa: PLC0415

        return categorize_error
    if name == "build_execution_evidence_pack":
        from aria.core.hand.evidence_pack import build_execution_evidence_pack  # noqa: PLC0415

        return build_execution_evidence_pack
    if name == "ensure_evidence_pack":
        from aria.core.hand.evidence_pack import ensure_evidence_pack  # noqa: PLC0415

        return ensure_evidence_pack
    if name == "get_sandbox_enforcer":
        from aria.core.hand.sandbox import get_sandbox_enforcer  # noqa: PLC0415

        return get_sandbox_enforcer
    if name == "get_tool_trust_registry":
        from aria.core.hand.trust_score import get_tool_trust_registry  # noqa: PLC0415

        return get_tool_trust_registry
    if name == "get_remote_runner_gateway":
        from aria.core.hand.remote_runner import get_remote_runner_gateway  # noqa: PLC0415

        return get_remote_runner_gateway
    raise AttributeError(name)
