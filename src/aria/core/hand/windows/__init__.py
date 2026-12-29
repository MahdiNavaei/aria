"""Windows interaction reliability helpers."""

from aria.core.hand.windows.action_executor import WindowsActionExecutor
from aria.core.hand.windows.reliability import (
    WindowsReliabilityAmbiguityError,
    WindowsReliabilityGuard,
    get_reliability_guard,
)
from aria.core.hand.windows.state_manager import WindowStateManager
from aria.core.hand.windows.uiref_resolver import ResolutionResult, ResolutionStrategy, UIRefResolver

__all__ = [
    "ResolutionResult",
    "ResolutionStrategy",
    "UIRefResolver",
    "WindowsActionExecutor",
    "WindowStateManager",
    "WindowsReliabilityAmbiguityError",
    "WindowsReliabilityGuard",
    "get_reliability_guard",
]
