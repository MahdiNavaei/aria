from __future__ import annotations

from pathlib import Path

from aria.core.hand.trust_score import ToolTrustRegistry


def test_phase5_trust_score_requires_confirmation_for_low_score(tmp_path: Path) -> None:
    registry = ToolTrustRegistry(registry_path=str(tmp_path / "trust.json"))
    registry.upsert(
        tool_id="cursor.run_command",
        mcp_server="cursor",
        score=0.2,
        reason="seed",
    )

    resolution = registry.resolve(
        tool_id="cursor.run_command",
        mcp_server="cursor",
        high_risk=True,
        metadata={"signed_artifacts": False, "sbom_verified": False},
    )

    assert resolution.requires_confirmation is True
    assert resolution.requires_judge is True
    assert resolution.tier == "low"


def test_phase5_trust_registry_persists_history(tmp_path: Path) -> None:
    path = tmp_path / "trust.json"
    registry = ToolTrustRegistry(registry_path=str(path))
    registry.upsert(tool_id="web.navigate", mcp_server="local", score=0.9, reason="audit")

    reloaded = ToolTrustRegistry(registry_path=str(path))
    record = reloaded.get(tool_id="web.navigate", mcp_server="local")
    assert record is not None
    assert len(record.history) >= 1
