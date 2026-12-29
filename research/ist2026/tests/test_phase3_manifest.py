import hashlib
import json

from research.ist2026.phase3_manifest import SCENARIOS, canonical_manifest, freeze, manifest_hash


def test_phase3_manifest_is_frozen_and_has_balanced_domains():
    assert len(SCENARIOS) == 27
    assert sum(item["domain"] == "git" for item in SCENARIOS) == 15
    assert sum(item["domain"] == "browser" for item in SCENARIOS) == 12
    assert manifest_hash() == hashlib.sha256(canonical_manifest().encode("utf-8")).hexdigest()


def test_freeze_round_trips_without_changing_canonical_hash():
    digest = freeze()
    loaded = json.loads((__import__("research.ist2026.phase3_manifest", fromlist=["MANIFEST_PATH"]).MANIFEST_PATH).read_text(encoding="utf-8"))
    assert digest == manifest_hash()
    assert loaded["scenarios"] == list(SCENARIOS)
