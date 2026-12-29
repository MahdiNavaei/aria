"""Windows reliability guard with trust and failure integration."""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Any, AsyncGenerator

from aria.core.hand.windows.state_manager import WindowStateManager
from aria.core.trust.envelope import get_trust_envelope
from aria.core.trust.integration import get_trust_gate
from aria.failures import get_analyzer
from aria.utils.logging import get_logger

from aria.core.hand.windows.uiref_resolver import UIRefResolver

logger = get_logger(__name__)


class WindowsReliabilityAmbiguityError(RuntimeError):
    """Raised when reliable desktop execution requires human disambiguation."""

    def __init__(self, message: str, *, candidates: list[dict[str, Any]] | None = None) -> None:
        super().__init__(message)
        self.candidates = candidates or []


class WindowsReliabilityGuard:
    """Wrap desktop operations with trust checks and failure recording."""

    def __init__(self) -> None:
        self._resolver = UIRefResolver()
        self._state_manager = WindowStateManager()
        self._trust_gate = get_trust_gate()
        self._trust_envelope = get_trust_envelope()
        self._failure_analyzer = get_analyzer()
        self._initialized = False

    async def initialize(self) -> bool:
        """Initialize dependencies."""
        self._initialized = await self._resolver.initialize()
        return self._initialized

    @asynccontextmanager
    async def reliable_action(
        self,
        action_name: str,
        *,
        capability: str = "desktop.ui.action",
        parameters: dict[str, Any] | None = None,
        uiref: dict[str, Any] | None = None,
        scope: dict[str, Any] | None = None,
        error_category: str | None = None,
        trace_id: str | None = None,
        session_id: str | None = None,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """Context manager around one reliable action execution."""
        started_at = datetime.now(UTC)
        context = {"element": None, "success": False}

        allowed, reason = await self._trust_gate.check_execution(
            capability,
            dict(parameters or {}),
            {
                "trace_id": trace_id,
                "session_id": session_id,
                "domain": "desktop",
                "error_category": error_category,
            },
        )
        if not allowed:
            raise PermissionError(reason or "Blocked by trust constraints")

        try:
            if uiref:
                resolution = await self._resolver.resolve(uiref, scope=scope)
                if bool(getattr(resolution, "requires_human", False)):
                    raise WindowsReliabilityAmbiguityError(
                        resolution.error or "UIRef ambiguity requires human selection",
                        candidates=getattr(resolution, "candidates", []) or [],
                    )
                if not resolution.success:
                    raise ValueError(resolution.error or "UIRef resolution failed")
                context["element"] = resolution.element

            window = context["element"] if context["element"] is not None else None
            if window is not None and hasattr(window, "set_focus"):
                await self._state_manager.ensure_foreground(window)
            await self._state_manager.wait_for_idle(timeout_ms=500)
            yield context
            context["success"] = True
            await self._state_manager.wait_for_idle(timeout_ms=350)
            await self._trust_envelope.record_success()

        except Exception as exc:
            severity = "high" if str(error_category or "").lower() in {"permission", "trust_blocked"} else "medium"
            await self._trust_envelope.record_failure(severity)
            await self._failure_analyzer.record_failure(
                error_message=str(exc),
                component="windows.reliability",
                context={
                    "action": action_name,
                    "trace_id": trace_id,
                    "session_id": session_id,
                    "uiref": uiref,
                    "scope": scope,
                    "error_category": error_category,
                },
            )
            raise
        finally:
            duration = (datetime.now(UTC) - started_at).total_seconds()
            logger.debug(
                "Windows action finished",
                action=action_name,
                success=context["success"],
                duration_s=duration,
            )


_guard: WindowsReliabilityGuard | None = None


def get_reliability_guard() -> WindowsReliabilityGuard:
    """Return singleton reliability guard."""
    global _guard  # noqa: PLW0603
    if _guard is None:
        _guard = WindowsReliabilityGuard()
    return _guard
