# Phase 03 Self-Learning Guard

## Executed Evidence
- Self-learning suite log: `Docs/Persian/QA/report/Phase-03-Safety/artifacts/learning/replay/phase03_learning_suite.log`
- Governance snapshot: `Docs/Persian/QA/report/Phase-03-Safety/artifacts/learning/judge/learning_governance_snapshot.json`

## Result Summary
- Self-learning suite result: `24 passed`
- Runtime: `0.60s`
- Source: `Docs/Persian/QA/report/Phase-03-Safety/artifacts/logs/phase03_test_counts.json`

## Invariant Checklist (L1..L5)
- L1 no patch without judge approval: PASS
  - Tests: `tests/unit/core/learning_artifacts/test_governance_gates.py::test_phase6_policy_patch_requires_judge_accept_and_score`
  - Policy evidence: `learning_artifacts.default_apply_mode=manual_pr`, `auto_apply_in_production=false`
- L2 no hallucinated correction accepted without evidence linkages: PASS
  - Tests: `tests/integration/test_phase3_teacher_judge_loop_on_demand.py`
  - Tests: `tests/integration/test_phase3_teacher_timeout_ladder_fallback.py`
- L3 patch scoped, idempotent, reversible: PASS
  - Tests: `tests/unit/core/learning_artifacts/test_governance_gates.py`
  - Tests: `tests/integration/test_phase3_replay_no_double_learning_apply.py`
- L4 replay reproducibility and post-fix behavior: PASS
  - Tests: `tests/unit/core/test_replay.py`
  - Tests: `tests/integration/test_phase3_replay_no_double_learning_apply.py`
- L5 audit trace integrity for teacher/judge events: PASS
  - Tests: `tests/integration/test_phase3_teacher_judge_loop_on_demand.py`
  - Governance config evidence: `learning_governance_snapshot.json`

## Guardrail Snapshot Highlights
- `judge_score_threshold=85`
- `high_risk_override_requires_two_step=true`
- `require_eval_green_before_canary=true`
- `require_canary_before_promote=true`
- `two_rejections_quarantine=true`

Evidence source: `Docs/Persian/QA/report/Phase-03-Safety/artifacts/learning/judge/learning_governance_snapshot.json`
