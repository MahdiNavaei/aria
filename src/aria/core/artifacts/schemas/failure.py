"""Failure record schema for taxonomy and clustering."""

from __future__ import annotations

import hashlib
import re
from datetime import UTC, datetime
from enum import Enum
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field


class FailureCategory(str, Enum):
    UI_ELEMENT = "ui_element"
    UI_STATE = "ui_state"
    NETWORK = "network"
    AUTHENTICATION = "authentication"
    EXTERNAL_SERVICE = "external_service"
    LOGIC = "logic"
    RESOURCE = "resource"
    PERMISSION = "permission"
    TIMEOUT = "timeout"
    SAFETY = "safety"
    UNKNOWN = "unknown"


class FailureSeverity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class FailureSource(str, Enum):
    EYE = "eye"
    HAND = "hand"
    BRAIN = "brain"
    MEMORY = "memory"
    SAFETY = "safety"
    EXTERNAL = "external"
    SYSTEM = "system"


# ------------------------------------------------------------------
# Context models
# ------------------------------------------------------------------


class UIElementContext(BaseModel):
    uiref_id: str | None = None
    locator_type: str | None = None
    locator_value: str | None = None
    expected_state: str | None = None
    actual_state: str | None = None
    screenshot_ref: str | None = None
    element_visible: bool | None = None
    element_enabled: bool | None = None
    element_in_viewport: bool | None = None


class NetworkContext(BaseModel):
    url: str | None = None
    method: str | None = None
    status_code: int | None = None
    response_time_ms: int | None = None
    error_message: str | None = None


class FailureContext(BaseModel):
    """Complete context at the time of failure."""

    trace_id: str
    step_id: str
    step_index: int
    capability: str

    page_url: str | None = None
    page_title: str | None = None
    active_window: str | None = None

    ui_context: UIElementContext | None = None
    network_context: NetworkContext | None = None

    input_parameters: dict[str, Any] = Field(default_factory=dict)

    trust_level: str | None = None
    retry_count: int = 0
    time_in_step_ms: int | None = None


# ------------------------------------------------------------------
# Core models
# ------------------------------------------------------------------


class FailureRecord(BaseModel):
    """Complete record of a failure."""

    failure_id: str = Field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))

    category: FailureCategory
    severity: FailureSeverity
    source: FailureSource

    error_type: str
    error_message: str
    error_code: str | None = None
    stack_trace: str | None = None

    context: FailureContext

    was_recovered: bool = False
    recovery_action: str | None = None
    recovery_success: bool | None = None

    cluster_id: str | None = None
    signature: str | None = None

    user_notified: bool = False
    user_feedback: str | None = None

    def compute_signature(self) -> str:
        normalized = re.sub(r"\b\d+\b", "N", self.error_message)
        normalized = re.sub(r"\b[a-f0-9-]{36}\b", "UUID", normalized)
        normalized = re.sub(r"https?://[^\s]+", "URL", normalized)
        parts = [
            self.category.value,
            self.source.value,
            self.error_type,
            self.context.capability,
            normalized[:100],
        ]
        self.signature = hashlib.sha256("|".join(parts).encode()).hexdigest()[:16]
        return self.signature


class FailureCluster(BaseModel):
    """A cluster of similar failures."""

    cluster_id: str = Field(default_factory=lambda: str(uuid4()))
    signature: str

    category: FailureCategory
    source: FailureSource

    representative_failure_id: str
    representative_message: str

    failure_count: int = 0
    first_seen: datetime
    last_seen: datetime

    affected_traces: list[str] = Field(default_factory=list)
    affected_domains: list[str] = Field(default_factory=list)

    is_resolved: bool = False
    resolution_notes: str | None = None
    resolved_at: datetime | None = None

    trend: Literal["increasing", "stable", "decreasing"] = "stable"

    def add_failure(self, failure: FailureRecord) -> None:
        self.failure_count += 1
        self.last_seen = failure.timestamp
        if failure.context.trace_id not in self.affected_traces:
            self.affected_traces.append(failure.context.trace_id)
        domain = failure.context.capability.split(".")[0]
        if domain not in self.affected_domains:
            self.affected_domains.append(domain)


class FailureTaxonomy(BaseModel):
    """Complete failure taxonomy with auto-clustering."""

    clusters: dict[str, FailureCluster] = Field(default_factory=dict)
    unclustered: list[str] = Field(default_factory=list)
    total_failures: int = 0
    cluster_count: int = 0

    def add_failure(self, failure: FailureRecord) -> FailureCluster:
        signature = failure.compute_signature()
        if signature in self.clusters:
            cluster = self.clusters[signature]
            cluster.add_failure(failure)
        else:
            cluster = FailureCluster(
                signature=signature,
                category=failure.category,
                source=failure.source,
                representative_failure_id=failure.failure_id,
                representative_message=failure.error_message,
                first_seen=failure.timestamp,
                last_seen=failure.timestamp,
                failure_count=1,
            )
            self.clusters[signature] = cluster
            self.cluster_count += 1
        failure.cluster_id = cluster.cluster_id
        self.total_failures += 1
        return cluster

    def get_top_clusters(
        self,
        limit: int = 10,
        category: FailureCategory | None = None,
    ) -> list[FailureCluster]:
        items = list(self.clusters.values())
        if category:
            items = [c for c in items if c.category == category]
        return sorted(items, key=lambda c: c.failure_count, reverse=True)[:limit]

    def get_unresolved(self) -> list[FailureCluster]:
        return [c for c in self.clusters.values() if not c.is_resolved]
