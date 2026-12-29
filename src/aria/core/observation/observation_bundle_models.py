from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class ObservationSignalRecord(BaseModel):
    key: str
    value: Any = None
    value_type: str = "unknown"
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    source_channel: str = "generic_runtime_state"
    freshness_ms: int | None = None
    observation_age_ms: int | None = None
    stability_class: str = "unknown"
    signal_version: str = "phase55.signal.v1"
    provenance: dict[str, Any] = Field(default_factory=dict)


class ObservationChannel(BaseModel):
    channel_type: str
    signals: list[ObservationSignalRecord] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    truncated: bool = False
    omitted_sections: list[str] = Field(default_factory=list)
    channel_fingerprint: str | None = None


class ObservationStabilitySummary(BaseModel):
    repeated_capture_count: int = 1
    consistency_score: float = Field(default=1.0, ge=0.0, le=1.0)
    changed_keys: list[str] = Field(default_factory=list)
    stable_keys: list[str] = Field(default_factory=list)
    unstable_keys: list[str] = Field(default_factory=list)
    stabilization_window_ms: int = 0
    convergence_verdict: str = "unknown"
    comparison_fingerprint: str | None = None


class ObservationBundle(BaseModel):
    bundle_id: str = Field(default_factory=lambda: f"obs_{uuid4().hex[:12]}")
    bundle_fingerprint: str | None = None
    schema_version: str = "phase55.observation_bundle.v1"
    environment_family: str = "generic"
    capture_timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    capture_sequence_index: int = 0
    attempt_index: int = 0
    source_context: dict[str, Any] = Field(default_factory=dict)
    channels: list[ObservationChannel] = Field(default_factory=list)
    stability_metadata: ObservationStabilitySummary | None = None
    compact_summary: dict[str, Any] | None = None
    verbose_diagnostics: dict[str, Any] | None = None
    truncation: dict[str, Any] = Field(default_factory=dict)
    omitted_sections: list[str] = Field(default_factory=list)
    redaction_mode: str = "standard"
    capture_policy_fingerprint: str | None = None
