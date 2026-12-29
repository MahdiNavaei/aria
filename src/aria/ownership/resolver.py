"""Ownership Resolver — assigns ownership at failure detection time."""

from __future__ import annotations

from typing import Any

from aria.core.artifacts.schemas.failure import (
    FailureCategory,
    FailureRecord,
    FailureSource,
)
from aria.ownership.schema import (
    OWNERSHIP_MATRIX,
    OwnershipLayer,
    OwnershipRecord,
)
from aria.utils.logging import get_logger

logger = get_logger(__name__)

# Map failure categories to ownership layers
_CATEGORY_OWNER: dict[FailureCategory, OwnershipLayer] = {
    FailureCategory.UI_ELEMENT: OwnershipLayer.EXECUTION,
    FailureCategory.UI_STATE: OwnershipLayer.EXECUTION,
    FailureCategory.NETWORK: OwnershipLayer.INFRASTRUCTURE,
    FailureCategory.AUTHENTICATION: OwnershipLayer.INFRASTRUCTURE,
    FailureCategory.EXTERNAL_SERVICE: OwnershipLayer.INFRASTRUCTURE,
    FailureCategory.LOGIC: OwnershipLayer.BRAIN,
    FailureCategory.RESOURCE: OwnershipLayer.INFRASTRUCTURE,
    FailureCategory.PERMISSION: OwnershipLayer.POLICY,
    FailureCategory.TIMEOUT: OwnershipLayer.EXECUTION,
    FailureCategory.SAFETY: OwnershipLayer.POLICY,
    FailureCategory.UNKNOWN: OwnershipLayer.INFRASTRUCTURE,
}

_SOURCE_OWNER: dict[FailureSource, OwnershipLayer] = {
    FailureSource.EYE: OwnershipLayer.EXECUTION,
    FailureSource.HAND: OwnershipLayer.EXECUTION,
    FailureSource.BRAIN: OwnershipLayer.BRAIN,
    FailureSource.MEMORY: OwnershipLayer.INFRASTRUCTURE,
    FailureSource.SAFETY: OwnershipLayer.POLICY,
    FailureSource.EXTERNAL: OwnershipLayer.INFRASTRUCTURE,
    FailureSource.SYSTEM: OwnershipLayer.INFRASTRUCTURE,
}


class OwnershipResolver:
    """Resolve ownership for failure records."""

    def resolve(self, failure: FailureRecord, context: dict[str, Any] | None = None) -> OwnershipRecord:
        ctx = context or {}
        owner = self._determine_owner(failure, ctx)
        secondary = self._secondary_contributors(failure, ctx)
        matrix_entry = OWNERSHIP_MATRIX[owner]
        user_msg = self._make_user_message(owner, failure, ctx)

        record = OwnershipRecord(
            failure_id=failure.failure_id,
            owner=owner,
            secondary_contributors=secondary,
            task_id=ctx.get("task_id"),
            failure_type=failure.category.value,
            failure_context={"source": failure.source.value, "severity": failure.severity.value, "message": failure.error_message, **ctx},
            recovery_strategy=matrix_entry.recovery_strategy,
            user_message=user_msg,
        )
        logger.info("Ownership resolved", failure_id=failure.failure_id, owner=owner.value)
        return record

    def _determine_owner(self, failure: FailureRecord, ctx: dict[str, Any]) -> OwnershipLayer:
        # Explicit overrides from context
        if ctx.get("owner_override"):
            try:
                return OwnershipLayer(ctx["owner_override"])
            except ValueError as exc:
                logger.warning(
                    "Invalid ownership override ignored",
                    override=ctx.get("owner_override"),
                    error=str(exc),
                )

        # Category-based mapping (primary)
        owner = _CATEGORY_OWNER.get(failure.category)
        if owner:
            return owner

        # Source-based fallback
        return _SOURCE_OWNER.get(failure.source, OwnershipLayer.INFRASTRUCTURE)

    @staticmethod
    def _secondary_contributors(failure: FailureRecord, ctx: dict[str, Any]) -> list[OwnershipLayer]:
        contributors: list[OwnershipLayer] = []
        if ctx.get("ui_intent_invalid"):
            contributors.append(OwnershipLayer.UI)
        if ctx.get("model_instruction_unclear"):
            contributors.append(OwnershipLayer.MODEL)
        if ctx.get("policy_warning_ignored"):
            contributors.append(OwnershipLayer.POLICY)
        return contributors

    @staticmethod
    def _make_user_message(owner: OwnershipLayer, failure: FailureRecord, ctx: dict[str, Any]) -> str:
        tpl = OWNERSHIP_MATRIX[owner].user_message_template
        details = ctx.get("details", failure.error_message[:200])
        reason = ctx.get("reason", "safety constraints")
        try:
            return tpl.format(details=details, reason=reason)
        except KeyError:
            return tpl


_resolver: OwnershipResolver | None = None


def get_ownership_resolver() -> OwnershipResolver:
    global _resolver  # noqa: PLW0603
    if _resolver is None:
        _resolver = OwnershipResolver()
    return _resolver
