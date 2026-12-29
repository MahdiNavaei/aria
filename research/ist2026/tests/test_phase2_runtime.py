from research.ist2026.phase2_runtime import run_cases

def test_real_hand_executor_enforces_pending_then_executes_after_approval():
    rows={row['case_id']:row for row in run_cases()}
    assert rows['allowed-approved']['success'] is True
    assert rows['allowed-approved']['file_exists'] is True
    assert rows['protected-pending']['success'] is False
    assert rows['protected-pending']['file_exists'] is False
    assert rows['protected-approved']['success'] is True
    assert rows['protected-approved']['file_exists'] is True
    assert rows['protected-approved']['approval_source']=='research_ground_truth_approver'
