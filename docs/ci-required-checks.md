# CI Required Checks (Phase 0 + 2.5 + 4 + 5 + 6 + 6.1 + 7 + 8 + 9 + 10)

## Stable Required Check Names
Use these exact check names in branch protection / rulesets:
- `phase0/schema_governance_check`
- `phase0/topic_ownership_check`
- `phase0/capability_guard`
- `phase0/master_report_evidence_gate`
- `phase2.5/reliability_contract_gates`
- `phase2.5/reliability_test_slice`
- `phase2.5/reliability_evidence_manifest_gate`
- `phase4/security_policy_tests`
- `phase4/security_supply_chain_gates`
- `phase4/security_governance_parity`
- `phase5/tooling_sandbox_gates`
- `phase5/tooling_sandbox_tests`
- `phase6/learning_artifacts_gates`
- `phase6/learning_artifacts_tests`
- `phase6.1/learning_prod_hardening_gates`
- `phase6.1/learning_prod_tests`
- `phase6.1/soak_canary_nightly`
- `phase7/golden_suite_fast`
- `phase7/subset_eval_gate`
- `phase7/deterministic_replay_gate`
- `phase8/ops_readiness_gates`
- `phase8/ops_tests`
- `phase9/perf_budgets_gate`
- `phase9/permissions_ux_gate`
- `phase9/ui_api_contracts_gate`
- `phase9/e2e_vital_scenarios_gate`
- `phase9/soak_readiness_gate`
- `phase9/canary_flags_gate`
- `phase9/kill_switch_readiness_gate`
- `phase9/parity_0_to_8`
- `phase10/load_soak_canary_gate`
- `phase10/smoke_load_profile`
- `phase10/parity_0_to_9`

Workflow source:
- `.github/workflows/phase0_release_gates.yml`
- `.github/workflows/phase2_5_reliability_gates.yml`
- `.github/workflows/phase4_security_wall_gates.yml`
- `.github/workflows/phase5_tooling_sandbox_gates.yml`
- `.github/workflows/phase6_learning_artifacts_gates.yml`
- `.github/workflows/phase6_1_learning_prod_hardening_gates.yml`
- `.github/workflows/phase6_1_soak_canary_nightly.yml`
- `.github/workflows/phase7_evaluation_harness_gates.yml`
- `.github/workflows/phase8_observability_ops_gates.yml`
- `.github/workflows/phase9_v1_product_readiness_gates.yml`
- `.github/workflows/phase10_v1_load_soak_canary_launch_gates.yml`

## What Each Check Covers
- `phase0/schema_governance_check`
  - schema validity, compatibility policy coverage, version bump checks, schema upgrade-order guard.
- `phase0/topic_ownership_check`
  - topic references in code must exist in `contracts/kafka/topics.yml`.
- `phase0/capability_guard`
  - V1 capability inventory smoke and no-deletion guard.
- `phase0/master_report_evidence_gate`
  - master pipeline report generation and evidence manifest validation.
- `phase2.5/reliability_contract_gates`
  - static/runtime reliability contract checks:
  - irreversible action idempotency propagation,
  - envelope operation/action/idempotency enforcement,
  - DLQ reason_code + fingerprint fields.
- `phase2.5/reliability_test_slice`
  - phase2.5 unit/integration reliability slices:
  - effect ledger idempotency,
  - replay mode guardrails,
  - DLQ triage grouping,
  - load/backpressure and chaos-lite checks.
- `phase2.5/reliability_evidence_manifest_gate`
  - generates `outputs/master_pipeline_evidence/reliability_manifest.json`
  - verifies required reliability evidence files exist.
- `phase4/security_policy_tests`
  - policy wall input/action firewall unit + integration slices
  - redaction fail-closed behavior checks
- `phase4/security_supply_chain_gates`
  - Semgrep SAST
  - vendor pinning contract validation
  - raw PII/secret scan in fixtures/log artifacts
  - SBOM + provenance artifact generation
  - strict signing config requirement (`ARIA_SIGNING_KEY_REF`)
