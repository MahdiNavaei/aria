from __future__ import annotations

from aria.core.observation.observation_fabric_config import load_observation_fabric_config
from aria.core.observation.observation_fabric_engine import ObservationFabricEngine
from aria.core.brain.state_sufficiency_config import load_state_sufficiency_config
from aria.core.brain.state_sufficiency_engine import StateSufficiencyEngine


def test_phase55_phase54_handshake_bundle_to_sufficiency_assessment() -> None:
    phase55 = ObservationFabricEngine(
        load_observation_fabric_config(
            {
                'enabled': True,
                'rollout_mode': 'advisory',
                'capture_policy': {'repeated_capture_strategy': 'bounded', 'repeated_capture_count': 2},
            }
        )
    )
    bundle_ctx = phase55.build_executor_feedback(
        state={'session_id': 's', 'user_id': 'u', 'domain': 'job_apply', 'memory_context': {}},
        capability='web.extract',
        parameters={'instruction': 'extract rows'},
        execution_result_payload={'rows': [], 'result_count': 12, 'skeleton_count': 0, 'repeated_capture_consistency': 1.0, 'title': 'Search'},
        execution_success=True,
    )
    compact = bundle_ctx['observation_fabric_summary_compact']
    assert isinstance(compact, dict)
    phase54 = StateSufficiencyEngine(load_state_sufficiency_config({'enabled': True, 'rollout_mode': 'advisory'}))
    out = phase54.build_executor_feedback(
        state={'memory_context': {'state_sufficiency_phase54_runtime': {'capture_attempt_index': 0}}},
        capability='web.extract',
        parameters={'instruction': 'extract rows'},
        execution_result_payload={'observation_fabric_summary': compact},
        execution_success=True,
    )
    assessment = out['state_sufficiency_assessment']
    assert assessment['profile'] in {'LIST_EXTRACT_READY', 'SEARCH_RESULTS_READY', 'GENERIC_OBSERVATION_SUFFICIENT'}
    # handshake path should transfer signal values into Phase54 adapter path
    assert isinstance(out['state_sufficiency_summary_compact'], dict)
