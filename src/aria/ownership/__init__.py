"""Failure Ownership Model for ARIA."""

from __future__ import annotations

from aria.ownership.messaging import FailureMessenger, get_failure_messenger
from aria.ownership.recovery import RecoveryHandler, get_recovery_handler
from aria.ownership.resolver import OwnershipResolver, get_ownership_resolver
from aria.ownership.schema import (
    OWNERSHIP_MATRIX,
    OwnershipLayer,
    OwnershipRecord,
    RecoveryStrategy,
)

__all__ = [
    "FailureMessenger",
    "OWNERSHIP_MATRIX",
    "OwnershipLayer",
    "OwnershipRecord",
    "OwnershipResolver",
    "RecoveryHandler",
    "RecoveryStrategy",
    "get_failure_messenger",
    "get_ownership_resolver",
    "get_recovery_handler",
]
