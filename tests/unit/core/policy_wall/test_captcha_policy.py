from __future__ import annotations

from aria.config.policy_wall import PolicyWallAllowlistConfig, PolicyWallConfig
from aria.core.policy_wall.engine import PolicyWallEngine
from aria.core.policy_wall.models import ActionPolicyRequest


def test_captcha_policy_always_asks_user() -> None:
    engine = PolicyWallEngine(
        config=PolicyWallConfig(
            enabled=True,
            mode="strict",
            allowlist=PolicyWallAllowlistConfig(tools=["web.click"], domains=["linkedin.com"]),
        ),
    )
    decision = engine.evaluate_action(
        ActionPolicyRequest(
            capability="web.click",
            parameters={"url": "https://www.linkedin.com/jobs", "has_captcha": True},
            metadata={},
            requires_confirmation=True,
        ),
    )
    assert decision.decision.value == "ask_user"
    assert decision.reason_code == "action_captcha_requires_user"

