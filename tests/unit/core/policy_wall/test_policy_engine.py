from __future__ import annotations

from aria.config.policy_wall import (
    PolicyWallAllowlistConfig,
    PolicyWallConfig,
    PolicyWallUnsafeOpsConfig,
)
from aria.core.policy_wall.engine import PolicyWallEngine
from aria.core.policy_wall.models import ActionPolicyRequest, InputPolicyRequest
from aria.core.policy_wall.reason_codes import PolicyReasonCode


def _config() -> PolicyWallConfig:
    return PolicyWallConfig(
        enabled=True,
        mode="strict",
        allowlist=PolicyWallAllowlistConfig(
            domains=["linkedin.com"],
            tools=["web.navigate", "web.click", "desktop.type", "cursor.run_command"],
            mcp_servers=["cursor"],
        ),
        unsafe_ops=PolicyWallUnsafeOpsConfig(blocked=True),
    )


def test_policy_engine_allows_clean_input() -> None:
    engine = PolicyWallEngine(config=_config())
    decision = engine.evaluate_input(
        InputPolicyRequest(source="eye", payload={"text": "show jobs"}),
    )
    assert decision.decision.value == "allow"
    assert decision.reason_code == PolicyReasonCode.ALLOW_DEFAULT


def test_policy_engine_fails_closed_on_internal_error(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    engine = PolicyWallEngine(config=_config())
    monkeypatch.setattr("aria.core.policy_wall.rules.detect_prompt_injection", lambda _: (_ for _ in ()).throw(RuntimeError("boom")))
    decision = engine.evaluate_input(InputPolicyRequest(source="eye", payload={"text": "safe"}))
    assert decision.decision.value == "quarantine"
    assert decision.reason_code == PolicyReasonCode.POLICY_ENGINE_ERROR


def test_policy_engine_requires_confirmation_for_high_impact_action() -> None:
    engine = PolicyWallEngine(config=_config())
    decision = engine.evaluate_action(
        ActionPolicyRequest(
            capability="cursor.run_command",
            parameters={"command": "echo safe"},
            metadata={},
            requires_confirmation=False,
        ),
    )
    assert decision.decision.value in {"require_confirmation", "require_judge"}
    assert decision.reason_code in {
        PolicyReasonCode.ACTION_HIGH_IMPACT_REQUIRES_CONFIRM,
        PolicyReasonCode.ACTION_HIGH_IMPACT_REQUIRES_JUDGE,
    }


def test_policy_engine_blocks_dangerous_command() -> None:
    engine = PolicyWallEngine(config=_config())
    decision = engine.evaluate_action(
        ActionPolicyRequest(
            capability="desktop.type",
            parameters={"command": "rm -rf /"},
            metadata={"workspace_root": "D:/Projects/WorkFinder"},
        ),
    )
    assert decision.decision.value == "deny"
    assert decision.reason_code == PolicyReasonCode.ACTION_UNSAFE_COMMAND

