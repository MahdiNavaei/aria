from pathlib import Path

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
