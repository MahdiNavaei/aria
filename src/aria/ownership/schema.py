"""Failure Ownership Schema — layers, records, recovery strategies."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class OwnershipLayer(str, Enum):
    """The 7 ownership layers in ARIA."""

    USER = "user"
    UI = "ui"
    POLICY = "policy"
    BRAIN = "brain"
    MODEL = "model"
    EXECUTION = "execution"
    INFRASTRUCTURE = "infrastructure"


class RecoveryStrategy(str, Enum):
    ASK_CORRECTION = "ask_correction"
    BLOCK_AND_FIX = "block_and_fix"
    NO_RECOVERY = "no_recovery"
    REPLAN = "replan"
    DOWNGRADE_ROLLBACK = "downgrade_rollback"
    RETRY_FALLBACK = "retry_fallback"
    RESUME = "resume"


class OwnershipRecord(BaseModel):
    """Complete ownership record for a failure."""

    record_id: str = Field(default_factory=lambda: str(uuid4()))
    failure_id: str
    owner: OwnershipLayer
    secondary_contributors: list[OwnershipLayer] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    task_id: str | None = None
    failure_type: str = ""
    failure_context: dict[str, Any] = Field(default_factory=dict)
    recovery_strategy: RecoveryStrategy
    recovery_attempted: bool = False
    recovery_successful: bool | None = None
    final_state: str = "pending"
    user_message: str = ""


class OwnershipMatrixEntry(BaseModel):
    layer: OwnershipLayer
    examples: list[str]
    recovery_strategy: RecoveryStrategy
    user_message_template: str
    system_response: str


OWNERSHIP_MATRIX: dict[OwnershipLayer, OwnershipMatrixEntry] = {
    OwnershipLayer.USER: OwnershipMatrixEntry(
        layer=OwnershipLayer.USER,
        examples=["Incorrect resume uploaded", "Wrong job selected", "Manual override leading to rejection"],
        recovery_strategy=RecoveryStrategy.ASK_CORRECTION,
        user_message_template="Please correct: {details}",
        system_response="Detect, warn, log, allow correction",
    ),
    OwnershipLayer.UI: OwnershipMatrixEntry(
        layer=OwnershipLayer.UI,
        examples=["UI sends invalid intent", "UI hides critical HITL prompt"],
        recovery_strategy=RecoveryStrategy.BLOCK_AND_FIX,
        user_message_template="Action could not be performed due to interface constraints.",
        system_response="Reject intent, log contract violation, block execution",
    ),
    OwnershipLayer.POLICY: OwnershipMatrixEntry(
        layer=OwnershipLayer.POLICY,
        examples=["Action blocked by safety", "Trust level too low", "Policy conflict"],
        recovery_strategy=RecoveryStrategy.NO_RECOVERY,
        user_message_template="ARIA could not safely complete this action: {reason}",
        system_response="Explicit block, human-readable explanation",
    ),
    OwnershipLayer.BRAIN: OwnershipMatrixEntry(
        layer=OwnershipLayer.BRAIN,
        examples=["Invalid plan sequence", "Infinite loop detected", "Incorrect task decomposition"],
        recovery_strategy=RecoveryStrategy.REPLAN,
        user_message_template="ARIA could not reliably plan this task.",
        system_response="Abort plan, attempt replan, escalate to HITL if repeated",
    ),
    OwnershipLayer.MODEL: OwnershipMatrixEntry(
        layer=OwnershipLayer.MODEL,
        examples=["Hallucinated instruction", "Wrong reasoning chain", "Skill mismatch after model change"],
        recovery_strategy=RecoveryStrategy.DOWNGRADE_ROLLBACK,
        user_message_template="ARIA encountered a reasoning issue and stopped.",
        system_response="Confidence decay, skill quarantine, optional model rollback",
    ),
    OwnershipLayer.EXECUTION: OwnershipMatrixEntry(
        layer=OwnershipLayer.EXECUTION,
        examples=["Element not found", "Submit button failed", "Browser blocked"],
        recovery_strategy=RecoveryStrategy.RETRY_FALLBACK,
        user_message_template="The action could not be completed due to the target system.",
        system_response="Retry (bounded), fallback strategy, partial success reporting",
    ),
    OwnershipLayer.INFRASTRUCTURE: OwnershipMatrixEntry(
        layer=OwnershipLayer.INFRASTRUCTURE,
        examples=["Network down", "Disk full", "GPU OOM", "Process crash"],
        recovery_strategy=RecoveryStrategy.RESUME,
        user_message_template="ARIA encountered a system issue and will resume when available.",
        system_response="Suspend tasks, preserve state, resume on recovery",
    ),
}
