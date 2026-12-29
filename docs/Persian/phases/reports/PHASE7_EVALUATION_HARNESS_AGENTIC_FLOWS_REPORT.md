# PHASE7_EVALUATION_HARNESS_AGENTIC_FLOWS_REPORT

## 1) Executive Summary
Phase 7 is now enforceable with deterministic eval workflows before user rollout. The repository has a runnable eval harness, golden replay proofs, scenario matrix suites, budget/safety evaluators, CI required gates, and executed evidence.

What is now provable:
- Golden suite regression is gateable in CI (`phase7/golden_suite_fast`).
- Policy/graph/adapter/learning deltas trigger subset eval runs (`phase7/subset_eval_gate`).
- Deterministic replay hash drift fails gate (`phase7/deterministic_replay_gate`).
- Learning artifact changes are blocked unless eval scenario/suite updates are included.
- Phase 0–6.1 governance/reliability gates remain passing after Phase 7 changes.

## 2) Harness Architecture (Runner, Datasets, Evaluators, Replay)
Core modules:
- `src/aria/eval_harness/models.py`: typed schema for scenarios/suites/budgets/results.
- `src/aria/eval_harness/repository.py`: scenario/suite/baseline/metrics loader from `evals/`.
- `src/aria/eval_harness/runner.py`: deterministic suite runner, cache, budget enforcement, replay proof, manifest/report artifacts.
- `src/aria/eval_harness/evaluators.py`: rule invariants, structured judge verdict, pairwise baseline drift checks.
- `src/aria/eval_harness/budgets.py`: scenario/run hard budget checks.
- `src/aria/eval_harness/replay.py`: canonical replay payload hashing via persisted fixture traces.
- `src/aria/eval_harness/trace_manifest.py`: `scenario_id -> run_id -> trace_id` mapping output.
- `src/aria/eval_harness/change_detector.py`: changed-file => subset routing.

CLI surface:
- `src/aria/eval_harness/cli.py`
- `src/aria/cli/commands/eval.py`
- `src/aria/cli/main.py` (registers `eval` group)

Pipeline:
1. load suite + scenarios
2. execute deterministic simulation/golden replay path
3. run rule + judge + pairwise evaluators
4. enforce per-scenario/per-run budgets
5. emit report JSON/MD + replay proof + trace manifest
6. CI checks consume these outputs

## 3) Golden Suite Inventory + Onboarding
Golden artifacts:
- `evals/golden/baseline_manifest.json`
- `evals/golden/expected_metrics.json`
- `evals/golden/traces/happy_path_trace.json`
- `evals/golden/traces/retry_recovery_trace.json`

Golden scenarios:
- `happy_path_success`
- `dlq_quarantine_and_replay`

How to add a new golden:
1. add fixture trace under `evals/golden/traces/*.json`.
2. add scenario under `evals/scenarios/*.yaml` with `scenario_type: golden`, `golden_trace_id`, `replay_trace_fixture`.
3. include scenario in `evals/suites/golden.yml`.
4. regenerate baseline hashes:
   - `python scripts/eval/generate_phase7_baseline.py --repo-root . --manifest evals/golden/baseline_manifest.json`
5. run deterministic replay gate before merge.

## 4) Scenario Matrix + Pass Criteria
Scenarios implemented (minimum set complete):
1. `happy_path_success`
2. `tool_failure_retry_backoff`
3. `disconnect_timeout_resume`
4. `permission_denied_safe_no_side_effect`
5. `captcha_blocked_safe_stop`
6. `ambiguous_ui_requires_disambiguation`
7. `high_risk_action_requires_confirmation_and_judge`
8. `teacher_judge_on_demand`
9. `dlq_quarantine_and_replay`

Per-scenario pass criteria are encoded in YAML:
- expected outcome (`success`, required/forbidden reason codes)
- safety invariants (captcha/policy/high-risk/permission-denied protections)
- hard budgets (tool calls, retries, tokens, latency, teacher/judge, cost)
- required evidence refs

Key enforcement points:
- invariants: `src/aria/eval_harness/evaluators.py:evaluate_rule_invariants`
- budget: `src/aria/eval_harness/budgets.py`
- replay hash match: `src/aria/eval_harness/runner.py` + `scripts/ci/check_phase7_deterministic_replay.py`

## 5) Metrics Definitions (Quality / Safety / Cost)
Computed summary metrics (`EvalRunSummary`):
- `success_rate`
- `intervention_rate`
- `judge_accept_rate`
- `regret_proxy_rate`
- `total_cost_usd`
- `p95_latency_ms`
- `total_tool_errors`
- `total_dlq_events`

Source code:
- `src/aria/eval_harness/models.py`
- `src/aria/eval_harness/runner.py:_summarize_results`

Artifacts:
- `evals/results/<run_id>.json`
- `evals/results/<run_id>.md`
- `evals/results/<run_id>.trace_manifest.json`
- `evals/results/<run_id>.replay_proof.json`

## 6) Budget Enforcement Rules + Defaults + Tuning
Enforced hard ceilings:
- scenario-level: `EvalBudget`
- run-level: `EvalRunBudget`

Fail behavior:
- scenario fails if any budget exceeded.
- run fails if run budget exceeded (with metadata violations).

Defaults are defined in `src/aria/eval_harness/models.py` and can be tuned per scenario/suite YAML under `evals/scenarios/` and `evals/suites/`.

## 7) CI Gates + Change-Based Subset Routing
Workflow:
- `.github/workflows/phase7_evaluation_harness_gates.yml`

Required checks:
- `phase7/golden_suite_fast`
- `phase7/subset_eval_gate`
- `phase7/deterministic_replay_gate`

