from __future__ import annotations

from aria.core.observation.observation_stability import analyze_capture_stability


def test_phase55_stability_converged_when_captures_equal() -> None:
    s = analyze_capture_stability([{'result_count': 10, 'title': 'A'}, {'title': 'A', 'result_count': 10}], selected_keys=['result_count', 'title'])
    assert s.repeated_capture_count == 2
    assert s.consistency_score == 1.0
    assert s.convergence_verdict == 'converged'


def test_phase55_stability_detects_changed_keys() -> None:
    s = analyze_capture_stability([{'result_count': 0, 'skeleton_count': 5}, {'result_count': 12, 'skeleton_count': 0}], selected_keys=['result_count', 'skeleton_count'])
    assert s.consistency_score < 0.5
    assert 'result_count' in s.changed_keys
    assert 'skeleton_count' in s.changed_keys


def test_phase55_stability_deterministic_for_reordered_keys() -> None:
    a = analyze_capture_stability([{'a': 1, 'b': 2}, {'b': 2, 'a': 1}])
    b = analyze_capture_stability([{'b': 2, 'a': 1}, {'a': 1, 'b': 2}])
    assert a.comparison_fingerprint == b.comparison_fingerprint
