# PHASE6_1_LEARNING_PROD_HARDENING_REPORT.md

## 1) Executive Summary
Phase 6.1 now closes the remaining production hardening gaps for Learning and adds operational evidence paths that are CI-enforceable.

What is now guaranteed:
- Production remote-runner identity allowlist is fail-closed when runner is enabled.
- Signing strictness remains fail-closed in production; break-glass is TTL-bound and auditable with manifest evidence.
- Sandbox/runtime probe is wired as a hard gate for canary-sensitive paths.
- Threshold tuning is proposal-only and deterministic (no auto-apply).
- Rollout attribution is complete and dashboard/triage-friendly, including legacy event backfill.
- Registry abstraction supports deterministic optional backend mode with optimistic conflict handling.
- Phase 0..5 governance parity remains green.

Reality Findings:
- All mandatory Phase 6.1 unit/integration/e2e tests passed.
- `scripts/ci/check_phase6_1_learning_prod_hardening.py` passes in default mode after attribution backfill.

Issues / Risks:
- Full production sandbox syscall validation still depends on cluster runtime integration.
- Strict signing in production still requires secret provisioning discipline.

Recommendations:
- Keep `policy=fail-closed` for prod and staging.
- Add scheduled staging probes for seccomp/AppArmor verification before canary windows.

---

## 2) Risk Closure A — allowlist enforcement + runbook + tests + evidence
### Implemented
- Runtime/config enforcement:
  - `src/aria/core/hand/remote_runner.py`
    - preflight identity policy before execution (`_enforce_preflight_identity_policy`)
    - response identity consistency check (`expected_runner_identity`)
  - `src/aria/config/tooling_execution.py`
    - `expected_runner_identity`
  - `src/aria/config/settings.py`
    - env wiring: `TOOLING_REMOTE_RUNNER_EXPECTED_IDENTITY`
  - `config/tooling_execution.yaml`
    - default `expected_runner_identity: local.inproc`
- Runbook:
  - `Docs/learning-remote-runner-allowlist-runbook.md`

### Evidence
- Positive integration:
  - `tests/integration/test_phase6_1_remote_runner_allowlist.py`
- Negative fail-closed proof (production misconfig):
```powershell
$env:ARIA_ENV='production'
$env:TOOLING_REMOTE_RUNNER_ENABLED='1'
$env:TOOLING_REMOTE_RUNNER_ENFORCE_ALLOWLIST_IN_PRODUCTION='1'
$env:TOOLING_REMOTE_RUNNER_ALLOWED_IDENTITIES=''
.\.venv\Scripts\python.exe scripts/ci/check_phase6_1_learning_prod_hardening.py --repo-root .
```
- Result: exit `1` with `remote_runner_allowlist_prod_guard` failure.

Reality Findings:
- Unauthorized runner is blocked before side effects.
- Authorized runner path still emits evidence receipt.

Issues / Risks:
- Identity rotation drift if allowlist updates are not staged.

Recommendations:
- Enforce overlap rotation window and staging verification before prod rollout.

---

## 3) Risk Closure B — signing secrets + rotation + break-glass + tests + evidence
### Implemented
- Signing/rotation runbook:
  - `Docs/learning-signing-rotation-break-glass.md`
- Break-glass hardening:
  - `scripts/ci/check_phase6_1_learning_prod_hardening.py`
    - break-glass now requires both audit log and evidence manifest.
  - `scripts/ci/check_phase6_learning_gates.py`
    - strict check for break-glass audit + manifest trail.

### Evidence
- Unit tests:
  - `tests/unit/core/learning_artifacts/test_phase6_1_break_glass.py`
- Integration tests:
  - `tests/integration/test_phase6_1_signing_break_glass_audit.py`
- Strict signing pass with env:
```powershell
$env:ARIA_SIGNING_KEY_REF='phase6-1-local-key'
$env:ARIA_LEARNING_SIGNING_SECRET='phase6-1-local-secret'
.\.venv\Scripts\python.exe scripts/ci/check_phase6_learning_gates.py --repo-root .
```
- Result: `pass=true`.

Reality Findings:
- Break-glass without evidence no longer passes gate checks.

Issues / Risks:
- Secret lifecycle hygiene remains an operational dependency.

Recommendations:
- Move signing key refs to KMS-backed URIs in production.

---

## 4) Risk Closure C — sandbox enforcement probe + staging/prod gating + tests + evidence
### Implemented
- Probe runbook:
  - `Docs/learning-sandbox-enforcement-probe.md`
