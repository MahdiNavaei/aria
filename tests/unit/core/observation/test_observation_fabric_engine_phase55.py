from __future__ import annotations

from copy import deepcopy

from aria.core.observation.observation_fabric_config import load_observation_fabric_config
from aria.core.observation.observation_fabric_engine import ObservationFabricEngine


def _engine(mode: str = 'advisory') -> ObservationFabricEngine:
    cfg = load_observation_fabric_config(
        {
            'enabled': True,
            'rollout_mode': mode,
            'capture_policy': {
                'repeated_capture_strategy': 'bounded',
                'repeated_capture_count': 3,
                'payload_max_bytes': 1800,
                'payload_max_channel_count': 8,
                'payload_max_signals_per_channel': 12,
                'payload_max_list_items': 6,
                'payload_max_str_chars': 80,
                'stability_selected_keys': {
                    'web': ['result_count', 'skeleton_count', 'title', 'current_url', 'link_count'],
                    'filesystem': ['file_size', 'file_size_stable', 'file_parse_success'],
                    'tool': ['stdout_hash', 'exit_code', 'connector_status'],
                    'desktop': ['window_focus', 'process_busy', 'control_tree_count'],
                },
            },
        }
    )
    return ObservationFabricEngine(cfg)


def test_phase55_web_unstable_capture_bundle_contains_stability_and_channels() -> None:
    engine = _engine()
    bundle = engine.capture_bundle(
        environment_family='web',
        observation_data={'current_url': 'https://x/search', 'title': 'Search', 'result_count': 0, 'skeleton_count': 4, 'link_count': 10, 'captured_at_ms': 1},
        repeated_capture_observations=[
            {'current_url': 'https://x/search', 'title': 'Search', 'result_count': 3, 'skeleton_count': 2, 'link_count': 15},
            {'current_url': 'https://x/search', 'title': 'Search', 'result_count': 12, 'skeleton_count': 0, 'link_count': 20},
        ],
    )
    compact = bundle.compact_summary or {}
    assert bundle.environment_family == 'web'
    assert any(c.channel_type == 'web_dom' for c in bundle.channels)
    assert ((compact.get('stability') or {}).get('repeated_capture_count')) == 3
    assert ((compact.get('stability') or {}).get('consistency_score')) < 1.0


def test_phase55_web_stabilized_capture_converges() -> None:
    engine = _engine()
    repeated = [{'current_url': 'https://x/search', 'title': 'Search', 'result_count': 12, 'skeleton_count': 0, 'link_count': 20}] * 2
    bundle = engine.capture_bundle(
        environment_family='web',
        observation_data={'current_url': 'https://x/search', 'title': 'Search', 'result_count': 12, 'skeleton_count': 0, 'link_count': 20},
        repeated_capture_observations=repeated,
    )
    stability = (bundle.compact_summary or {}).get('stability') or {}
    assert stability.get('consistency_score') == 1.0
    assert stability.get('convergence_verdict') in {'converged', 'single_capture'}


def test_phase55_filesystem_file_write_stabilization_signals_present() -> None:
    engine = _engine()
    bundle = engine.capture_bundle(
        environment_family='filesystem',
        observation_data={'file_exists': True, 'file_size': 100, 'file_size_stable': False, 'file_parse_success': False, 'sheet_count': 0},
        repeated_capture_observations=[{'file_exists': True, 'file_size': 120, 'file_size_stable': True, 'file_parse_success': True, 'sheet_count': 1}],
    )
    signal_values = (bundle.compact_summary or {}).get('signal_values') or {}
    assert 'file_size_stable' in signal_values
    assert 'file_parse_success' in signal_values


def test_phase55_cli_tool_settle_channels_split_process_and_output() -> None:
    engine = _engine()
    bundle = engine.capture_bundle(
        environment_family='tool',
        observation_data={'stdout_stable': False, 'exit_code': None, 'connector_status': 'running', 'connector_status_terminal': False, 'stdout_hash': 'h1'},
        repeated_capture_observations=[{'stdout_stable': True, 'exit_code': 0, 'connector_status': 'succeeded', 'connector_status_terminal': True, 'stdout_hash': 'h2'}],
    )
    channel_types = {c.channel_type for c in bundle.channels}
    assert 'cli_process_state' in channel_types
    assert 'cli_output_state' in channel_types


def test_phase55_desktop_synthetic_focus_busy_instability() -> None:
    engine = _engine()
    bundle = engine.capture_bundle(
        environment_family='desktop',
        observation_data={'window_focus': False, 'process_busy': True, 'control_tree_count': 2},
        repeated_capture_observations=[{'window_focus': True, 'process_busy': False, 'control_tree_count': 8}],
    )
    stability = (bundle.compact_summary or {}).get('stability') or {}
    assert 'window_focus' in (stability.get('changed_keys') or [])


def test_phase55_payload_caps_and_truncation_markers_for_huge_inputs() -> None:
    engine = _engine()
    huge = {'stdout': 'TOKEN=' + ('x' * 5000), 'links': [f'https://e/{i}' for i in range(100)]}
    bundle = engine.capture_bundle(environment_family='tool', observation_data=huge)
    compact = bundle.compact_summary or {}
    comp = compact.get('summary_compaction') or {}
    assert 'truncated' in comp
    assert isinstance(comp.get('truncated'), bool)


def test_phase55_deterministic_compact_summary_when_inputs_and_capture_meta_same() -> None:
    engine = _engine()
    data = {'current_url': 'https://x', 'title': 'A', 'result_count': 5, 'skeleton_count': 0, 'captured_at_ms': 123456}
    b1 = engine.capture_bundle(environment_family='web', observation_data=deepcopy(data), capture_sequence_index=1, attempt_index=2)
    b2 = engine.capture_bundle(environment_family='web', observation_data=deepcopy(data), capture_sequence_index=1, attempt_index=2)
    c1 = dict(b1.compact_summary or {})
    c2 = dict(b2.compact_summary or {})
    # capture timestamp may still differ in runtime implementation; compare deterministic semantics excluding timestamp field
    c1_cap = ((c1.get('capture') or {}).copy())
    c2_cap = ((c2.get('capture') or {}).copy())
    c1_cap.pop('capture_timestamp', None)
    c2_cap.pop('capture_timestamp', None)
    c1['capture'] = c1_cap
    c2['capture'] = c2_cap
    c1.pop('summary_fingerprint', None)
    c2.pop('summary_fingerprint', None)
    assert c1 == c2


def test_phase55_repeated_capture_boundedness_enforced() -> None:
    engine = _engine()
    extras = [{'result_count': i} for i in range(10)]
    bundle = engine.capture_bundle(environment_family='web', observation_data={'result_count': 0}, repeated_capture_observations=extras)
    stability = bundle.stability_metadata
    assert stability is not None
    assert stability.repeated_capture_count <= 3


def test_phase55_unknown_environment_fallback_generic_channel() -> None:
    engine = _engine()
    bundle = engine.capture_bundle(environment_family='mystery', observation_data={'artifact_hash': 'h'})
    assert any(c.channel_type == 'generic_runtime_state' for c in bundle.channels)
