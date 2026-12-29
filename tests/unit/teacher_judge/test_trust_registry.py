from __future__ import annotations

from aria.core.teacher_judge.trust_registry import ToolTrustRegistry


def test_unknown_tool_requires_confirmation_and_teacher_trigger_on_high_impact() -> None:
    registry = ToolTrustRegistry()
    resolution = registry.resolve(tool_name="web.submit", mcp_id="browser", high_impact=True)
    assert resolution.requires_confirmation is True
    assert resolution.trigger_teacher is True


def test_high_trust_tool_allows_autonomy_for_low_impact() -> None:
    registry = ToolTrustRegistry()
    registry.set_score(tool_name="web.navigate", mcp_id="browser", trust_score="high")
    resolution = registry.resolve(tool_name="web.navigate", mcp_id="browser", high_impact=False)
    assert resolution.requires_confirmation is False
    assert resolution.trigger_teacher is False


def test_medium_trust_high_impact_requires_confirmation() -> None:
    registry = ToolTrustRegistry()
    registry.set_score(tool_name="fs.write", mcp_id="desktop", trust_score="med")
    resolution = registry.resolve(tool_name="fs.write", mcp_id="desktop", high_impact=True)
    assert resolution.requires_confirmation is True
    assert resolution.trigger_teacher is True
