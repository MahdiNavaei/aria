"""Tool Activation Records — audit trail for ETAC decisions."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class ToolActivationRecord(BaseModel):
    """Immutable record of a tool activation decision."""

    record_id: str = Field(default_factory=lambda: str(uuid4()))
    decision_id: str
    timestamp: datetime

    intent_id: str
    intent_type: str
    intent_goal: str

    selected_tool: str | None = None
    selected_capability: str | None = None

    alternatives: list[dict[str, Any]] = Field(default_factory=list)
    rejections: dict[str, list[dict[str, Any]]] = Field(default_factory=dict)

    trace_id: str | None = None
    step_id: str | None = None

    def get_rejection_reasons(self, tool: str) -> list[str]:
        return [r.get("message", "Unknown") for r in self.rejections.get(tool, [])]

    def was_tool_considered(self, tool: str) -> bool:
        if self.selected_tool == tool:
            return True
        if tool in self.rejections:
            return True
        return any(a.get("tool") == tool for a in self.alternatives)

    def to_why_not_response(self, tool: str) -> dict[str, Any]:
        if self.selected_tool == tool:
            return {"tool": tool, "status": "SELECTED", "reasons": [], "message": f"{tool} was selected"}
        if tool in self.rejections:
            reasons = self.rejections[tool]
            return {
                "tool": tool,
                "status": "REJECTED",
                "reasons": reasons,
                "message": f"{tool} rejected: {'; '.join(r.get('message', '') for r in reasons)}",
            }
        for alt in self.alternatives:
            if alt.get("tool") == tool:
                return {"tool": tool, "status": "ALTERNATIVE", "reasons": [], "message": f"{tool} was alternative (lower score)"}
        return {"tool": tool, "status": "NOT_APPLICABLE", "reasons": [], "message": f"{tool} not considered for this intent"}


class ActivationRecordStore:
    """In-memory store for Tool Activation Records."""

    def __init__(self) -> None:
        self._records: dict[str, ToolActivationRecord] = {}
        self._by_trace: dict[str, list[str]] = {}

    async def store(self, record: ToolActivationRecord) -> None:
        self._records[record.record_id] = record
        if record.trace_id:
            self._by_trace.setdefault(record.trace_id, []).append(record.record_id)
        try:
            from aria.utils.events import EventEmitter  # noqa: PLC0415
            from aria.models.events import EventType  # noqa: PLC0415

            await EventEmitter.emit(EventType.AGENT_COMMAND, {
                "type": "routing.decision_recorded",
                "record_id": record.record_id,
                "selected_tool": record.selected_tool,
                "intent_type": record.intent_type,
            })
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to emit routing event", error=str(exc))

    def get(self, record_id: str) -> ToolActivationRecord | None:
        return self._records.get(record_id)

    def get_for_trace(self, trace_id: str) -> list[ToolActivationRecord]:
        return [self._records[rid] for rid in self._by_trace.get(trace_id, []) if rid in self._records]

    def get_rejections_for_tool(self, tool: str, limit: int = 100) -> list[tuple[ToolActivationRecord, list[dict[str, Any]]]]:
        results: list[tuple[ToolActivationRecord, list[dict[str, Any]]]] = []
        for rec in list(self._records.values())[-limit:]:
            if tool in rec.rejections:
                results.append((rec, rec.rejections[tool]))
        return results


_record_store: ActivationRecordStore | None = None


def get_record_store() -> ActivationRecordStore:
    global _record_store  # noqa: PLW0603
    if _record_store is None:
        _record_store = ActivationRecordStore()
    return _record_store
