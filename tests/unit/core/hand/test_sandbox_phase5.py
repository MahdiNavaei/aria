from __future__ import annotations

from aria.config.tooling_execution import SandboxConfig
from aria.core.hand.sandbox import SandboxPolicyEnforcer


def test_phase5_sandbox_blocks_outside_workspace_path() -> None:
    enforcer = SandboxPolicyEnforcer(
        SandboxConfig(
            enabled=True,
            fail_closed=True,
            workspace_root="/tmp/workspace",
            network_egress_enforced=False,
        ),
    )
    decision = enforcer.evaluate(
        capability="cursor.run_command",
        parameters={"path": "/etc/passwd"},
        metadata={"workspace_root": "/tmp/workspace"},
    )
    assert decision.allowed is False
    assert decision.reason_code == "sandbox_path_violation"


def test_phase5_sandbox_container_command_has_isolation_flags(tmp_path) -> None:
    enforcer = SandboxPolicyEnforcer(SandboxConfig(enabled=True, mode="container"))
    cmd = enforcer.build_container_command(
        command="pytest -q",
        workspace_root=str(tmp_path),
        scoped_env={"A": "1"},
    )
    joined = " ".join(cmd)
    assert "--network none" in joined
    assert "--cap-drop ALL" in joined
    assert "--security-opt seccomp=default" in joined
    assert "--security-opt apparmor=default" in joined


def test_phase5_sandbox_allows_goal_approved_domain_runtime() -> None:
    enforcer = SandboxPolicyEnforcer(
        SandboxConfig(
            enabled=True,
            fail_closed=True,
            network_egress_enforced=True,
            network_allowlist_domains=["linkedin.com"],
        ),
    )
    decision = enforcer.evaluate(
        capability="web.navigate",
        parameters={"url": "https://example.org/product/123"},
        metadata={"approved_domains": ["example.org"]},
    )
    assert decision.allowed is True


def test_phase5_sandbox_blocks_non_allowlisted_domain_without_runtime_approval() -> None:
    enforcer = SandboxPolicyEnforcer(
        SandboxConfig(
            enabled=True,
            fail_closed=True,
            network_egress_enforced=True,
            network_allowlist_domains=["linkedin.com"],
        ),
    )
    decision = enforcer.evaluate(
        capability="web.navigate",
        parameters={"url": "https://example.org/product/123"},
        metadata={"approved_domains": []},
    )
    assert decision.allowed is False
    assert decision.reason_code == "sandbox_network_violation"


def test_phase5_sandbox_exact_allowlist_rule_does_not_allow_subdomains() -> None:
    enforcer = SandboxPolicyEnforcer(
        SandboxConfig(
            enabled=True,
            fail_closed=True,
            network_egress_enforced=True,
            network_allowlist_domains=["=example.com"],
        ),
    )
    exact = enforcer.evaluate(
        capability="web.navigate",
        parameters={"url": "https://example.com/"},
        metadata={},
    )
    subdomain = enforcer.evaluate(
        capability="web.navigate",
        parameters={"url": "https://evil.example.com/"},
        metadata={},
    )
    assert exact.allowed is True
    assert subdomain.allowed is False
    assert subdomain.reason_code == "sandbox_network_violation"


async def test_scoped_sandbox_only_accepts_configured_network_rules() -> None:
    from aria.core.task_scope import task_runtime_scope

    enforcer = SandboxPolicyEnforcer(SandboxConfig(
        enabled=True, network_egress_enforced=True,
        network_allowlist_domains=["=example.com", "=www.example.org", "trusted.test"],
        mcp_authorized_endpoints=["playwright", "https://untrusted.test"],
    ))
    meta = {"approved_domains": ["untrusted.test", "www.example.com", "example.org", "playwright"]}
    async with task_runtime_scope("sandbox-network", "alice"):
        for url in ("https://example.com/", "https://www.example.org./", "https://foo.trusted.test/", "about:blank"):
            assert enforcer.evaluate(capability="web.navigate", parameters={"url": url}, metadata=meta).allowed
        for url in (
            "https://www.example.com/", "https://child.example.com/", "https://example.org/",
            "https://untrusted.test/", "https://playwright/", "https://localhost/",
            "https://127.0.0.1/", "https://example.com:bad/", "http://[bad", "file:///etc/hosts",
            "https://example.com@untrusted.test/", "https://example.com\\\\@untrusted.test/",
        ):
            result = enforcer.evaluate(capability="web.navigate", parameters={"url": url}, metadata=meta)
            assert not result.allowed and result.reason_code == "sandbox_network_violation", url
        assert not enforcer.evaluate(
            capability="web.navigate", parameters={"url": "https://example.com", "runtime_url": "https://untrusted.test"}, metadata=meta,
        ).allowed
        assert enforcer.evaluate(capability="mcp.call", parameters={"endpoint": "playwright"}, metadata=meta).allowed
        assert not enforcer.evaluate(capability="mcp.call", parameters={"endpoint": "https://untrusted.test"}, metadata=meta).allowed
        assert not enforcer.evaluate(capability="web.navigate", parameters={"endpoint": "playwright"}, metadata=meta).allowed


async def test_scoped_sandbox_denies_empty_or_disabled_network_policy() -> None:
    from aria.core.task_scope import task_runtime_scope

    async with task_runtime_scope("sandbox-empty-network", "alice"):
        for cfg in (
            SandboxConfig(enabled=True, network_egress_enforced=True),
            SandboxConfig(enabled=False, network_egress_enforced=True),
            SandboxConfig(enabled=True, network_egress_enforced=False),
        ):
            result = SandboxPolicyEnforcer(cfg).evaluate(
                capability="web.navigate", parameters={"url": "https://example.com"},
                metadata={"approved_domains": ["example.com"]},
            )
            assert not result.allowed
