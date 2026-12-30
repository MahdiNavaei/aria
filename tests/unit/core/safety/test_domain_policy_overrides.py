from __future__ import annotations

from pathlib import Path

import pytest

from aria.core.policy_wall.domain_override_store import DomainOverrideSnapshot
from aria.core.safety.domain_policy import DomainAction, DomainPolicy


def _write_policy_files(tmp_path: Path) -> tuple[str, str]:
    allowlist = tmp_path / "allowlist.yaml"
    denylist = tmp_path / "denylist.yaml"
    allowlist.write_text(
        """
job_apply:
  allowed:
    - "*.linkedin.com"
  read_only:
    - "*.google.com"
global_denylist:
  - "*.bank.*"
""".strip(),
        encoding="utf-8",
    )
    denylist.write_text("domains: []\n", encoding="utf-8")
    return str(allowlist), str(denylist)


@pytest.mark.parametrize(
    ("allow_domains", "block_domains", "expected_action", "expected_allowed"),
    [
        (["digikala.com"], [], DomainAction.ALLOW, True),
        ([], ["digikala.com"], DomainAction.BLOCK, False),
    ],
)
def test_domain_policy_honors_runtime_overrides(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    allow_domains: list[str],
    block_domains: list[str],
    expected_action: DomainAction,
    expected_allowed: bool,
) -> None:
    allowlist_path, denylist_path = _write_policy_files(tmp_path)
    monkeypatch.setattr(
        "aria.core.safety.domain_policy._get_runtime_domain_overrides",
        lambda: DomainOverrideSnapshot(allow_domains, block_domains),
    )
    policy = DomainPolicy(
        allowlist_path=allowlist_path,
        denylist_path=denylist_path,
        default_action=DomainAction.BLOCK,
        mode="allowlist",
    )

    result = policy.check("https://www.digikala.com/product/abc", "job_apply")
    assert result.action == expected_action
    assert result.allowed is expected_allowed


def test_domain_policy_denylist_precedes_runtime_allow_override(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    allowlist_path, denylist_path = _write_policy_files(tmp_path)
    monkeypatch.setattr(
        "aria.core.safety.domain_policy._get_runtime_domain_overrides",
        lambda: DomainOverrideSnapshot(["secure.bank.example"], []),
    )
    policy = DomainPolicy(
        allowlist_path=allowlist_path,
        denylist_path=denylist_path,
        default_action=DomainAction.BLOCK,
        mode="allowlist",
    )

    result = policy.check("https://secure.bank.example/login", "job_apply")
    assert result.action == DomainAction.BLOCK
    assert result.allowed is False
    assert "denylist" in result.reason.lower()


@pytest.mark.parametrize("blocks", [[], ["google.com"]])
def test_runtime_allow_cannot_override_configured_read_only_or_runtime_block(tmp_path, monkeypatch, blocks):
    allowlist, denylist = _write_policy_files(tmp_path)
    monkeypatch.setattr("aria.core.safety.domain_policy._get_runtime_domain_overrides", lambda: DomainOverrideSnapshot(["google.com"], blocks))
    policy = DomainPolicy(allowlist_path=allowlist, denylist_path=denylist)
    result = policy.check("https://www.google.com/search", "job_apply")
    assert result.action == (DomainAction.BLOCK if blocks else DomainAction.READ_ONLY)


def test_runtime_policy_error_denies_even_configured_allow_and_trusted_scope(tmp_path, monkeypatch):
    from aria.core.hand.guards.domain_guard import RuntimeDomainGuard

    allowlist, denylist = _write_policy_files(tmp_path)
    def unavailable():
        raise OSError("fixture")

    monkeypatch.setattr("aria.core.safety.domain_policy._get_runtime_domain_overrides", unavailable)
    policy = DomainPolicy(allowlist_path=allowlist, denylist_path=denylist, default_action=DomainAction.ALLOW)
    result = policy.check("https://jobs.linkedin.com", "job_apply")
    assert not result.allowed and result.matched_rule == "runtime_policy_unavailable"
    guard = RuntimeDomainGuard()
    guard._policy = policy
    result = guard.evaluate(url="https://jobs.linkedin.com", capability="web.navigate", domain_context="job_apply",
                            approved_domains=["linkedin.com"], session_id="fixture", step_id="fixture")
    assert not result.allowed and not result.require_human
