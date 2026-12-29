"""Trust scores for MCP/tools and enforcement helpers."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class TrustLevel(StrEnum):
    """Tool trust score level."""

    UNKNOWN = "unknown"
    LOW = "low"
    MED = "med"
    HIGH = "high"


@dataclass(slots=True)
class TrustResolution:
    """Resolution output for a tool trust lookup."""

    tool_name: str
    mcp_id: str
    trust_score: str
    requires_confirmation: bool
    trigger_teacher: bool


class ToolTrustRegistry:
    """Registry of trust scores by tool/mcp id."""

    def __init__(self) -> None:
        """Initialize empty score registry."""
        self._scores: dict[tuple[str, str], str] = {}

    def set_score(self, *, tool_name: str, mcp_id: str, trust_score: str) -> None:
        """Set trust score for one (tool, mcp) pair."""
        key = (str(tool_name).strip().lower(), str(mcp_id).strip().lower())
        normalized = str(trust_score or TrustLevel.UNKNOWN).strip().lower()
        if normalized not in {TrustLevel.UNKNOWN, TrustLevel.LOW, TrustLevel.MED, TrustLevel.HIGH}:
            normalized = TrustLevel.UNKNOWN
        self._scores[key] = normalized

    def get_score(self, *, tool_name: str, mcp_id: str) -> str:
        """Return configured score, defaulting to unknown."""
        key = (str(tool_name).strip().lower(), str(mcp_id).strip().lower())
        return self._scores.get(key, TrustLevel.UNKNOWN)

    def resolve(
        self,
        *,
        tool_name: str,
        mcp_id: str,
        high_impact: bool,
    ) -> TrustResolution:
        """Resolve confirmation/teacher requirements from trust and impact."""
        score = self.get_score(tool_name=tool_name, mcp_id=mcp_id)
        requires_confirmation = score in {TrustLevel.UNKNOWN, TrustLevel.LOW}
        trigger_teacher = high_impact and score in {TrustLevel.UNKNOWN, TrustLevel.LOW}
        if score == TrustLevel.MED and high_impact:
            requires_confirmation = True
            trigger_teacher = True
        return TrustResolution(
            tool_name=str(tool_name),
            mcp_id=str(mcp_id),
            trust_score=score,
            requires_confirmation=requires_confirmation,
            trigger_teacher=trigger_teacher,
        )
