from pathlib import Path

import pytest

from aria.config.policy_wall import PolicyWallAllowlistConfig, PolicyWallConfig
from aria.core.policy_wall.domain_override_store import PolicyWallDomainOverrideStore
from aria.core.policy_wall.engine import PolicyWallEngine
from aria.core.policy_wall.models import ActionPolicyRequest, PolicyDecision


def _engine(domains: list[str]) -> PolicyWallEngine:
    return PolicyWallEngine(
        config=PolicyWallConfig(
            enabled=True,
            mode="strict",
            allowlist=PolicyWallAllowlistConfig(
                domains=domains,
                tools=["web.navigate", "web.click"],
            ),
        ),
    )


def _evaluate(
    engine: PolicyWallEngine,
    url: str,
    *,
    runtime_url: str | None = None,
    **metadata: object,
):
    return engine.evaluate_action(
        ActionPolicyRequest(
            capability="web.navigate",
            parameters={"url": url},
            runtime_url=runtime_url,
            metadata={"automation_mode": True, **metadata},
        ),
    )


def test_requested_url_takes_precedence_over_runtime_url(monkeypatch, tmp_path: Path) -> None:
    store = PolicyWallDomainOverrideStore(tmp_path / "domains.json")
    monkeypatch.setattr(
        "aria.core.policy_wall.engine.get_policy_wall_domain_override_store",
        lambda: store,
    )
    decision = _evaluate(
        _engine(["linkedin.com"]),
        "https://evil.example.com",
        runtime_url="https://linkedin.com",
    )
    assert decision.decision == PolicyDecision.ASK_USER


def test_exact_and_subdomain_allowlist_matching(monkeypatch, tmp_path: Path) -> None:
    store = PolicyWallDomainOverrideStore(tmp_path / "domains.json")
    monkeypatch.setattr(
        "aria.core.policy_wall.engine.get_policy_wall_domain_override_store",
        lambda: store,
    )
    engine = _engine(["linkedin.com"])
    assert _evaluate(engine, "https://linkedin.com/jobs").decision == PolicyDecision.ALLOW
    assert _evaluate(engine, "https://jobs.linkedin.com/").decision == PolicyDecision.ALLOW
    assert _evaluate(engine, "https://linkedin.com.evil.example/").decision == PolicyDecision.ASK_USER


def test_malformed_and_unsupported_destination_fail_closed(monkeypatch, tmp_path: Path) -> None:
    store = PolicyWallDomainOverrideStore(tmp_path / "domains.json")
    monkeypatch.setattr("aria.core.policy_wall.engine.get_policy_wall_domain_override_store", lambda: store)
    engine = _engine(["linkedin.com"])
    assert _evaluate(engine, "https://linkedin.com:bad/jobs").decision == PolicyDecision.ASK_USER
    assert _evaluate(engine, "javascript:alert(1)").decision == PolicyDecision.ASK_USER


def test_redirect_destination_is_checked_independently(monkeypatch, tmp_path: Path) -> None:
    store = PolicyWallDomainOverrideStore(tmp_path / "domains.json")
    monkeypatch.setattr("aria.core.policy_wall.engine.get_policy_wall_domain_override_store", lambda: store)
    decision = _evaluate(
        _engine(["linkedin.com"]),
        "https://linkedin.com/jobs",
        redirect_url="https://evil.example.com/collect",
    )
    assert decision.decision == PolicyDecision.ASK_USER


def test_automation_requires_configured_allowlist_and_ignores_caller_approval(
    monkeypatch,
    tmp_path: Path,
) -> None:
    store = PolicyWallDomainOverrideStore(tmp_path / "domains.json")
    monkeypatch.setattr("aria.core.policy_wall.engine.get_policy_wall_domain_override_store", lambda: store)
    decision = _evaluate(
        _engine([]),
        "https://evil.example.com",
        approved_domains=["evil.example.com"],
    )
    assert decision.decision == PolicyDecision.ASK_USER

def test_trusted_session_scope_only_narrows_server_allowlist(monkeypatch, tmp_path: Path) -> None:
    store = PolicyWallDomainOverrideStore(tmp_path / "domains.json")
    monkeypatch.setattr(
        "aria.core.policy_wall.engine.get_policy_wall_domain_override_store",
        lambda: store,
    )
    engine = _engine(["linkedin.com", "example.com"])
    allowed = _evaluate(
        engine,
        "https://jobs.linkedin.com/",
        approved_domains=["linkedin.com"],
        domain_scope_source="user_goal",
    )
    denied = _evaluate(
        engine,
        "https://evil.example.com/",
        approved_domains=["linkedin.com"],
        domain_scope_source="user_goal",
    )
    assert allowed.decision == PolicyDecision.ALLOW
    assert denied.decision == PolicyDecision.ASK_USER


def test_untrusted_session_scope_cannot_widen_global_allowlist(monkeypatch, tmp_path: Path) -> None:
    store = PolicyWallDomainOverrideStore(tmp_path / "domains.json")
    monkeypatch.setattr(
        "aria.core.policy_wall.engine.get_policy_wall_domain_override_store",
        lambda: store,
    )
    decision = _evaluate(
        _engine(["linkedin.com"]),
        "https://example.com/",
        approved_domains=["example.com"],
        domain_scope_source="user_goal",
    )
    assert decision.decision == PolicyDecision.ASK_USER


def test_corrupt_domain_store_blocks_automation_with_configured_allow(monkeypatch, tmp_path: Path) -> None:
    path = tmp_path / "domains.json"
    path.write_text("{", encoding="utf-8")
    store = PolicyWallDomainOverrideStore(path)
    monkeypatch.setattr("aria.core.policy_wall.engine.get_policy_wall_domain_override_store", lambda: store)
    assert _evaluate(_engine(["linkedin.com"]), "https://linkedin.com/").decision == PolicyDecision.QUARANTINE


