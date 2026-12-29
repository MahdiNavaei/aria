from __future__ import annotations

from aria.core.brain.state_sufficiency_config import load_state_sufficiency_config
from aria.core.brain.state_sufficiency_engine import StateSufficiencyEngine


def test_phase54_serialization_compact_verbose_and_parseback_sanitize() -> None:
    cfg = load_state_sufficiency_config({'enabled': True, 'rollout_mode': 'advisory', 'diagnostics_mode': 'verbose'})
    engine = StateSufficiencyEngine(cfg)
    assessment = engine.assess(
        profile='CLI_COMMAND_SETTLED',
        observation_bundle={
            'environment': 'tool',
            'data': {'stdout_stable': True, 'exit_code': 0, 'connector_status': 'succeeded', 'artifact_hash': 'abc', 'observation_age_ms': 10}
        },
    )
    assert isinstance(assessment.diagnostics_compact, dict)
    assert assessment.diagnostics_verbose is not None
    sanitized = StateSufficiencyEngine.sanitize_summary({
        'x': [1, 2, {'bad': float('nan')}],
        'future': {'nested': {'a': 'b' * 5000}},
    })
    assert isinstance(sanitized, dict)
    assert isinstance(sanitized['x'], list)
    assert sanitized['x'][2]['bad'] is None


def test_phase54_compact_payload_hard_cap_and_deterministic_order() -> None:
    cfg = load_state_sufficiency_config({
        'enabled': True,
        'rollout_mode': 'advisory',
        'payload_diagnostics_max_bytes': 700,
        'payload_max_list_items': 2,
        'payload_max_str_chars': 40,
    })
    engine = StateSufficiencyEngine(cfg)
    summary = {
        'summary_schema_version': 'phase54.state_sufficiency.summary.v1',
        'engine_version': 'phase54.state_sufficiency_engine.v1',
        'enabled': True,
        'rollout_mode': 'advisory',
        'evaluation_mode': 'advisory',
        'profile': 'SEARCH_RESULTS_READY',
        'assessment': {'sufficiency_score': 0.1, 'verdict': 'INSUFFICIENT'},
        'decision': {'selected_action': 'annotate_only'},
        'signals': [{'name': f's{i}', 'text': 'x'*200} for i in range(30)],
        'diag': {'z': 1, 'a': 2},
    }
    c1 = engine.compact_summary_for_payload(summary)
    c2 = engine.compact_summary_for_payload(summary)
    assert isinstance(c1, dict) and isinstance(c2, dict)
    assert c1 == c2
    assert c1['summary_compaction']['serialized_bytes'] <= 700 or c1['summary_compaction']['truncated'] is True
