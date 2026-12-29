"""Recovery Handler — executes recovery based on ownership strategy."""

from __future__ import annotations

from typing import Any

from aria.ownership.schema import OwnershipRecord, RecoveryStrategy
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class RecoveryHandler:
    """Execute recovery strategy for an ownership record."""

    async def attempt(self, record: OwnershipRecord, context: dict[str, Any] | None = None) -> OwnershipRecord:
        record.recovery_attempted = True
        ctx = context or {}

        handlers = {
            RecoveryStrategy.ASK_CORRECTION: self._ask_correction,
            RecoveryStrategy.BLOCK_AND_FIX: self._block_and_fix,
            RecoveryStrategy.NO_RECOVERY: self._no_recovery,
            RecoveryStrategy.REPLAN: self._replan,
            RecoveryStrategy.DOWNGRADE_ROLLBACK: self._downgrade,
            RecoveryStrategy.RETRY_FALLBACK: self._retry,
            RecoveryStrategy.RESUME: self._resume,
        }

        handler = handlers.get(record.recovery_strategy)
        success = await handler(record, ctx) if handler else False

        record.recovery_successful = success
        record.final_state = "recovered" if success else "failed"
        logger.info("Recovery completed", failure_id=record.failure_id, strategy=record.recovery_strategy.value, success=success)
        return record

    async def _ask_correction(self, record: OwnershipRecord, ctx: dict[str, Any]) -> bool:
        # In production: trigger HITL for user correction
        return True

    async def _block_and_fix(self, record: OwnershipRecord, ctx: dict[str, Any]) -> bool:
        return True  # UI layer must fix

    async def _no_recovery(self, record: OwnershipRecord, ctx: dict[str, Any]) -> bool:
        return True  # Policy blocks are successes by design

    async def _replan(self, record: OwnershipRecord, ctx: dict[str, Any]) -> bool:
        # In production: abort current plan, attempt replan
        return False  # Stub — needs Brain integration

    async def _downgrade(self, record: OwnershipRecord, ctx: dict[str, Any]) -> bool:
        # In production: confidence decay, skill quarantine
        try:
            from aria.core.trust import get_trust_envelope  # noqa: PLC0415
            envelope = get_trust_envelope()
            await envelope.record_failure("high")
            return True
        except Exception:  # noqa: BLE001
            return False

    async def _retry(self, record: OwnershipRecord, ctx: dict[str, Any]) -> bool:
        max_retries = ctx.get("max_retries", 3)
        # Stub: bounded retry (actual retry done by executor)
        return max_retries > 0

    async def _resume(self, record: OwnershipRecord, ctx: dict[str, Any]) -> bool:
        # In production: suspend tasks, preserve state
        return True


_handler: RecoveryHandler | None = None


def get_recovery_handler() -> RecoveryHandler:
    global _handler  # noqa: PLW0603
    if _handler is None:
        _handler = RecoveryHandler()
    return _handler
