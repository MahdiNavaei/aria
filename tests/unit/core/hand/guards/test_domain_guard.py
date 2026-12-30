from __future__ import annotations

from types import SimpleNamespace

import pytest

from aria.core.hand.guards.domain_guard import RuntimeDomainGuard
from aria.core.safety import DomainAction


def test_domain_guard_allows_approved_domain_bypass() -> None:
    guard = RuntimeDomainGuard()
    decision = guard.evaluate(
        url="https://careers.linkedin.com/jobs/1",
        capability="web.click",
        domain_context="job_apply",
        approved_domains=["linkedin.com"],
        session_id="sess-1",
        step_id="step-1",
    )
    assert decision.allowed is True


def test_domain_guard_blocks_when_policy_blocks() -> None:
    guard = RuntimeDomainGuard()
    guard._policy = SimpleNamespace(  # noqa: SLF001
        check=lambda *_args, **_kwargs: SimpleNamespace(
            allowed=False,
            action=DomainAction.BLOCK,
            reason="blocked by policy",
            domain="evil.example",
            matched_rule="*.evil.example",
        ),
    )
    decision = guard.evaluate(
        url="https://evil.example/phish",
        capability="web.click",
        domain_context="job_apply",
        approved_domains=[],
        session_id="sess-2",
        step_id="step-2",
    )
    assert decision.allowed is False
    assert decision.require_human is False
    assert decision.error_code == "runtime_domain_blocked"


def test_domain_guard_requires_human_when_policy_requires_human() -> None:
    guard = RuntimeDomainGuard()
    guard._policy = SimpleNamespace(  # noqa: SLF001
        check=lambda *_args, **_kwargs: SimpleNamespace(
            allowed=True,
            action=DomainAction.REQUIRE_HUMAN,
            reason="needs review",
            domain="external.example",
            matched_rule="*.external.example",
        ),
    )
    decision = guard.evaluate(
        url="https://external.example/next",
        capability="web.navigate",
        domain_context="job_apply",
        approved_domains=[],
        session_id="sess-3",
        step_id="step-3",
    )
    assert decision.allowed is False
    assert decision.require_human is True
    assert decision.hitl_request is not None


def test_domain_guard_ignores_about_blank_runtime_url() -> None:
    guard = RuntimeDomainGuard()
    guard._policy = SimpleNamespace(  # noqa: SLF001
        check=lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("policy.check must not be called")),
    )
    decision = guard.evaluate(
        url="about:blank",
        capability="web.navigate",
        domain_context="job_apply",
        approved_domains=[],
        session_id="sess-4",
        step_id="step-4",
    )
    assert decision.allowed is True


def test_domain_guard_still_blocks_file_scheme() -> None:
    guard = RuntimeDomainGuard()
    decision = guard.evaluate(
        url="file:///etc/passwd",
        capability="web.navigate",
        domain_context="job_apply",
        approved_domains=[],
        session_id="sess-5",
        step_id="step-5",
    )
    assert decision.allowed is False
    assert decision.error_code == "runtime_destination_blocked"


def test_scope_cannot_widen_global_domains_or_override_explicit_block():
    guard = RuntimeDomainGuard()
    for target, scope in (
        ("https://unknown.example", ["unknown.example"]),
        ("https://paypal.com/", ["paypal.com"]),
        ("https://linkedin.com/jobs", ["example.com"]),
    ):
        result = guard.evaluate(
            url=target, capability="web.click", domain_context="job_apply",
            approved_domains=scope, session_id="scope", step_id="step",
        )
        assert not result.allowed


@pytest.mark.asyncio
async def test_authenticated_brain_and_hand_do_not_treat_goal_domains_as_authority(monkeypatch, tmp_path):
    from aria.config import get_settings
    from aria.core.brain.executor_core import ExecutorCore
    from aria.core.policy_wall import domain_override_store as domains
    from aria.core.safety.domain_policy import DomainPolicy
    from aria.core.task_scope import task_runtime_scope

    legacy = domains.PolicyWallDomainOverrideStore(tmp_path / "domains.json")
    monkeypatch.setattr(domains, "_STORE", legacy)
    legacy.add_domain_to_blocklist("blocked.example")
    alice = domains.get_policy_wall_domain_override_store(principal_id="alice")
    alice.add_domain_to_allowlist("root.example")
    alice.add_domain_to_allowlist("www.blocked.example")
    allowlist, denylist = tmp_path / "allowlist.yml", tmp_path / "denylist.yml"
    allowlist.write_text("job_apply:\n  allowed: [readonly-fallback.example]\n  read_only: [readonly.example]\n")
    denylist.write_text("domains: [denied.example]\n")
    policy = DomainPolicy(allowlist_path=str(allowlist), denylist_path=str(denylist))
    monkeypatch.setattr(get_settings().policy_wall.allowlist, "domains", ["static.example", "readonly.example"])
    hand = RuntimeDomainGuard(policy)
    brain = ExecutorCore()
    brain._domain_policy = policy

    def verdicts(url, hints, capability="web.navigate", session="u-task"):
        return (
            hand.evaluate(url=url, capability=capability, domain_context="job_apply", approved_domains=hints,
                          session_id=session, step_id="fixture"),
            brain.enforce_runtime_destination(domain="job_apply", capability=capability, runtime_url=url,
                                              result_payload={}, approved_domains=hints, automation_mode=False),
        )

    async with task_runtime_scope("u-task", "alice"):
        for url in ("https://root.example", "https://static.example"):
            assert all(item.allowed for item in verdicts(url, []))
        for url in ("https://sub.root.example", "https://www.root.example", "https://unknown.example",
                    "https://readonly-fallback.example"):
            results = verdicts(url, [url.split("//")[1]])
            assert all(not item.allowed and item.require_human for item in results)
        for url in ("https://WWW.BLOCKED.EXAMPLE.", "https://denied.example", "http://10.1.2.3", "file:///etc/passwd"):
            results = verdicts(url, ["blocked.example", "denied.example", "10.1.2.3"])
            assert all(not item.allowed and not item.require_human for item in results)
        assert all(not item.allowed for item in verdicts("https://readonly.example", [], "web.click"))
        assert all(item.allowed for item in verdicts("https://readonly.example", [], "web.extract"))
        assert all(not item.allowed for item in verdicts(None, []))
        assert all(item.allowed for item in verdicts("about:blank", []))
        assert not hand.evaluate(url="https://root.example", capability="web.navigate", domain_context="job_apply",
                                 approved_domains=[], session_id="foreign-task", step_id="fixture").allowed
        result = brain.enforce_runtime_destination(domain="job_apply", capability="web.navigate", runtime_url="https://unknown.example",
                  result_payload={}, approved_domains=["unknown.example"], automation_mode=True)
        assert not result.allowed and not result.require_human
