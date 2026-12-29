"""Failure Ownership Manager - Integration class.

Wires FailureClassifier + OwnershipResolver + RecoveryHandler + FailureMessenger
into a single process_failure() pipeline with audit logging.
"""

from __future__ import annotations

from typing import Any

from aria.ownership.resolver import OwnershipResolver, get_ownership_resolver
from aria.ownership.recovery import RecoveryHandler, get_recovery_handler
from aria.ownership.messaging import FailureMessenger, get_failure_messenger
from aria.ownership.schema import OwnershipRecord
from aria.utils.audit import get_audit_logger
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class FailureOwnershipManager:
    """Main integration class for failure ownership pipeline.

    process_failure() flow:
    1. Resolve ownership (which layer owns this failure)
    2. Execute recovery strategy
    3. Generate user message
    4. Log to audit trail
    """

    def __init__(
        self,
        resolver: OwnershipResolver | None = None,
        recovery: RecoveryHandler | None = None,
        messenger: FailureMessenger | None = None,
    ) -> None:
        self._resolver = resolver or get_ownership_resolver()
        self._recovery = recovery or get_recovery_handler()
        self._messenger = messenger or get_failure_messenger()
        self._audit = get_audit_logger()

    async def process_failure(
        self,
        error: Exception | str,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Process a failure through the full ownership pipeline.

        Args:
            error: The error that occurred
            context: Additional context (component, domain, trace_id, etc.)

        Returns:
            Dict with ownership record, recovery result, and user message.
        """
        ctx = context or {}
        error_str = str(error)
        component = ctx.get("component", "unknown")

        # Step 1: Resolve ownership
        record = self._resolver.resolve(error_str, component, ctx)
        logger.info(
            "Failure ownership resolved",
            owner=record.owner_layer.value,
            strategy=record.recovery_strategy.value,
        )

        # Step 2: Execute recovery
        recovery_result = await self._recovery.execute(
            record.recovery_strategy.value,
            error_str,
            ctx,
        )

        # Step 3: Generate user message
        user_message = self._messenger.generate_message(
            record,
            recovery_result.get("success", False),
        )

        # Step 4: Audit log
        self._audit.log_ownership(
            failure_id=record.record_id,
            owner_layer=record.owner_layer.value,
            recovery_strategy=record.recovery_strategy.value,
            resolved=recovery_result.get("success", False),
            details={
                "error": error_str[:200],
                "component": component,
                "user_message": user_message[:200],
            },
        )

        return {
            "ownership": record.to_dict() if hasattr(record, "to_dict") else str(record),
            "recovery": recovery_result,
            "user_message": user_message,
            "resolved": recovery_result.get("success", False),
        }


# Singleton
_manager: FailureOwnershipManager | None = None


def get_failure_ownership_manager() -> FailureOwnershipManager:
    global _manager  # noqa: PLW0603
    if _manager is None:
        _manager = FailureOwnershipManager()
    return _manager
