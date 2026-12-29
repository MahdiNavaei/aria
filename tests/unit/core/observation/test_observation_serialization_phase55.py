from __future__ import annotations

from aria.core.observation.observation_bundle_models import ObservationBundle
from aria.core.observation.observation_serialization import canonical_bundle_json, deterministic_fingerprint, parse_bundle_best_effort, sanitize_compact_summary


def test_phase55_serialization_deterministic_fingerprint_same_payload() -> None:
    p = {'b': 2, 'a': 1}
    assert deterministic_fingerprint(p) == deterministic_fingerprint({'a': 1, 'b': 2})


def test_phase55_parseback_best_effort_accepts_future_additive_fields() -> None:
    raw = {'environment_family': 'web', 'unknown_future': {'x': 1}, 'channels': [{'channel_type': 'web_dom'}]}
    parsed = parse_bundle_best_effort(raw)
    assert isinstance(parsed, dict)
    assert parsed['unknown_future']['x'] == 1


def test_phase55_compact_summary_sanitize_handles_malformed() -> None:
    value = {'k': float('inf'), 'nested': {'x': 'a' * 5000}}
    out = sanitize_compact_summary(value)
    assert out['k'] is None
    assert isinstance(out['nested']['x'], str)


def test_phase55_canonical_bundle_json_stable() -> None:
    b = ObservationBundle(environment_family='tool')
    c1 = canonical_bundle_json(b)
    c2 = canonical_bundle_json(b)
    assert c1 == c2
