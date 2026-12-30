from __future__ import annotations

from types import SimpleNamespace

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
