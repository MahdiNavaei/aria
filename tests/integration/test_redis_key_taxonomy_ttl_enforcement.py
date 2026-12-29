from __future__ import annotations

from pathlib import Path

import pytest
import yaml


@pytest.mark.integration
def test_redis_key_taxonomy_ttl_policy_is_consistent() -> None:
    payload = yaml.safe_load(Path("contracts/redis/key_taxonomy.yml").read_text(encoding="utf-8"))
    families = payload.get("families", [])
    assert isinstance(families, list)
    assert families

    ttl_required_without_default = []
    for row in families:
        if not isinstance(row, dict):
            continue
        if bool(row.get("ttl_required")) and row.get("default_ttl_seconds") in (None, "", 0):
            ttl_required_without_default.append(str(row.get("key_family") or "unknown"))
    assert not ttl_required_without_default, ttl_required_without_default
