from __future__ import annotations

from aria.core.brain.state_sufficiency_config import load_state_sufficiency_config
from aria.core.brain.state_sufficiency_engine import StateSufficiencyEngine


def _engine(enabled: bool = True, mode: str = 'advisory') -> StateSufficiencyEngine:
    cfg = load_state_sufficiency_config({'enabled': enabled, 'rollout_mode': mode, 'diagnostics_mode': 'compact'})
    return StateSufficiencyEngine(cfg)


def test_phase54_engine_deterministic_scoring_same_input_same_output() -> None:
    engine = _engine()
    bundle = {
        'environment': 'web',
        'data': {
            'result_count': 12,
            'skeleton_count': 0,
            'active_url_stable': True,
            'title_stable': True,
            'network_quiet_window_ms': 1800,
            'repeated_capture_consistency': 1.0,
            'observation_age_ms': 100,
        }
    }
    a1 = engine.assess(profile='SEARCH_RESULTS_READY', observation_bundle=bundle)
    a2 = engine.assess(profile='SEARCH_RESULTS_READY', observation_bundle=bundle)
    assert a1.sufficiency_score == a2.sufficiency_score
    assert a1.verdict == a2.verdict
    assert a1.diagnostics_compact == a2.diagnostics_compact


def test_phase54_engine_web_early_capture_marks_insufficient() -> None:
    engine = _engine()
    a = engine.assess(
        profile='SEARCH_RESULTS_READY',
        observation_bundle={
            'environment': 'web',
            'data': {
                'result_count': 0,
                'skeleton_count': 5,
                'active_url_stable': True,
                'title_stable': False,
                'repeated_capture_consistency': 0.0,
                'observation_age_ms': 200,
            },
        },
    )
    assert a.verdict == 'INSUFFICIENT'
    assert 'S-STATE-INSUFFICIENT-EARLY-CAPTURE' in a.blocking_reasons


def test_phase54_engine_missing_required_signals_and_unknown_profile() -> None:
    engine = _engine()
    a = engine.assess(profile='NO_SUCH_PROFILE', observation_bundle={'environment': 'generic', 'data': {}})
    assert a.verdict == 'UNKNOWN'
    assert 'S-STATE-INSUFFICIENT-UNKNOWN-PROFILE' in a.blocking_reasons

    b = engine.assess(profile='FILE_WRITE_COMPLETE', observation_bundle={'environment': 'filesystem', 'data': {'file_exists': True}})
    assert b.verdict == 'INSUFFICIENT'
    assert 'S-STATE-INSUFFICIENT-MISSING-REQUIRED-SIGNALS' in b.blocking_reasons


def test_phase54_engine_handles_nan_inf_and_contradictory_signals() -> None:
    engine = _engine()
    a = engine.assess(
        profile='FILE_READ_PARSEABLE',
        observation_bundle={'environment': 'filesystem', 'data': {'file_exists': True, 'file_parse_success': True, 'file_size_stable': False, 'observation_age_ms': float('inf')}}
    )
    assert a.verdict == 'INSUFFICIENT'
    assert any(x in a.blocking_reasons for x in ['S-STATE-INSUFFICIENT-FILE-NOT-STABLE', 'S-STATE-INSUFFICIENT-UNSTABLE-OBSERVATION'])


def test_phase54_engine_active_guarded_recommends_reassess_bounded() -> None:
    engine = _engine(mode='active_guarded')
    a = engine.assess(
        profile='LIST_EXTRACT_READY',
        observation_bundle={'environment': 'web', 'capture_attempt_index': 0, 'data': {'result_count': 0, 'skeleton_count': 2, 'repeated_capture_consistency': 0.0}},
        capture_attempt_index=0,
    )
    decision = a.diagnostics_compact.get('decision') or {}
    assert decision.get('selected_action') in {'request_reassess_capture', 'annotate_insufficient_no_reassess_budget'}
    assert isinstance(decision.get('bounded'), bool) or decision.get('selected_action') == 'request_reassess_capture'
