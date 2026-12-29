"""Rule-based failure classifier (no ML, deterministic)."""

from __future__ import annotations

import hashlib
import re
from typing import Any

from aria.core.artifacts.schemas.failure import (
    FailureCategory,
    FailureContext,
    FailureRecord,
    FailureSeverity,
    FailureSource,
    NetworkContext,
    UIElementContext,
)
from aria.utils.logging import get_logger

logger = get_logger(__name__)

_CAT_PATTERNS: dict[FailureCategory, list[str]] = {
    FailureCategory.UI_ELEMENT: [r"element not found", r"cannot locate", r"click.*failed", r"element.*not visible", r"uiref"],
    FailureCategory.UI_STATE: [r"invalid.*state", r"unexpected.*state", r"state.*mismatch"],
    FailureCategory.NETWORK: [r"timeout", r"connection.*refused", r"network.*error", r"dns.*failed", r"ssl.*error"],
    FailureCategory.AUTHENTICATION: [r"unauthorized", r"forbidden", r"auth.*fail"],
    FailureCategory.EXTERNAL_SERVICE: [r"external.*error", r"api.*unreachable", r"service.*unavailable"],
    FailureCategory.LOGIC: [r"assertion", r"logic.*error", r"unexpected.*result"],
    FailureCategory.RESOURCE: [r"out of memory", r"disk.*full", r"resource.*exhausted"],
    FailureCategory.PERMISSION: [r"permission.*denied", r"access.*denied"],
    FailureCategory.TIMEOUT: [r"timed out", r"deadline.*exceeded", r"timeout.*waiting"],
    FailureCategory.SAFETY: [r"safety.*block", r"policy.*block", r"blocked by safety"],
}

_SRC_PATTERNS: dict[FailureSource, list[str]] = {
    FailureSource.EYE: [r"eye\.", r"vlm", r"screenshot", r"vision"],
    FailureSource.HAND: [r"hand\.", r"click", r"type", r"automation", r"desktop"],
    FailureSource.BRAIN: [r"brain\.", r"planner", r"executor"],
    FailureSource.MEMORY: [r"memory\.", r"recall", r"store"],
    FailureSource.SAFETY: [r"safety", r"policy"],
    FailureSource.EXTERNAL: [r"external", r"api\.", r"http"],
    FailureSource.SYSTEM: [r"system", r"os\.", r"process"],
}


class FailureClassifier:
    """Classify failures by category, severity, and source using regex rules."""

    def classify(
        self,
        error_message: str,
        error_type: str = "Error",
        stack_trace: str | None = None,
        context: dict[str, Any] | None = None,
        component: str | None = None,
    ) -> FailureRecord:
        ctx = context or {}
        combined = f"{error_message} {stack_trace or ''}".lower()

        category = self._detect_category(combined)
        source = self._detect_source(combined, component)
        severity = self._detect_severity(error_message, category)

        fc = FailureContext(
            trace_id=ctx.get("trace_id", ""),
            step_id=ctx.get("step_id", ""),
            step_index=ctx.get("step_index", 0),
            capability=ctx.get("capability", component or "unknown"),
            page_url=ctx.get("page_url"),
            ui_context=UIElementContext(uiref_id=ctx.get("uiref_id"), locator_type=ctx.get("locator_type")) if category == FailureCategory.UI_ELEMENT else None,
            network_context=NetworkContext(url=ctx.get("url"), status_code=ctx.get("status_code")) if category == FailureCategory.NETWORK else None,
        )

        record = FailureRecord(
            category=category,
            severity=severity,
            source=source,
            error_type=error_type,
            error_message=error_message,
            stack_trace=stack_trace,
            context=fc,
        )
        record.compute_signature()

        logger.info("Failure classified", category=category.value, severity=severity.value, source=source.value)
        return record

    @staticmethod
    def _detect_category(text: str) -> FailureCategory:
        for cat, patterns in _CAT_PATTERNS.items():
            for p in patterns:
                if re.search(p, text, re.IGNORECASE):
                    return cat
        return FailureCategory.UNKNOWN

    @staticmethod
    def _detect_source(text: str, component: str | None) -> FailureSource:
        # Direct component name match first
        if component:
            comp_lower = component.lower()
            for src in FailureSource:
                if src.value == comp_lower:
                    return src
        search = f"{component or ''} {text}".lower()
        for src, patterns in _SRC_PATTERNS.items():
            for p in patterns:
                if re.search(p, search, re.IGNORECASE):
                    return src
        return FailureSource.SYSTEM

    @staticmethod
    def _detect_severity(msg: str, category: FailureCategory) -> FailureSeverity:
        low = msg.lower()
        if any(w in low for w in ("fatal", "crash", "unrecoverable", "critical")):
            return FailureSeverity.CRITICAL
        if category in (FailureCategory.PERMISSION, FailureCategory.SAFETY):
            return FailureSeverity.HIGH
        if any(w in low for w in ("warning", "retry", "temporary")):
            return FailureSeverity.LOW
        return FailureSeverity.MEDIUM


def classify_failure(error_message: str, **kwargs: Any) -> FailureRecord:
    return FailureClassifier().classify(error_message, **kwargs)