@pytest.mark.asyncio
async def test_exact_scoped_grants_consistent_across_pre_post_and_job_route(monkeypatch, tmp_path: Path):
    from fastapi import HTTPException

    from aria.api.routes import jobs
    from aria.core.hand.guards.domain_guard import RuntimeDomainGuard
    from aria.core.policy_wall import domain_override_store as domains
    from aria.core.safety.domain_policy import DomainAction, DomainPolicy
    from aria.core.task_scope import task_runtime_scope

    legacy = domains.PolicyWallDomainOverrideStore(tmp_path / "domains.json")
    monkeypatch.setattr(domains, "_STORE", legacy)
    legacy.add_domain_to_allowlist("legacy.example")
    legacy.add_domain_to_blocklist("blocked.example")
    store = domains.get_policy_wall_domain_override_store(principal_id="alice")
    store.add_domain_to_allowlist("root.example")
    store.add_domain_to_allowlist("www.sibling.example")
    store.add_domain_to_allowlist("www.blocked.example")
    store.add_domain_to_allowlist("readonly.example")
    store.add_domain_to_blocklist("local-block.example")
    store.add_domain_to_allowlist("local-block.example")
    allowlist, denylist = tmp_path / "allowlist.yaml", tmp_path / "denylist.yaml"
    allowlist.write_text("job_apply:\n  allowed: [static.example]\n  read_only: [readonly.example]\n")
    denylist.write_text("domains: []\n")
    policy = DomainPolicy(allowlist_path=str(allowlist), denylist_path=str(denylist))
    guard = RuntimeDomainGuard()
    guard._policy = policy
    monkeypatch.setattr(jobs.get_settings().policy_wall.allowlist, "domains", ["static.example"])
    engine = _engine(["static.example"])
    async with task_runtime_scope("task-exact", "alice"):
        for host in ("root.example", "www.sibling.example", "static.example"):
            url = f"https://{host}/"
            assert _evaluate(engine, url).decision is PolicyDecision.ALLOW
            assert policy.check(url).action is DomainAction.ALLOW
            assert guard.evaluate(url=url, capability="web.navigate", domain_context="job_apply",
                                  approved_domains=[], session_id="task-exact", step_id="fixture").allowed
            jobs._validate_extract_url(url, principal_id="alice")
        for host in ("www.root.example", "sub.root.example", "sibling.example", "sub.www.sibling.example",
                     "legacy.example"):
            url = f"https://{host}/"
            assert _evaluate(engine, url).decision is PolicyDecision.ASK_USER
            assert policy.check(url).action is DomainAction.BLOCK
            # A broad task scope does not turn an exact review into an inherited grant.
            assert not guard.evaluate(url=url, capability="web.navigate", domain_context="job_apply",
                                      approved_domains=["root.example", "sibling.example"],
                                      session_id="task-exact", step_id="fixture").allowed
            with pytest.raises(HTTPException) as exc:
                jobs._validate_extract_url(url, principal_id="alice")
            assert exc.value.status_code == 403
        for host in ("www.blocked.example", "WWW.BLOCKED.EXAMPLE.", "sub.blocked.example", "local-block.example"):
            url = f"https://{host}/"
            assert _evaluate(engine, url).decision is PolicyDecision.DENY
            assert policy.check(url).action is DomainAction.BLOCK
            with pytest.raises(HTTPException) as exc:
                jobs._validate_extract_url(url, principal_id="alice")
            assert exc.value.status_code == 403
        assert policy.check("https://readonly.example").action is DomainAction.READ_ONLY
        assert policy.check("https://READONLY.EXAMPLE./").action is DomainAction.READ_ONLY
    async with task_runtime_scope("task-other", "bob"):
        assert _evaluate(engine, "https://root.example").decision is PolicyDecision.ASK_USER
        assert _evaluate(_engine([]), "https://sub.blocked.example").decision is PolicyDecision.DENY
        assert policy.check("https://root.example").action is DomainAction.BLOCK
    assert policy.check("https://sub.legacy.example").action is DomainAction.ALLOW


@pytest.mark.asyncio
async def test_authenticated_web_actions_cannot_disable_policy_with_missing_metadata(monkeypatch, tmp_path: Path):
    from aria.core.policy_wall import domain_override_store as domains
    from aria.core.task_scope import task_runtime_scope

    legacy = domains.PolicyWallDomainOverrideStore(tmp_path / "domains.json")
    monkeypatch.setattr(domains, "_STORE", legacy)
    legacy.add_domain_to_blocklist("blocked.example")
    engine = _engine(["allowed.example"])
    def evaluate(url, metadata=None):
        return engine.evaluate_action(ActionPolicyRequest(
            capability="web.navigate", parameters={"url": url}, metadata=metadata or {},
        ))
    async with task_runtime_scope("web-scope", "alice"):
        assert evaluate("https://allowed.example").decision is PolicyDecision.ALLOW
        assert evaluate("https://unlisted.example").decision is PolicyDecision.ASK_USER
        assert evaluate("https://blocked.example", {"automation_mode": False}).decision is PolicyDecision.DENY
        assert evaluate("https://unlisted.example", {
            "enforce_domain_allowlist": False, "approved_domains": ["unlisted.example"],
            "domain_scope_source": "user_goal",
        }).decision is PolicyDecision.ASK_USER
        engine.config.enabled = False
        assert evaluate("https://allowed.example").decision is PolicyDecision.DENY
    # Legacy CLI still controls its own configured mode.
    assert evaluate("https://allowed.example").decision is PolicyDecision.ALLOW
