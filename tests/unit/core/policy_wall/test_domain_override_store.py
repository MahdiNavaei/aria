from __future__ import annotations

from pathlib import Path

import pytest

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


def test_fresh_missing_store_is_empty_but_observed_disappearance_blocks(tmp_path: Path) -> None:
    import pytest

    from aria.core.policy_wall.domain_override_store import DomainOverrideStoreError

    path = tmp_path / "domains.json"
    store = PolicyWallDomainOverrideStore(path)
    assert store.snapshot().block_domains == []
    assert store.add_domain_to_blocklist("blocked.example")
    assert store.snapshot().block_domains == ["blocked.example"]
    path.unlink()
    with pytest.raises(DomainOverrideStoreError, match="runtime_domain_policy_unavailable"):
        store.snapshot()


def test_invalid_policy_never_disables_blocks_or_gets_overwritten(tmp_path: Path) -> None:
    import pytest

    from aria.core.policy_wall.domain_override_store import DomainOverrideStoreError

    path = tmp_path / "domains.json"
    for corrupt in (b'{', b'[]', b'{}', b'{"allow_domains": [], "block_domains": "blocked.example"}',
                    b'{"allow_domains": [], "block_domains": [42]}', b'\xff'):
        path.write_bytes(corrupt)
        store = PolicyWallDomainOverrideStore(path)
        with pytest.raises(DomainOverrideStoreError):
            store.snapshot()
        with pytest.raises(DomainOverrideStoreError):
            store.add_domain_to_allowlist("allowed.example")
        assert path.read_bytes() == corrupt


def test_unreadable_existing_policy_does_not_use_cached_allow(monkeypatch, tmp_path: Path) -> None:
    import pytest

    from aria.core.policy_wall.domain_override_store import DomainOverrideStoreError

    path = tmp_path / "domains.json"
    store = PolicyWallDomainOverrideStore(path)
    store.add_domain_to_allowlist("allowed.example")
    assert store.snapshot().allow_domains == ["allowed.example"]
    original_read = Path.read_text

    def unreadable(self, *args, **kwargs):
        if self == path:
            raise PermissionError("fixture")
        return original_read(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", unreadable)
    with pytest.raises(DomainOverrideStoreError, match="runtime_domain_policy_unavailable"):
        store.snapshot()


def test_invalid_policy_recovers_only_after_valid_file_repaired(tmp_path: Path) -> None:
    import pytest

    from aria.core.policy_wall.domain_override_store import DomainOverrideStoreError

    path = tmp_path / "domains.json"
    path.write_text("{", encoding="utf-8")
    store = PolicyWallDomainOverrideStore(path)
    with pytest.raises(DomainOverrideStoreError):
        store.snapshot()
    path.unlink()
    with pytest.raises(DomainOverrideStoreError):
        store.snapshot()
    path.write_text('{"allow_domains": [], "block_domains": ["blocked.example"]}', encoding="utf-8")
    assert store.snapshot().block_domains == ["blocked.example"]


@pytest.mark.asyncio
async def test_principal_store_isolated_and_inherits_only_global_denies(monkeypatch, tmp_path: Path):
    from aria.core.policy_wall import domain_override_store as domains
    from aria.core.task_scope import task_runtime_scope

    shared = domains.PolicyWallDomainOverrideStore(tmp_path / "domain_overrides.json")
    monkeypatch.setattr(domains, "_STORE", shared)
    shared.add_domain_to_allowlist("old.example")
    shared.add_domain_to_blocklist("blocked.example")
    alice = domains.get_policy_wall_domain_override_store(principal_id="alice")
    alice.add_domain_to_allowlist("alice.example")
    alice.add_domain_to_blocklist("alice-block.example")
    bob = domains.get_policy_wall_domain_override_store(principal_id="bob")
    assert alice is not bob and alice.path != bob.path
    assert alice.snapshot().allow_domains == ["alice.example"]
    assert set(alice.snapshot().block_domains) == {"alice-block.example", "blocked.example"}
    assert bob.snapshot().allow_domains == []
    assert bob.snapshot().block_domains == ["blocked.example"]
    assert shared.snapshot().allow_domains == ["old.example"]
    assert not alice.remove_domain_from_blocklist("blocked.example")
    assert alice.add_domain_to_allowlist("blocked.example")  # local allow cannot remove global deny
    from aria.core.safety.domain_policy import DomainAction, DomainPolicy
    allowlist = tmp_path / "allowlist.yaml"
    denylist = tmp_path / "denylist.yaml"
    allowlist.write_text("{}\n", encoding="utf-8")
    denylist.write_text("domains: []\n", encoding="utf-8")
    policy = DomainPolicy(allowlist_path=str(allowlist), denylist_path=str(denylist))
    async with task_runtime_scope("task-a", "alice"):
        assert domains.get_policy_wall_domain_override_store() is alice
        assert policy.check("https://alice.example").action is DomainAction.ALLOW
        assert policy.check("https://blocked.example").action is DomainAction.BLOCK
        assert policy.check("https://old.example").action is DomainAction.BLOCK
        with pytest.raises(domains.DomainOverrideStoreError, match="mismatch"):
            domains.get_policy_wall_domain_override_store(principal_id="bob")
    async with task_runtime_scope("task-b", "bob"):
        assert policy.check("https://alice.example").action is DomainAction.BLOCK
        assert policy.check("https://blocked.example").action is DomainAction.BLOCK


def test_old_principal_grants_require_new_exact_review(monkeypatch, tmp_path: Path):
    import json

    from aria.core.policy_wall import domain_override_store as domains

    legacy = domains.PolicyWallDomainOverrideStore(tmp_path / "domains.json")
    monkeypatch.setattr(domains, "_STORE", legacy)
    store = domains.get_policy_wall_domain_override_store(principal_id="alice")
    store.path.parent.mkdir(parents=True)
    old = {
        "schema_version": 1,
        "allow_domains": ["old.example"],
        "block_domains": ["blocked.example"],
        "audit_log": [],
    }
    store.path.write_text(json.dumps(old), encoding="utf-8")
    assert store.snapshot().allow_domains == []
    assert store.snapshot().block_domains == ["blocked.example"]
    assert json.loads(store.path.read_text()) == old
    assert store.add_domain_to_allowlist("https://WWW.new.example./path")
    assert store.snapshot().allow_domains == ["www.new.example"]
    assert store.snapshot().block_domains == ["blocked.example"]
    assert json.loads(store.path.read_text())["schema_version"] == 2
    reopened = domains.PolicyWallDomainOverrideStore(store.path, global_denies=legacy)
    assert reopened.snapshot().allow_domains == ["www.new.example"]
    assert not reopened.snapshot().allows_runtime_url("https://new.example")
    assert not reopened.snapshot().allows_runtime_url("https://sub.www.new.example")
    assert reopened.snapshot().allows_runtime_url("https://WWW.NEW.EXAMPLE./")
    assert not reopened.remove_domain_from_allowlist("new.example")
    assert reopened.remove_domain_from_allowlist("www.new.example")
    assert reopened.snapshot().allow_domains == []
