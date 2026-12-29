from __future__ import annotations

from pathlib import Path

from aria.core.policy_wall.domain_override_store import PolicyWallDomainOverrideStore


def test_domain_override_store_add_remove_roundtrip(tmp_path: Path) -> None:
    store = PolicyWallDomainOverrideStore(path=tmp_path / "domain_overrides.json")

    assert store.add_domain_to_allowlist("https://www.digikala.com", source="test") is True
    assert store.add_domain_to_blocklist("evil.example", source="test") is True

    snap = store.snapshot()
    assert "digikala.com" in snap.allow_domains
    assert "evil.example" in snap.block_domains

    assert store.remove_domain_from_allowlist("digikala.com", source="test") is True
    assert store.remove_domain_from_blocklist("evil.example", source="test") is True
    assert store.remove_domain_from_allowlist("digikala.com", source="test") is False

    snap2 = store.snapshot()
    assert "digikala.com" not in snap2.allow_domains
    assert "evil.example" not in snap2.block_domains
