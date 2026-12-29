"""Windows UIRef resolution with scoped ambiguity handling."""

from __future__ import annotations

import time
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from aria.observability.windows.metrics import record_uiref_resolution
from aria.observability.windows.signals import emit_signal
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class ResolutionStrategy(str, Enum):
    """Locator strategies in fallback order."""

    ACCESSIBILITY_ID = "accessibility_id"
    AUTOMATION_ID = "automation_id"
    NAME = "name"
    CLASS_NAME = "class_name"


class ResolutionResult(BaseModel):
    """Result of UIRef resolution attempt."""

    success: bool
    element: Any | None = None
    strategy_used: ResolutionStrategy | None = None
    attempts: int = 0
    duration_ms: int = 0
    error: str | None = None
    confidence: float = 0.0
    requires_human: bool = False
    candidates: list[dict[str, Any]] = Field(default_factory=list)


class UIRefResolver:
    """Resolve UIRefs to concrete Windows elements."""

    STRATEGIES: tuple[ResolutionStrategy, ...] = (
        ResolutionStrategy.ACCESSIBILITY_ID,
        ResolutionStrategy.AUTOMATION_ID,
        ResolutionStrategy.NAME,
        ResolutionStrategy.CLASS_NAME,
    )

    def __init__(
        self,
        max_retries: int = 1,
        retry_delay_ms: int = 0,
        cache_ttl_seconds: int = 300,
    ) -> None:
        self._max_retries = 1 if max_retries <= 1 else 1
        self._retry_delay_ms = 0 if retry_delay_ms <= 0 else 0
        self._cache_ttl_seconds = max(1, cache_ttl_seconds)
        self._automation = None
        self._confidence_cache: dict[str, tuple[float, float]] = {}

    async def initialize(self) -> bool:
        """Initialize pywinauto desktop backend."""
        try:
            from pywinauto import Desktop  # noqa: PLC0415
        except Exception:  # noqa: BLE001
            logger.warning("pywinauto unavailable; windows UIRef resolution disabled")
            return False

        self._automation = Desktop(backend="uia")
        return True

    async def resolve(
        self,
        uiref: dict[str, Any],
        *,
        scope: dict[str, Any] | None = None,
    ) -> ResolutionResult:
        """Resolve one UIRef by trying multiple strategies."""
        if self._automation is None and not await self.initialize():
            return ResolutionResult(success=False, error="Windows automation unavailable")
        if not self._has_strict_scope(scope):
            return ResolutionResult(
                success=False,
                error="Desktop scope requires window_handle or window_pid",
                requires_human=True,
                confidence=0.2,
            )

        started = time.perf_counter()
        attempts = 1
        uiref_id = str(uiref.get("id") or uiref.get("uiref_id") or "unknown")
        base_confidence = self._base_confidence(uiref_id)
        for strategy in self.STRATEGIES:
            matched, candidates = self._try_strategy(strategy, uiref, scope=scope)
            if len(candidates) > 1:
                duration_ms = int((time.perf_counter() - started) * 1000)
                candidate_payload = [
                    {
                        "title": self._safe_window_text(item),
                        "handle": getattr(item, "handle", None),
                    }
                    for item in candidates[:8]
                ]
                emit_signal(
                    "uiref.resolution_ambiguous",
                    "UIRef matched multiple windows/elements",
                    details={
                        "uiref_id": uiref_id,
                        "strategy": strategy.value,
                        "candidate_count": len(candidates),
                    },
                    uiref_id=uiref_id,
                )
                record_uiref_resolution(False, strategy.value, duration_ms / 1000, confidence=base_confidence)
                return ResolutionResult(
                    success=False,
                    strategy_used=strategy,
                    attempts=attempts,
                    duration_ms=duration_ms,
                    error="Ambiguous UIRef resolution requires human disambiguation",
                    confidence=max(0.1, base_confidence * 0.6),
                    requires_human=True,
                    candidates=candidate_payload,
                )
            if matched is None:
                continue
            if not self._validate_element(matched):
                continue

            confidence = min(0.95, base_confidence + 0.05)
            self._update_confidence(uiref_id, confidence)
            duration_ms = int((time.perf_counter() - started) * 1000)
            emit_signal(
                "uiref.resolution_success",
                "UIRef resolved",
                details={
                    "uiref_id": uiref_id,
                    "strategy": strategy.value,
                    "attempts": attempts,
                    "duration_ms": duration_ms,
                    "confidence": confidence,
                },
                uiref_id=uiref_id,
            )
            record_uiref_resolution(True, strategy.value, duration_ms / 1000, confidence=confidence)
            return ResolutionResult(
                success=True,
                element=matched,
                strategy_used=strategy,
                attempts=attempts,
                duration_ms=duration_ms,
                confidence=confidence,
            )

        duration_ms = int((time.perf_counter() - started) * 1000)
        lowered_confidence = max(0.1, base_confidence * 0.75)
        self._update_confidence(uiref_id, lowered_confidence)
        emit_signal(
            "uiref.resolution_failed",
            "Failed to resolve UIRef",
            details={"uiref_id": uiref_id, "attempts": attempts},
            uiref_id=uiref_id,
        )
        record_uiref_resolution(False, "all", duration_ms / 1000, confidence=lowered_confidence)
        return ResolutionResult(
            success=False,
            attempts=attempts,
            duration_ms=duration_ms,
            error=f"Failed after {attempts} attempts",
            confidence=lowered_confidence,
        )

    @staticmethod
    def _has_strict_scope(scope: dict[str, Any] | None) -> bool:
        if not isinstance(scope, dict):
            return False
        return scope.get("window_handle") is not None or scope.get("window_pid") is not None

    def _try_strategy(
        self,
        strategy: ResolutionStrategy,
        uiref: dict[str, Any],
        *,
        scope: dict[str, Any] | None,
    ) -> tuple[Any | None, list[Any]]:  # noqa: ANN401
        if self._automation is None:
            return None, []
        criteria = self._strategy_criteria(strategy, uiref)
        if not criteria:
            return None, []

        scoped_criteria = {**criteria, **self._scope_criteria(scope)}
        windows = self._query_candidates(scoped_criteria)
        if not windows and criteria != scoped_criteria:
            windows = self._query_candidates(criteria)
        if len(windows) > 1:
            return None, windows
        if not windows:
            return None, []
        return windows[0], windows

    def _query_candidates(self, criteria: dict[str, Any]) -> list[Any]:  # noqa: ANN401
        if self._automation is None:
            return []
        try:
            return list(self._automation.windows(**criteria))
        except Exception:
            try:
                one = self._automation.window(**criteria)
            except Exception:
                return []
            return [one]

    @staticmethod
    def _strategy_criteria(strategy: ResolutionStrategy, uiref: dict[str, Any]) -> dict[str, Any]:
        if strategy == ResolutionStrategy.ACCESSIBILITY_ID:
            value = uiref.get("accessibility_id")
            return {"auto_id": value} if value else {}
        if strategy == ResolutionStrategy.AUTOMATION_ID:
            value = uiref.get("automation_id")
            return {"auto_id": value} if value else {}
        if strategy == ResolutionStrategy.NAME:
            value = uiref.get("name")
            return {"title": value} if value else {}
        if strategy == ResolutionStrategy.CLASS_NAME:
            value = uiref.get("class_name")
            return {"class_name": value} if value else {}
        return {}

    @staticmethod
    def _scope_criteria(scope: dict[str, Any] | None) -> dict[str, Any]:
        if not isinstance(scope, dict):
            return {}
        out: dict[str, Any] = {}
        if scope.get("window_handle") is not None:
            out["handle"] = scope.get("window_handle")
        if scope.get("window_pid") is not None:
            out["process"] = scope.get("window_pid")
        if scope.get("window_title"):
            out["title"] = scope.get("window_title")
        if scope.get("process_name"):
            out["process_name"] = scope.get("process_name")
        return out

    @staticmethod
    def _validate_element(element: Any) -> bool:
        try:
            return bool(element.exists() and element.is_visible() and element.is_enabled())
        except Exception:  # noqa: BLE001
            return False

    @staticmethod
    def _safe_window_text(element: Any) -> str:  # noqa: ANN401
        try:
            return str(element.window_text() or "")
        except Exception:
            return ""

    def _base_confidence(self, uiref_id: str) -> float:
        now = time.monotonic()
        current = self._confidence_cache.get(uiref_id)
        if current is None:
            return 0.8
        confidence, expires_at = current
        if expires_at <= now:
            self._confidence_cache.pop(uiref_id, None)
            return 0.8
        return max(0.1, min(0.95, confidence))

    def _update_confidence(self, uiref_id: str, confidence: float) -> None:
        expires_at = time.monotonic() + self._cache_ttl_seconds
        self._confidence_cache[uiref_id] = (max(0.1, min(0.95, confidence)), expires_at)