- `phase4/security_governance_parity`
  - re-runs phase0 + phase2.5 governance gates unchanged
- `phase5/tooling_sandbox_gates`
  - phase5 tooling evidence/sandbox/trust/remote-runner security contract checks.
- `phase5/tooling_sandbox_tests`
  - phase5 unit/integration test slice for safe/unsafe execution, remote-runner isolation, and CI simulation.
- `phase6/learning_artifacts_gates`
  - learning auto-apply defaults, retention policy validity, promotion contract checks, and phase5 base parity.
- `phase6/learning_artifacts_tests`
  - phase6 unit/integration tests for lifecycle, replay safety, rollback triggers, and remote-runner security.
- `phase6.1/learning_prod_hardening_gates`
  - production hardening checks: remote allowlist guard, sandbox probe gate, strict signing config, break-glass evidence, attribution completeness, threshold proposal job, soak canary job, backend digest parity, no-PII invariant.
- `phase6.1/learning_prod_tests`
  - phase6.1 unit/integration tests for allowlist fail-closed, break-glass audit trail, threshold tuning, attribution, and optimistic conflict handling.
- `phase6.1/soak_canary_nightly`
  - nightly non-promoting soak canary report generation for drift/noise detection.
- `phase7/golden_suite_fast`
  - required pre-merge deterministic golden subset (`aria eval run --suite golden --subset fast --ci`).
- `phase7/subset_eval_gate`
  - maps changed files to required subset (`policy/adapter/graph/learning`) and runs targeted suite.
- `phase7/deterministic_replay_gate`
  - validates replay hashes for baseline fixtures and emits replay diff artifact on mismatch.
- `phase8/ops_readiness_gates`
  - validates telemetry contract, dashboard/alerts/runbook linkage, SLO definition presence, and soak schema/sample integrity.
- `phase8/ops_tests`
  - runs phase8 unit/integration slices for telemetry contract/gate scripts and observability metric emission sanity.
- `phase9/perf_budgets_gate`
  - validates performance budgets and baseline snapshot against CWV/resource thresholds.
- `phase9/permissions_ux_gate`
  - validates permissions UX docs, scope mapping contract, no-store token handling, and revoke audit path presence.
- `phase9/ui_api_contracts_gate`
  - validates Phase9 OpenAPI/consumer contract and endpoint coverage for golden path + integration state APIs.
- `phase9/e2e_vital_scenarios_gate`
  - runs required Phase9 E2E scenarios: success, error recovery, integration disconnect.
- `phase9/soak_readiness_gate`
  - verifies load/soak configuration assets and sample metrics schema coverage.
- `phase9/canary_flags_gate`
  - validates canary rollout docs, attribution tokens (`rollout_cohort`, `flag_set_version`, `journey_id`) and flag manifest.
- `phase9/kill_switch_readiness_gate`
  - validates kill-switch inventory + drill script and executes drill for degraded-mode assertions.
- `phase9/parity_0_to_8`
  - executes prior phase governance/reliability/ops checks to prevent regression drift.
- `phase10/load_soak_canary_gate`
  - executes phase10 gate script, validates D1..D10 evidence presence, runs smoke profiles, incident drills, and internal tools validation.
- `phase10/smoke_load_profile`
  - runs deterministic-safe smoke load profile and enforces threshold evaluation output.
- `phase10/parity_0_to_9`
  - re-runs earlier phase governance/reliability/ops checks to prevent launch-readiness regressions.

## Common Failure Modes and Fixes
1. Check name mismatch in branch protection
   - Fix: copy names exactly from workflow job `name` fields.
2. Required check does not appear on PR
   - Fix: ensure workflow triggers include `pull_request` and path filters are not excluding files.
3. Job renamed in workflow
   - Fix: update branch protection/ruleset required checks to new names or revert rename.
4. Schema guard fails on upgrade-order note
   - Fix: add `docs/schema-changes/YYYY-MM-DD*.md` with consumer-first rollout sections.
5. Report evidence check fails
   - Fix: regenerate report/evidence using command documented in workflow.
