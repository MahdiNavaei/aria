"""Tests for the Failure Ownership Model."""

from __future__ import annotations

import pytest

from aria.core.artifacts.schemas.failure import (
    FailureCategory,
    FailureContext,
    FailureRecord,
    FailureSeverity,
    FailureSource,
)
from aria.ownership.messaging import FailureMessenger
from aria.ownership.recovery import RecoveryHandler
from aria.ownership.resolver import OwnershipResolver
from aria.ownership.schema import (
    OWNERSHIP_MATRIX,
    OwnershipLayer,
    OwnershipRecord,
    RecoveryStrategy,
)


def _make_failure(
    category: FailureCategory = FailureCategory.UI_ELEMENT,
    source: FailureSource = FailureSource.HAND,
    msg: str = "Element not found",
) -> FailureRecord:
    return FailureRecord(
        category=category,
        severity=FailureSeverity.MEDIUM,
        source=source,
        error_type="Error",
        error_message=msg,
        context=FailureContext(trace_id="t1", step_id="s1", step_index=0, capability="web.click"),
    )


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------


def test_ownership_matrix_complete() -> None:
    for layer in OwnershipLayer:
        assert layer in OWNERSHIP_MATRIX


def test_ownership_record_defaults() -> None:
    rec = OwnershipRecord(failure_id="f1", owner=OwnershipLayer.EXECUTION, recovery_strategy=RecoveryStrategy.RETRY_FALLBACK)
    assert rec.recovery_attempted is False
    assert rec.final_state == "pending"


# ---------------------------------------------------------------------------
# Resolver
# ---------------------------------------------------------------------------


def test_resolve_ui_element_to_execution() -> None:
    resolver = OwnershipResolver()
    failure = _make_failure(FailureCategory.UI_ELEMENT, FailureSource.HAND)
    record = resolver.resolve(failure)
    assert record.owner == OwnershipLayer.EXECUTION


def test_resolve_safety_to_policy() -> None:
    resolver = OwnershipResolver()
    failure = _make_failure(FailureCategory.SAFETY, FailureSource.SAFETY)
    record = resolver.resolve(failure)
    assert record.owner == OwnershipLayer.POLICY


def test_resolve_permission_to_policy() -> None:
    resolver = OwnershipResolver()
    failure = _make_failure(FailureCategory.PERMISSION, FailureSource.SYSTEM)
    record = resolver.resolve(failure)
    assert record.owner == OwnershipLayer.POLICY


def test_resolve_network_to_infrastructure() -> None:
    resolver = OwnershipResolver()
    failure = _make_failure(FailureCategory.NETWORK, FailureSource.EXTERNAL)
    record = resolver.resolve(failure)
    assert record.owner == OwnershipLayer.INFRASTRUCTURE


def test_resolve_logic_to_brain() -> None:
    resolver = OwnershipResolver()
    failure = _make_failure(FailureCategory.LOGIC, FailureSource.BRAIN)
    record = resolver.resolve(failure)
    assert record.owner == OwnershipLayer.BRAIN


def test_resolve_with_override() -> None:
    resolver = OwnershipResolver()
    failure = _make_failure()
    record = resolver.resolve(failure, context={"owner_override": "model"})
    assert record.owner == OwnershipLayer.MODEL


def test_secondary_contributors() -> None:
    resolver = OwnershipResolver()
    failure = _make_failure()
    record = resolver.resolve(failure, context={"ui_intent_invalid": True, "model_instruction_unclear": True})
    assert OwnershipLayer.UI in record.secondary_contributors
    assert OwnershipLayer.MODEL in record.secondary_contributors


def test_user_message_generated() -> None:
    resolver = OwnershipResolver()
    failure = _make_failure()
    record = resolver.resolve(failure)
    assert len(record.user_message) > 0


# ---------------------------------------------------------------------------
# Recovery
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_recovery_retry_fallback() -> None:
    handler = RecoveryHandler()
    record = OwnershipRecord(failure_id="f1", owner=OwnershipLayer.EXECUTION, recovery_strategy=RecoveryStrategy.RETRY_FALLBACK)
    updated = await handler.attempt(record)
    assert updated.recovery_attempted is True
    assert updated.recovery_successful is True


@pytest.mark.asyncio
async def test_recovery_no_recovery_policy() -> None:
    handler = RecoveryHandler()
    record = OwnershipRecord(failure_id="f2", owner=OwnershipLayer.POLICY, recovery_strategy=RecoveryStrategy.NO_RECOVERY)
    updated = await handler.attempt(record)
    assert updated.recovery_successful is True
    assert updated.final_state == "recovered"


@pytest.mark.asyncio
async def test_recovery_ask_correction() -> None:
    handler = RecoveryHandler()
    record = OwnershipRecord(failure_id="f3", owner=OwnershipLayer.USER, recovery_strategy=RecoveryStrategy.ASK_CORRECTION)
    updated = await handler.attempt(record)
    assert updated.recovery_successful is True


@pytest.mark.asyncio
async def test_recovery_replan_stub() -> None:
    handler = RecoveryHandler()
    record = OwnershipRecord(failure_id="f4", owner=OwnershipLayer.BRAIN, recovery_strategy=RecoveryStrategy.REPLAN)
    updated = await handler.attempt(record)
    assert updated.recovery_attempted is True
    assert updated.final_state in {"recovered", "failed"}


# ---------------------------------------------------------------------------
# Messaging
# ---------------------------------------------------------------------------


def test_messenger_execution() -> None:
    messenger = FailureMessenger()
    msg = messenger.generate(OwnershipLayer.EXECUTION, {"message": "Button click failed"})
    assert len(msg) > 0


def test_messenger_policy() -> None:
    messenger = FailureMessenger()
    msg = messenger.generate(OwnershipLayer.POLICY, {"reason": "Trust level LOW"})
    assert "ARIA" in msg or "safely" in msg.lower()


def test_messenger_sanitizes_technical_terms() -> None:
    messenger = FailureMessenger()
    msg = messenger.generate(OwnershipLayer.MODEL, {"message": "LLM hallucinated"})
    assert "LLM" not in msg  # Should be replaced with "ARIA"


def test_messenger_infra() -> None:
    messenger = FailureMessenger()
    msg = messenger.generate(OwnershipLayer.INFRASTRUCTURE, {})
    assert "resume" in msg.lower() or "system" in msg.lower()
