"""Persistent trust scoring registry for tool/MCP integrations (Phase5)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
import json
from pathlib import Path
from threading import Lock
from typing import Any

from pydantic import BaseModel, Field

from aria.config import get_settings


class TrustHistoryEntry(BaseModel):
    """Immutable trust history entry."""

    timestamp: str
    score: float
    reason: str
    run_id: str | None = None
    step_id: str | None = None


class TrustRecord(BaseModel):
    """Persisted trust record for one tool version."""

    tool_id: str
    mcp_server: str
    version: str = "unknown"
    score: float
    last_audit_at: str
    evidence_quality: float = 1.0
    runtime_error_rate: float = 0.0
    signed_artifacts: bool = False
    sbom_verified: bool = False
    history: list[TrustHistoryEntry] = Field(default_factory=list)


@dataclass(slots=True)
class TrustResolution:
    """Resolution output used for enforcement."""

    trust_score: float
    tier: str
    requires_confirmation: bool
    requires_judge: bool
    reason_code: str


class ToolTrustRegistry:
    """File-backed trust registry with deterministic updates."""

    def __init__(self, registry_path: str | None = None) -> None:
        cfg = get_settings().tooling_execution.trust
        self._path = Path(registry_path or cfg.registry_path)
        self._unknown_default = float(cfg.unknown_default_score)
        self._low_threshold = float(cfg.low_threshold)
        self._medium_threshold = float(cfg.medium_threshold)
        self._history_limit = max(int(cfg.history_limit), 5)
        self._medium_requires_confirmation_on_high_risk = bool(cfg.medium_requires_confirmation_on_high_risk)
        self._low_requires_judge_on_high_risk = bool(cfg.low_requires_judge_on_high_risk)
        self._lock = Lock()

    def resolve(
        self,
        *,
        tool_id: str,
        mcp_server: str,
        high_risk: bool,
        metadata: dict[str, Any] | None = None,
    ) -> TrustResolution:
        record = self.get(tool_id=tool_id, mcp_server=mcp_server)
        score = self._unknown_default if record is None else float(record.score)
        meta = dict(metadata or {})

        signed = bool(meta.get("signed_artifacts", record.signed_artifacts if record else False))
        sbom = bool(meta.get("sbom_verified", record.sbom_verified if record else False))
        evidence_quality = float(meta.get("evidence_quality", record.evidence_quality if record else 1.0))
        runtime_error_rate = float(meta.get("runtime_error_rate", record.runtime_error_rate if record else 0.0))

        adjusted = score
        if not signed:
            adjusted -= 0.15
        if not sbom:
            adjusted -= 0.10
        if evidence_quality < 0.8:
            adjusted -= 0.10
        if runtime_error_rate > 0.2:
            adjusted -= 0.10
        adjusted = max(0.0, min(1.0, adjusted))

        tier = "high"
        if adjusted < self._low_threshold:
            tier = "low"
        elif adjusted < self._medium_threshold:
            tier = "medium"

        requires_confirmation = tier == "low"
        requires_judge = tier == "low" and high_risk and self._low_requires_judge_on_high_risk
        if tier == "medium" and high_risk and self._medium_requires_confirmation_on_high_risk:
            requires_confirmation = True

        reason_code = "trust_high"
        if tier == "low":
            reason_code = "trust_low_requires_guard"
        elif tier == "medium":
            reason_code = "trust_medium_limited"

        return TrustResolution(
            trust_score=adjusted,
            tier=tier,
            requires_confirmation=requires_confirmation,
            requires_judge=requires_judge,
            reason_code=reason_code,
        )

    def get(self, *, tool_id: str, mcp_server: str) -> TrustRecord | None:
        payload = self._read_all()
        key = self._key(tool_id=tool_id, mcp_server=mcp_server)
        raw = payload.get(key)
        if not isinstance(raw, dict):
            return None
        return TrustRecord.model_validate(raw)

    def upsert(
        self,
        *,
        tool_id: str,
        mcp_server: str,
        score: float,
        reason: str,
        version: str = "unknown",
        run_id: str | None = None,
        step_id: str | None = None,
        signed_artifacts: bool = False,
        sbom_verified: bool = False,
        evidence_quality: float = 1.0,
        runtime_error_rate: float = 0.0,
    ) -> TrustRecord:
        now = datetime.now(UTC).isoformat()
        key = self._key(tool_id=tool_id, mcp_server=mcp_server)
        payload = self._read_all()
        existing = payload.get(key) if isinstance(payload.get(key), dict) else None
        history: list[dict[str, Any]] = []
        if isinstance(existing, dict):
            old_history = existing.get("history")
            if isinstance(old_history, list):
                history = [item for item in old_history if isinstance(item, dict)]
        history.append(
            TrustHistoryEntry(
                timestamp=now,
                score=max(0.0, min(1.0, float(score))),
                reason=str(reason),
                run_id=run_id,
                step_id=step_id,
            ).model_dump(mode="json"),
        )
        history = history[-self._history_limit :]

        record = TrustRecord(
            tool_id=tool_id,
            mcp_server=mcp_server,
            version=version,
            score=max(0.0, min(1.0, float(score))),
            last_audit_at=now,
            signed_artifacts=bool(signed_artifacts),
            sbom_verified=bool(sbom_verified),
            evidence_quality=max(0.0, min(1.0, float(evidence_quality))),
            runtime_error_rate=max(0.0, min(1.0, float(runtime_error_rate))),
            history=[TrustHistoryEntry.model_validate(item) for item in history],
        )

        payload[key] = record.model_dump(mode="json")
        self._write_all(payload)
        return record

    def record_execution(
        self,
        *,
        tool_id: str,
        mcp_server: str,
        success: bool,
        evidence_quality: float,
        run_id: str | None,
        step_id: str | None,
    ) -> TrustRecord:
        current = self.get(tool_id=tool_id, mcp_server=mcp_server)
        base_score = self._unknown_default if current is None else float(current.score)
        drift = 0.02 if success else -0.08
        next_score = max(0.0, min(1.0, base_score + drift + ((evidence_quality - 0.8) * 0.05)))
        return self.upsert(
            tool_id=tool_id,
            mcp_server=mcp_server,
            score=next_score,
            reason="execution_success" if success else "execution_failure",
            version=current.version if current else "unknown",
            run_id=run_id,
            step_id=step_id,
            signed_artifacts=current.signed_artifacts if current else False,
            sbom_verified=current.sbom_verified if current else False,
            evidence_quality=evidence_quality,
            runtime_error_rate=current.runtime_error_rate if current else 0.0,
        )

    @staticmethod
    def _key(*, tool_id: str, mcp_server: str) -> str:
        return f"{tool_id.strip().lower()}::{mcp_server.strip().lower() or 'local'}"

    def _read_all(self) -> dict[str, Any]:
        with self._lock:
            if not self._path.exists():
                return {}
            try:
                payload = json.loads(self._path.read_text(encoding="utf-8"))
            except Exception:
                return {}
            return payload if isinstance(payload, dict) else {}

    def _write_all(self, payload: dict[str, Any]) -> None:
        with self._lock:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._path.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True),
                encoding="utf-8",
            )


_REGISTRY: ToolTrustRegistry | None = None


def get_tool_trust_registry() -> ToolTrustRegistry:
    """Return singleton trust registry."""

    global _REGISTRY  # noqa: PLW0603
    if _REGISTRY is None:
        _REGISTRY = ToolTrustRegistry()
    return _REGISTRY