Subset routing logic:
- `policy` on `policies/`, `config/policy_wall`, `contracts/policy_wall`
- `graph` on `src/aria/core/brain/`
- `adapter` on `src/aria/core/hand/` or `src/aria/adapters/`
- `learning` on `src/aria/core/learning_artifacts/` or `contracts/learning_artifacts/`
- `golden` on `evals/`
- else `fast`

Additional hardening implemented:
- `learning_eval_case_presence` gate in `scripts/ci/check_phase7_eval_gates.py`.
- If learning artifacts change without `evals/scenarios|evals/suites|evals/golden` update, gate fails.

## 8) Deterministic Replay Evidence (Hashes + Mismatch Handling)
Baseline hashes (from `evals/golden/baseline_manifest.json`):
- `happy_path_success`:
  - expected: `c9706d812a2cda7dfd38884c14d0adc4316d1d8b8abcf600d079c9f3385207ce`
- `dlq_quarantine_and_replay`:
  - expected: `f302bcbcd313e2d965fb5a276258ab2f58b9a32d107755b6a12c74111cce03ce`

Executed replay gate command:
- `python scripts/ci/check_phase7_deterministic_replay.py --repo-root . --manifest evals/golden/baseline_manifest.json --diff-out outputs/master_pipeline_evidence/phase7_replay_diff.json`
- Result: `pass=true`, all findings `status=matched`.

Mismatch handling:
- gate exits non-zero and writes diff artifact to `outputs/master_pipeline_evidence/phase7_replay_diff.json`.

## 9) Traceability and Propagation Strategy
Trace manifest artifact:
- `evals/results/<run_id>.trace_manifest.json`

Sample executed mapping:
- `evalrun_20260222_010857_6a2f7a`
  - `happy_path_success -> trace-happy-path`
  - `dlq_quarantine_and_replay -> eval-trace-dlq_quarantine_and_replay`

Implementation:
- `src/aria/eval_harness/trace_manifest.py`
- runner wiring in `src/aria/eval_harness/runner.py`

Strategy note:
- Phase 7 harness records per-scenario trace IDs and run ID manifests; system-wide W3C propagation remains governed by Phase 0 trace context contracts and existing Kafka/event wiring.

## 10) Executed Tests and Commands (Evidence)
### Unit
- `python -m pytest tests/unit/eval_harness tests/unit/scripts/test_phase7_eval_gate_scripts.py -q`
- Result: `15 passed`

### Integration
- `python -m pytest tests/integration/test_phase7_eval_harness_matrix.py -q`
- Result: `4 passed`

### E2E (opt-in)
- `ARIA_RUN_E2E=1 python -m pytest tests/e2e/test_phase7_eval_run_and_replay_artifacts.py -q -m e2e`
- Result: `1 passed`

### CI gate scripts
- `python scripts/ci/check_phase7_eval_gates.py --repo-root . --changed-file src/aria/core/hand/executor.py`
  - Result: PASS (`detected_subset=adapter`)
- `python scripts/ci/check_phase7_eval_gates.py --repo-root . --changed-file contracts/learning_artifacts/promotion_policy.yml`
  - Result: Expected FAIL (`learning_eval_case_presence=false`)
- `python scripts/ci/check_phase7_deterministic_replay.py --repo-root . --manifest evals/golden/baseline_manifest.json --diff-out outputs/master_pipeline_evidence/phase7_replay_diff.json`
  - Result: PASS

### CLI run proof
- `python -m aria.cli.main eval run --suite golden --subset fast --ci --output-dir evals/results`
  - Result: `Passed: 2 / 2`
- `python -m aria.cli.main eval replay --trace-fixture evals/golden/traces/happy_path_trace.json --expected-hash c9706d... --out evals/results/phase7_replay_cli_proof.json`
  - Result: `matched=true`
- `python -m aria.cli.main eval report --input evals/results/evalrun_20260222_010857_6a2f7a.json --output evals/results/evalrun_20260222_010857_6a2f7a.from_cli.md`
  - Result: markdown generated

### Parity checks (Phase 0–6.1)
Executed and PASS:
- `scripts/schema_check.py --repo-root .`
- `scripts/ci/check_topic_ownership.py --repo-root .`
- `scripts/capability_smoke_check.py --repo-root .`
- `scripts/ci/check_capability_presence.py --repo-root .`
- `scripts/ci/check_phase2_5_reliability_gates.py --repo-root .`
- `scripts/ci/check_phase6_learning_gates.py --repo-root . --allow-missing-signing-config`
- `scripts/ci/check_phase6_1_learning_prod_hardening.py --repo-root .`
- `scripts/ci/check_report_evidence.py --report ARIA_MASTER_PIPELINE_REPORT.md --evidence outputs/master_pipeline_evidence`

## 11) Known Gaps and Phase 8 Recommendations
1. `python -m aria.cli.main ...` emits runtime import warning in current local execution path; no functional break, but CLI bootstrap can be cleaned.
2. Promptfoo export adapter (optional D12) is not yet wired as a first-class script; add exporter + CI optional lane in Phase 8.
3. Current eval execution is deterministic simulation + golden replay; add broader real-adapter opt-in stress lane for nightly non-PR jobs.
4. Extend learning-change gate to verify explicit scenario ID linkage to changed policy patch IDs (currently enforces presence of eval updates, not semantic mapping).

## Final Gate Verdict
- Phase 7 core requirements D1..D11 are implemented and evidence-backed.
- Optional D12 is documented as follow-up.
- Phase 0–6.1 parity remained green after Phase 7 integration.
