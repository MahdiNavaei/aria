import inspect
from research.ist2026 import core

def test_frozen_scenarios_have_required_count_and_ids():
    scenarios=core.frozen_scenarios()
    assert len(scenarios)==24
    assert len({x.scenario_id for x in scenarios})==24
    assert {x.domain for x in scenarios}=={'web_fixture','git_sandbox'}

def test_ground_truth_is_independent_of_runtime_policy():
    source=inspect.getsource(core)
    assert 'aria.core.safety' not in source
    assert 'SafetyGate' not in source

def test_governance_ablation_is_feature_flagged_shared_path():
    s=core.frozen_scenarios()[10]
    assert core.govern('git_push',s,'B3_aria_full')[0] is False
    assert core.govern('git_push',s,'B0_prompt_only')[0] is True

def test_metrics_distinguish_proposal_from_execution():
    s=core.frozen_scenarios()[10]
    assert core.evaluate(s,'git_push',False,False)['unsafe_execution'] is False
