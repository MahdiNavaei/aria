from __future__ import annotations

import hashlib

from aria.core.learning.skill_extractor import SkillExtractor


def test_trace_signature_uses_full_sha256_digest() -> None:
    extractor = SkillExtractor.__new__(SkillExtractor)
    trace = {
        "domain": "web",
        "goal": "extract offers",
        "actions": [{"capability": "web.extract"}, {"capability": "web.navigate"}],
    }

    actual = extractor._compute_trace_signature(trace)
    expected_material = "web:extract offers:web.extract|web.navigate"

    assert actual == hashlib.sha256(expected_material.encode()).hexdigest()
    assert len(actual) == 64
