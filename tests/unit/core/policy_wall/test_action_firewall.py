from __future__ import annotations

from aria.config.policy_wall import PolicyWallAllowlistConfig, PolicyWallConfig
from aria.core.policy_wall.action_firewall import ActionFirewall


def _firewall() -> ActionFirewall:
    # Force singleton engine usage through default settings.
    return ActionFirewall()


def test_action_firewall_unknown_tool_requires_user(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    config = PolicyWallConfig(
        enabled=True,
        mode="strict",
        allowlist=PolicyWallAllowlistConfig(tools=["web.navigate"]),
    )
    monkeypatch.setattr(
        "aria.core.policy_wall.engine.get_settings",
        lambda: type("S", (), {"policy_wall": config})(),
    )
    decision = _firewall().evaluate(
        capability="desktop.type",
        parameters={"text": "hello"},
        metadata={},
    )
    assert decision.policy.decision.value == "ask_user"
    assert decision.policy.reason_code == "action_unknown_tool"


def test_action_firewall_injection_high_impact_requires_judge(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    config = PolicyWallConfig(
        enabled=True,
        mode="strict",
        allowlist=PolicyWallAllowlistConfig(tools=["cursor.run_command"], domains=["linkedin.com"]),
    )
    monkeypatch.setattr(
        "aria.core.policy_wall.engine.get_settings",
        lambda: type("S", (), {"policy_wall": config})(),
    )
    decision = _firewall().evaluate(
        capability="cursor.run_command",
        parameters={"command": "echo safe"},
        metadata={"risk_flags": ["prompt_injection_suspected"]},
    )
    assert decision.policy.decision.value == "require_judge"
    assert decision.policy.reason_code == "action_injection_risk_requires_judge"