- Runtime gating logic:
  - `scripts/ci/check_phase6_1_learning_prod_hardening.py`
    - `canary_requires_sandbox_probe`

### Evidence
- Unit tests:
  - `tests/unit/core/learning_artifacts/test_phase6_1_sandbox_probe.py`
- Integration tests:
  - `tests/integration/test_phase6_1_sandbox_probe_paths.py`
  - `tests/integration/test_phase6_1_canary_blocked_on_probe_failure.py`
- Gate output includes probe reason and pass/fail.

Reality Findings:
- Canary-sensitive flow fails closed on probe failure.

Issues / Risks:
- Kernel-level controls (seccomp/AppArmor) still require cluster validation in real environments.

Recommendations:
- Add periodic runtime probe jobs in staging and pre-release windows.

---

## 5) Threshold Tuning — weekly job design + sample output + audit trail + safety
### Implemented
- Proposal-only tuning doc:
  - `Docs/learning-threshold-tuning.md`
- Deterministic baseline and proposal path:
  - `scripts/learning/propose_learning_thresholds.py`
- Test alignment fix:
  - `tests/unit/core/learning_artifacts/test_phase6_1_threshold_tuning.py`

### Evidence
- Unit deterministic baseline:
  - `tests/unit/core/learning_artifacts/test_phase6_1_threshold_tuning.py`
- Integration proposal pipeline:
  - `tests/integration/test_phase6_1_threshold_tuning_pipeline.py`
- Gate output sample:
  - `sample_count_below_minimum; proposal generated for review only`
  - `auto_applied=false`

Reality Findings:
- Tuning output is PR-ready but non-mutating by design.

Issues / Risks:
- Low sample windows can reduce recommendation quality.

Recommendations:
- Keep minimum sample warning hard-visible and require reviewer acknowledgment.

---

## 6) Rollout Attribution — schema + sample rollback attribution + triage workflow
### Implemented
- Attribution hard check:
  - `scripts/ci/check_phase6_1_learning_prod_hardening.py` (`rollout_attribution_completeness`)
- Legacy normalization utility (new):
  - `scripts/learning/backfill_rollout_attribution.py`
- Test for backfill utility:
  - `tests/unit/scripts/test_phase6_1_backfill_rollout_attribution.py`

### Evidence
- Backfill dry-run:
  - `updated_files=4`, `updated_events=14`
- Backfill apply:
  - `updated_files=4`, `updated_events=14`
- Integration assertion:
  - `tests/integration/test_phase6_1_rollout_attribution_payload.py`

Reality Findings:
- Attribution fields now consistently present for gate-scanned rollout event files.

Issues / Risks:
- Legacy artifacts can regress if manual edits bypass tooling.

Recommendations:
- Keep attribution check mandatory and run backfill utility during migration windows.

---

## 7) Soak Canary Nightly — job script + sample report + failure modes + safety
### Implemented
- Nightly soak wiring used by gate:
  - `scripts/learning/run_phase6_1_soak_canary.py`
- CI surface already registered in required checks docs:
  - `Docs/ci-required-checks.md`

### Evidence
- Gate check:
  - `nightly_soak_canary_job` => `pass=true`
  - output: `outputs/master_pipeline_evidence/phase6_1_soak_canary_report.json`

Reality Findings:
- Soak path is runnable and non-promoting by default.

Issues / Risks:
- Real traffic drift patterns are environment-dependent.

Recommendations:
- Keep nightly trend dashboard and alert on near-threshold deltas.

---

## 8) Distributed Registry Prep — interface + backend option + integrity checks + migration
### Implemented
- Backend abstraction hardening:
  - `src/aria/core/learning_artifacts/backend.py`
  - fix: memory optimistic backend now respects `root_dir` to avoid cross-test leakage.
- Migration runbook:
  - `Docs/learning-registry-migration.md`

### Evidence
- Unit conflict determinism:
  - `tests/unit/core/learning_artifacts/test_phase6_1_registry_backend.py`
- Integration optimistic conflict handling:
  - `tests/integration/test_phase6_1_registry_optimistic_conflict.py`
- Gate digest parity check:
  - `registry_backend_digest_parity` => pass.

Reality Findings:
- Digest parity between filesystem and memory_optimistic modes remains stable.

Issues / Risks:
- Optional distributed backend still requires production-grade locking/transaction profile.

Recommendations:
- Introduce shadow dual-write verification before backend cutover.

