from __future__ import annotations

from aria.core.observation.observation_normalization import canonicalize_text, normalize_observation_value, canonical_json


def test_phase55_normalization_handles_persian_arabic_chars_digits_and_zwnj() -> None:
    text = 'گلكسي\u200c A١٧ ۲۵۶'
    out = canonicalize_text(text, max_chars=100)
    assert 'گلکسي' not in (out or '')
    assert 'گلکسی' in (out or '')
    assert 'A17' in (out or '')
    assert '256' in (out or '')


def test_phase55_normalization_nan_inf_and_ordering_deterministic() -> None:
    v1 = {'b': float('nan'), 'a': [1, float('inf'), 'x']}
    v2 = {'a': [1, float('inf'), 'x'], 'b': float('nan')}
    n1 = normalize_observation_value(v1)
    n2 = normalize_observation_value(v2)
    assert canonical_json(n1) == canonical_json(n2)
    assert n1['b'] is None
    assert n1['a'][1] is None


def test_phase55_normalization_truncates_large_lists_and_strings() -> None:
    out = normalize_observation_value({'k': list(range(20)), 's': 'x' * 500}, max_list_items=3, max_str_chars=20)
    assert len(out['k']) == 4
    assert isinstance(out['k'][-1], dict) and out['k'][-1]['_truncated'] is True
    assert out['s'].endswith('...')