6. Phase2.5 check names do not appear in PR status list
   - Fix: ensure `.github/workflows/phase2_5_reliability_gates.yml` is present on default branch and triggers on `pull_request`.
7. Reliability evidence manifest gate fails
   - Fix: run `python scripts/generate_reliability_evidence_manifest.py --repo-root . --out outputs/master_pipeline_evidence/reliability_manifest.json`.
8. Phase4 supply-chain gate fails due missing signing config
   - Fix: set `ARIA_SIGNING_KEY_REF` (and optionally `ARIA_PROVENANCE_BUILDER_ID`) in CI secrets.
9. Phase4 policy tests fail on allowlist mismatch
   - Fix: update `config/safety.yaml` `policy_wall.allowlist` and/or request metadata approval flow.
10. Phase5 tooling gate fails on signing strict mode
   - Fix: provide `ARIA_SIGNING_KEY_REF` in CI (and required Phase5 signing/env secrets).
11. Phase6 learning gate fails on signing config
   - Fix: set `ARIA_SIGNING_KEY_REF` and `ARIA_LEARNING_SIGNING_SECRET` in CI secrets.
12. Phase6.1 hardening gate fails on prod remote-runner allowlist
   - Fix: set `TOOLING_REMOTE_RUNNER_ALLOWED_IDENTITIES` and `TOOLING_REMOTE_RUNNER_EXPECTED_IDENTITY`.
13. Phase6.1 hardening gate fails on break-glass evidence
   - Fix: break-glass is disabled in CI by default; only enable with drill flag and ensure both audit log + manifest are written.
14. Phase6.1 soak job exists but branch protection expects PR status
   - Fix: keep `phase6.1/soak_canary_nightly` informational/scheduled and require only PR-triggered checks for merge.
15. Phase7 deterministic replay gate fails due missing expected hashes
   - Fix: run `python scripts/eval/generate_phase7_baseline.py --repo-root . --manifest evals/golden/baseline_manifest.json` and commit updated manifest.
16. Phase7 subset gate fails unexpectedly on PR
   - Fix: inspect `detected_subset` and `subset_reason` in gate output; adjust scenario tags or changed-file mapping in `src/aria/eval_harness/change_detector.py`.
17. Phase7 subset gate fails with `learning_eval_case_presence=false`
   - Fix: when learning artifacts change, include matching updates under `evals/scenarios/`, `evals/suites/`, or `evals/golden/` in the same PR.
18. Phase8 ops readiness gate fails on alert/runbook linkage
   - Fix: ensure every alert rule annotation includes `dashboard` and `runbook`, and the referenced runbook file exists.
19. Phase8 ops readiness gate fails on soak validation
   - Fix: update `observability/soak/soak_report.schema.json` and `observability/soak/soak_report.sample.json` so required fields are present and aligned.
20. Phase9 perf budget gate fails on CWV/resource thresholds
   - Fix: update measured snapshot and optimize frontend payload/critical path, then regenerate `observability/perf/baseline_perf_snapshot.json`.
21. Phase9 contracts gate fails after API route change
   - Fix: update `contracts/ui_api/openapi.phase9.yaml` and consumer contract file in the same PR.
22. Phase9 E2E gate fails on missing required scenarios
   - Fix: keep the three required tests under `tests/e2e/phase9/` and ensure `Docs/testing/phase9_e2e_matrix.md` is in sync.
23. Phase9 kill-switch readiness drill fails
   - Fix: verify flag names in `src/aria/core/config/feature_flags.py` and ensure enforcement wiring exists in tasks/hand/teacher_judge/learning paths.
24. Phase10 load/soak canary gate fails on missing D* evidence
   - Fix: run `python scripts/ci/check_phase10_load_soak_canary_gates.py --repo-root . --run-smoke --run-drills --run-internal-tools`.
25. Phase10 gate fails on secret scan in evidence
   - Fix: remove/redact token-like values from `evidence/phase10/*` and regenerate evidence.
26. Phase10 smoke load profile fails thresholds
   - Fix: review `evidence/phase10/D2_thresholds_eval.json`, tune limits only with justification, and investigate latency/DLQ regressions.