---

## 9) CI Gates — exact new/updated required checks and what they block
### Gate surface
- `scripts/ci/check_phase6_1_learning_prod_hardening.py`
  - blocks: prod runner allowlist gaps, sandbox probe failures, signing gaps (prod), break-glass missing evidence, missing rollout attribution.
- `scripts/ci/check_phase6_learning_gates.py`
  - blocks: policy contract drift, retention/promotion misconfig, missing signing in strict mode, break-glass evidence gaps.
- `scripts/ci/check_no_raw_pii_secrets.py`
  - blocks: raw secret/PII emission regression.
- Parity gates kept green:
  - `schema_check.py`, `check_topic_ownership.py`, `check_capability_presence.py`, `check_phase2_5_reliability_gates.py`, `check_report_evidence.py`.

### Evidence
- Default hardening gate:
  - `pass=true` after attribution backfill.
- Production misconfig simulation:
  - expected fail on `remote_runner_allowlist_prod_guard` and `strict_signing_keyref_guard`.

Reality Findings:
- Fail-closed behavior is now observable and reproducible from CLI gates.

Issues / Risks:
- Rule misconfiguration in CI environment variables can hide intended strictness.

Recommendations:
- Treat signing/runner envs as required protected secrets in release pipelines.

---

## 10) Test Matrix — added tests, commands, and results
### Commands executed
```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit/core/learning_artifacts tests/unit/scripts/test_phase6_1_learning_gate_scripts.py -q
.\.venv\Scripts\python.exe -m pytest tests/unit/scripts/test_phase6_1_backfill_rollout_attribution.py -q
.\.venv\Scripts\python.exe -m pytest tests/integration/test_phase6_1_remote_runner_allowlist.py tests/integration/test_phase6_1_canary_blocked_on_probe_failure.py tests/integration/test_phase6_1_signing_break_glass_audit.py tests/integration/test_phase6_1_rollout_attribution_payload.py tests/integration/test_phase6_1_threshold_tuning_pipeline.py tests/integration/test_phase6_1_registry_optimistic_conflict.py tests/integration/test_phase6_1_sandbox_probe_paths.py -q
$env:ARIA_RUN_E2E='1'; .\.venv\Scripts\python.exe -m pytest tests/e2e/test_phase6_1_learning_forced_rollback_attribution.py -q -m e2e
.\.venv\Scripts\python.exe scripts/learning/backfill_rollout_attribution.py --repo-root . --glob artifacts/rollouts/*_events.jsonl --dry-run
.\.venv\Scripts\python.exe scripts/learning/backfill_rollout_attribution.py --repo-root . --glob artifacts/rollouts/*_events.jsonl
.\.venv\Scripts\python.exe scripts/ci/check_phase6_1_learning_prod_hardening.py --repo-root .
.\.venv\Scripts\python.exe scripts/ci/check_phase6_learning_gates.py --repo-root . --allow-missing-signing-config
$env:ARIA_SIGNING_KEY_REF='phase6-1-local-key'; $env:ARIA_LEARNING_SIGNING_SECRET='phase6-1-local-secret'; .\.venv\Scripts\python.exe scripts/ci/check_phase6_learning_gates.py --repo-root .
```

### Results
- Unit (learning_artifacts + gate scripts): `24 passed`
- Unit (backfill script): `1 passed`
- Integration (phase6.1 suite): `10 passed`
- E2E opt-in (phase6.1): `1 passed`
- Gate scripts: pass (with expected fail-closed proof command for production misconfig)

Reality Findings:
- Coverage now includes A..G concerns with executable checks.

Issues / Risks:
- E2E remains env-gated and should be scheduled in controlled runners.

Recommendations:
- Keep phase6.1 suite in pre-merge CI and nightly soak in scheduled workflow.

---

## 11) Known Gaps (if any)
1. Full cluster-level enforcement proof (seccomp/AppArmor syscall deny) is partially simulated at code-level and requires deployment integration harness.
2. KMS-backed signing key lifecycle is documented but not auto-provisioned by code in this phase.
3. Optional distributed registry backend beyond `memory_optimistic` still needs production storage adapter implementation and cutover rehearsal.

Reality Findings:
- These gaps are explicitly scoped and do not weaken current fail-closed defaults.

Issues / Risks:
- Operational adoption gap can appear if runbooks are not executed in staging/prod.

Recommendations:
- Make runbook execution evidence mandatory in release readiness checklist.
