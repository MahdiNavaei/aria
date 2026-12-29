from __future__ import annotations

from aria.config.policy_wall import PolicyWallAllowlistConfig, PolicyWallConfig
from aria.core.policy_wall.engine import PolicyWallEngine
from aria.core.policy_wall.models import ActionPolicyRequest
from aria.core.policy_wall.domain_override_store import DomainOverrideSnapshot


def test_domain_allowlist_blocks_out_of_scope_destination() -> None:
    engine = PolicyWallEngine(
        config=PolicyWallConfig(
            enabled=True,
            mode="strict",
            allowlist=PolicyWallAllowlistConfig(
                tools=["web.navigate"],
                domains=["linkedin.com"],
            ),
        ),
    )
    decision = engine.evaluate_action(
        ActionPolicyRequest(
            capability="web.navigate",
            parameters={"url": "https://evil.example/"},
            metadata={"automation_mode": True},
        ),
    )
    assert decision.decision.value == "ask_user"
    assert decision.reason_code == "action_domain_not_allowlisted"
    assert decision.details.get("domain") == "evil.example"
    assert decision.details.get("hitl_decision_kind") == "domain_allowlist_review"
    assert decision.details.get("options") == ["add_to_allowlist", "block", "cancel"]


def test_domain_allowlist_allows_matching_destination() -> None:
    engine = PolicyWallEngine(
        config=PolicyWallConfig(
            enabled=True,
            mode="strict",
            allowlist=PolicyWallAllowlistConfig(
                tools=["web.navigate"],
                domains=["linkedin.com"],
            ),
        ),
    )
    decision = engine.evaluate_action(
        ActionPolicyRequest(
            capability="web.navigate",
            parameters={"url": "https://www.linkedin.com/jobs"},
            metadata={"automation_mode": True},
            requires_confirmation=True,
        ),
    )
    assert decision.decision.value == "allow"


def test_domain_allowlist_allows_runtime_human_approved_override(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    class _FakeStore:
        def snapshot(self) -> DomainOverrideSnapshot:
            return DomainOverrideSnapshot(allow_domains=["digikala.com"], block_domains=[])

    monkeypatch.setattr("aria.core.policy_wall.engine.get_policy_wall_domain_override_store", lambda: _FakeStore())
    engine = PolicyWallEngine(
        config=PolicyWallConfig(
            enabled=True,
            mode="strict",
            allowlist=PolicyWallAllowlistConfig(
                tools=["web.navigate"],
                domains=["linkedin.com"],
            ),
        ),
    )
    decision = engine.evaluate_action(
        ActionPolicyRequest(
            capability="web.navigate",
            parameters={"url": "https://www.digikala.com/"},
            metadata={"automation_mode": True},
        ),
    )
    assert decision.decision.value == "allow"


def test_domain_allowlist_denies_runtime_user_blocked_domain(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    class _FakeStore:
        def snapshot(self) -> DomainOverrideSnapshot:
            return DomainOverrideSnapshot(allow_domains=[], block_domains=["digikala.com"])

    monkeypatch.setattr("aria.core.policy_wall.engine.get_policy_wall_domain_override_store", lambda: _FakeStore())
    engine = PolicyWallEngine(
        config=PolicyWallConfig(
            enabled=True,
            mode="strict",
            allowlist=PolicyWallAllowlistConfig(
                tools=["web.navigate"],
                domains=["linkedin.com"],
            ),
        ),
    )
    decision = engine.evaluate_action(
        ActionPolicyRequest(
            capability="web.navigate",
            parameters={"url": "https://digikala.com/"},
            metadata={"automation_mode": True},
        ),
    )
    assert decision.decision.value == "deny"
    assert decision.reason_code == "action_domain_blocklisted_by_user"


def test_domain_allowlist_ignores_about_blank_runtime_url_and_falls_back_to_target(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    class _FakeStore:
        def snapshot(self) -> DomainOverrideSnapshot:
            return DomainOverrideSnapshot(allow_domains=["digikala.com"], block_domains=[])

    monkeypatch.setattr("aria.core.policy_wall.engine.get_policy_wall_domain_override_store", lambda: _FakeStore())
    engine = PolicyWallEngine(
        config=PolicyWallConfig(
            enabled=True,
            mode="strict",
            allowlist=PolicyWallAllowlistConfig(
                tools=["web.navigate"],
                domains=["linkedin.com"],
            ),
        ),
    )
    decision = engine.evaluate_action(
        ActionPolicyRequest(
            capability="web.navigate",
            runtime_url="about:blank",
            parameters={"url": "https://digikala.com/"},
            metadata={"automation_mode": True},
        ),
    )
    assert decision.decision.value == "allow"

