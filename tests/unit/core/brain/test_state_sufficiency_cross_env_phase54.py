from __future__ import annotations

from aria.core.brain.state_sufficiency_config import load_state_sufficiency_config
from aria.core.brain.state_sufficiency_engine import StateSufficiencyEngine


def _engine() -> StateSufficiencyEngine:
    return StateSufficiencyEngine(load_state_sufficiency_config({'enabled': True, 'rollout_mode': 'advisory'}))


def test_phase54_cross_env_web_stabilized_recapture_sufficient() -> None:
    engine = _engine()
    a = engine.assess(profile='LIST_EXTRACT_READY', observation_bundle={'environment': 'web', 'data': {'result_count': 10, 'skeleton_count': 0, 'repeated_capture_consistency': 1.0, 'target_keyword_presence': True, 'observation_age_ms': 50}})
    assert a.verdict == 'SUFFICIENT'


def test_phase54_cross_env_file_unstable_then_stable() -> None:
    engine = _engine()
    a = engine.assess(profile='FILE_WRITE_COMPLETE', observation_bundle={'environment': 'filesystem', 'data': {'file_exists': True, 'file_size_stable': False}})
    b = engine.assess(profile='FILE_WRITE_COMPLETE', observation_bundle={'environment': 'filesystem', 'data': {'file_exists': True, 'file_size_stable': True, 'observation_age_ms': 10}})
    assert a.verdict == 'INSUFFICIENT'
    assert b.verdict in {'SUFFICIENT', 'INSUFFICIENT'}
    assert b.sufficiency_score >= a.sufficiency_score


def test_phase54_cross_env_cli_unstable_then_settled() -> None:
    engine = _engine()
    a = engine.assess(profile='CLI_COMMAND_SETTLED', observation_bundle={'environment': 'tool', 'data': {'stdout_stable': False, 'exit_code_present': False}})
    b = engine.assess(profile='CLI_COMMAND_SETTLED', observation_bundle={'environment': 'tool', 'data': {'stdout_stable': True, 'exit_code': 0, 'connector_status': 'succeeded'}})
    assert a.verdict == 'INSUFFICIENT'
    assert b.sufficiency_score > a.sufficiency_score


def test_phase54_cross_env_spreadsheet_missing_columns_insufficient() -> None:
    engine = _engine()
    a = engine.assess(profile='SPREADSHEET_SCHEMA_READY', observation_bundle={'environment': 'filesystem', 'data': {'file_parse_success': True, 'expected_columns_present': [], 'sheet_count': 1}})
    assert a.verdict == 'INSUFFICIENT'


def test_phase54_cross_env_unknown_bundle_shape_graceful_fallback() -> None:
    engine = _engine()
    a = engine.assess(profile='GENERIC_OBSERVATION_SUFFICIENT', observation_bundle={'weird': {'nested': 'x'}})
    assert a.verdict in {'UNKNOWN', 'INSUFFICIENT', 'SUFFICIENT'}
    assert isinstance(a.diagnostics_compact, dict)
