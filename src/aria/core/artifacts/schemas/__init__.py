"""Artifact schemas: execution traces, failure records."""

from __future__ import annotations

from aria.core.artifacts.schemas.failure import (
    FailureCategory,
    FailureCluster,
    FailureContext,
    FailureRecord,
    FailureSeverity,
    FailureSource,
    FailureTaxonomy,
    NetworkContext,
    UIElementContext,
)
from aria.core.artifacts.schemas.trace import (
    ExecutionTrace,
    ObservationSnapshot,
    ReplayConfiguration,
    StepInput,
    StepOutcome,
    StepOutput,
    StepRecord,
    TraceVersion,
)
from aria.core.artifacts.schemas.trace_store import TraceStore

__all__ = [
    "ExecutionTrace",
    "FailureCategory",
    "FailureCluster",
    "FailureContext",
    "FailureRecord",
    "FailureSeverity",
    "FailureSource",
    "FailureTaxonomy",
    "NetworkContext",
    "ObservationSnapshot",
    "ReplayConfiguration",
    "StepInput",
    "StepOutcome",
    "StepOutput",
    "StepRecord",
    "TraceStore",
    "TraceVersion",
    "UIElementContext",
]
