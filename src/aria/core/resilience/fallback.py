"""Fallback registry for resilience."""

from __future__ import annotations

from typing import Any, Callable

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class FallbackRegistry:
    """Register and execute fallbacks."""

    def __init__(self) -> None:
        self._handlers: dict[str, Callable[..., Any]] = {}

    def register(self, name: str, handler: Callable[..., Any]) -> None:
        """Register fallback handler."""
        self._handlers[name] = handler
        logger.debug("Fallback registered", name=name)

    def get(self, name: str) -> Callable[..., Any] | None:
        return self._handlers.get(name)

    def execute(self, name: str, *args: Any, **kwargs: Any) -> Any:  # noqa: ANN401
        """Execute fallback if registered."""
        handler = self._handlers.get(name)
        if not handler:
            raise RuntimeError(f"No fallback registered for {name}")
        return handler(*args, **kwargs)


_registry: FallbackRegistry | None = None


def get_fallback_registry() -> FallbackRegistry:
    global _registry  # noqa: PLW0603
    if _registry is None:
        _registry = FallbackRegistry()
    return _registry
