# PHASE6_LEARNING_ARTIFACTS_ROLLBACKABLE_AUDITABLE_REPORT.md

## 1) Executive Summary
Phase 6 is implemented as a governed learning lifecycle that is auditable, rollbackable, replay-safe, and safe-by-default.

Key guarantees now enforced:
- Learning artifacts are versioned and traceable (`policy_patch`, `memory_note`, `eval_case`).
- Promotion is stateful and idempotent (`PROPOSED -> JUDGED -> SHADOW -> PR_READY -> CANARY -> STAGED -> PROMOTED -> ROLLED_BACK/RETIRED`).
- Production auto-apply is disabled by default and CI-enforced.
- Canary entry is blocked without governance gates (judge/eval/signing/sandbox checks).
- Rollback triggers are measurable and automatic.
- Remote runner and sandbox risks from Phase 5 are hard-gated before canary.

Reality Findings:
- Phase 0..5 parity checks remain passing after Phase 6 changes.
- All mandatory Phase 6 unit/integration/e2e tests are passing.

Issues / Risks:
- `allowed_runner_identities` is empty by default; production must set it.
- Signing in strict mode requires CI secrets (`ARIA_SIGNING_KEY_REF`, `ARIA_LEARNING_SIGNING_SECRET`).

Recommendations:
- Set production identity allowlist before enabling remote runner.
- Keep strict signing required in production; never waive in release jobs.

---

## 2) What Changed (Code + Contracts)
Core implementation:
- `src/aria/core/learning_artifacts/models.py`
- `src/aria/core/learning_artifacts/registry.py`
- `src/aria/core/learning_artifacts/promotion.py`
- `src/aria/core/learning_artifacts/governance.py`
- `src/aria/core/learning_artifacts/shadow.py`
- `src/aria/core/learning_artifacts/rollout.py`
- `src/aria/core/learning_artifacts/regression.py`
- `src/aria/core/learning_artifacts/signing.py`
- `src/aria/core/learning_artifacts/__init__.py`

Config + policy:
- `src/aria/config/learning_artifacts.py`
- `config/learning_artifacts.yaml`
- `contracts/learning_artifacts/promotion_policy.yml`
- `contracts/learning_artifacts/retention_policy.yml`
- `contracts/learning_artifacts/artifact_manifest.schema.json`

Runtime integration:
- `src/aria/core/teacher_judge/learning.py`
- `src/aria/core/hand/remote_runner.py`
- `src/aria/core/hand/executor.py`
- `src/aria/config/tooling_execution.py`
- `config/tooling_execution.yaml`

Gates/automation:
- `scripts/ci/check_learning_auto_apply_defaults.py`
- `scripts/ci/check_learning_retention_policy.py`
- `scripts/ci/check_learning_promotion_contracts.py`
- `scripts/ci/check_phase6_learning_gates.py`
- `scripts/learning/phase6_disaster_drill.py`
- `.github/workflows/phase6_learning_artifacts_gates.yml`

Reality Findings:
- Artifact files, manifest, rollout logs, and audit summaries are generated in `artifacts/`.

Issues / Risks:
- File-based registry is deterministic but still local-FS; distributed registry migration can be Phase 7 item.

Recommendations:
- Keep manifest schema stable and add migration docs for distributed artifact stores.

---

## 3) Artifact Schemas + Examples
Canonical model (`LearningArtifact`) includes:
- identity/version: `artifact_id`, `artifact_type`, `version`, `semver`
- traceability: `source_run_id`, `source_step_ids`, `teacher_critique_ref`, `judge_verdict_ref`
- governance: `risk_level`, `scope`, `judge_accept`, `judge_score`
- payload/provenance: `payload`, `digest`, `provenance`
- signature: `signature` metadata

Code reference:
- `src/aria/core/learning_artifacts/models.py`

Registry layout:
- `artifacts/policy_patches/<artifact_id>/vN.json`
- `artifacts/memory_notes/<artifact_id>/vN.json`
- `artifacts/eval_cases/<artifact_id>/vN.json`
- `artifacts/rollouts/<artifact_id>.json`
- `artifacts/rollouts/<artifact_id>_events.jsonl`
- `artifacts/audit_summaries/<artifact_id>_vN.md`
- `artifacts/manifest.json`

Example evidence paths observed:
- `artifacts/manifest.json`
- `artifacts/audit_summaries/policy_patch_2d02833040779e16_v4.md`
- `artifacts/policy_patches/policy_patch_2d02833040779e16/v4.sig.json`

Reality Findings:
- Digest/signature/traceability fields are present in generated artifacts.

Issues / Risks:
- Artifact payload quality depends on upstream teacher/judge output quality.

Recommendations:
- Keep payload linting strict and add schema evolution tests for artifact model changes.

---

## 4) Promotion Pipeline State Machine
Implemented transition graph (`_ALLOWED_TRANSITIONS`):
- `PROPOSED -> JUDGED -> SHADOW -> PR_READY -> CANARY -> STAGED -> PROMOTED`
- rollback/retire terminal paths are explicit
- transition idempotency via `transition_id` dedupe

Key runtime methods:
- `LearningPromotionService.attach_judge_verdict`
- `LearningPromotionService.run_shadow`
- `LearningPromotionService.prepare_pr`
- `LearningPromotionService.enter_canary`
- `LearningPromotionService.promote_staged`
- `LearningPromotionService.promote_final`
- `LearningPromotionService.evaluate_and_maybe_rollback`
- `LearningPromotionService.retire`

Code references:
- `src/aria/core/learning_artifacts/promotion.py`
- `src/aria/core/learning_artifacts/registry.py`

Reality Findings:
- Replay-safe transition behavior is verified by integration tests.

Issues / Risks:
- Operator mistakes in manual promotion steps can still happen if review discipline is weak.

Recommendations:
- Keep PR template mandatory with gate outputs attached before merge.

---

## 5) Shadow Mode Proof (Non-invasive)
Shadow evaluation produces `would_have_fired` signals without changing execution decisions.

Code path:
- `src/aria/core/learning_artifacts/shadow.py`
- transition event emitted via `run_shadow` in `promotion.py`

Observed evidence (rollout event JSONL):
- reason_code: `shadow_evaluation_completed`
- metrics include:
  - `would_have_fired: true`
  - `false_positive_risk`
  - `estimated_benefit`
  - `context_digest`

Sample file:
- `artifacts/rollouts/policy_patch_2d02833040779e16_events.jsonl`

Reality Findings:
- Shadow path records governance evidence and does not promote directly.

Issues / Risks:
- Shadow metrics can drift if upstream context normalization changes silently.

Recommendations:
- Version context normalization contract and track in rollout metadata.

---

## 6) Canary / Staged / Rollback Controller
Canary entry gates (all required):
- production auto-apply guard
- sandbox runtime validation (R1)
- signing/verification gate
- policy invariant check (least privilege)
- eval suite green check

Rollback trigger metrics:
- `error_rate`
- `regret_rate`
- `safety_incident_rate`
- `latency_increase_ratio`
- `cost_increase_ratio`
- `eval_regression_failures`

Code references:
- `src/aria/core/learning_artifacts/promotion.py`
- `src/aria/core/learning_artifacts/rollout.py`
- `contracts/learning_artifacts/promotion_policy.yml`

Disaster drill evidence:
- command: `python scripts/learning/phase6_disaster_drill.py --out outputs/master_pipeline_evidence/phase6_disaster_drill.json`
- result file: `outputs/master_pipeline_evidence/phase6_disaster_drill.json`
- observed rollback reasons include all configured trigger classes.

Reality Findings:
- Automatic rollback transitions are emitted and persisted.

Issues / Risks:
- Poor threshold tuning can cause premature rollback or delayed rollback.

Recommendations:
- Tune thresholds with environment-specific SLO baselines.

---

## 7) Signing & Verification Evidence
Signing behavior:
- Enabled by default in Phase6 config.
- Required in production.
- Canary/promotion blocked if signing verification fails.

Code references:
- `src/aria/core/learning_artifacts/signing.py`
- `src/aria/core/learning_artifacts/promotion.py` (`_verify_or_sign_artifact`)

Observed signed artifacts:
- `artifacts/policy_patches/policy_patch_2d02833040779e16/v2.sig.json`
- `artifacts/policy_patches/policy_patch_2d02833040779e16/v3.sig.json`
- `artifacts/policy_patches/policy_patch_2d02833040779e16/v4.sig.json`

Gate evidence:
1. Waived mode (for CI/dev bootstrap):
- `python scripts/ci/check_phase6_learning_gates.py --repo-root . --allow-missing-signing-config` => PASS
2. Strict mode without signing env:
- `python scripts/ci/check_phase6_learning_gates.py --repo-root .` => expected FAIL (`learning_signing_config`)
3. Strict mode with env:
- `set ARIA_SIGNING_KEY_REF=local-learning-key`
- `set ARIA_LEARNING_SIGNING_SECRET=local-learning-secret`
- `python scripts/ci/check_phase6_learning_gates.py --repo-root .` => PASS

Reality Findings:
- Strict mode behavior is deterministic and auditable.

Issues / Risks:
- Missing CI secrets will break strict pipeline by design.

Recommendations:
- Keep explicit runbook for signing secret rotation and fallback process.

---

## 8) Mandatory Test Matrix (Executed)
### Unit
Command:
- `python -m pytest tests/unit/core/learning_artifacts tests/unit/scripts/test_phase6_learning_gate_scripts.py -q`
Result:
- `11 passed`

Coverage:
- schema/digest stability
- governance gates (judge/risk/no-auto-apply)
- rollback trigger evaluation
- shadow non-interference
- state machine idempotency
- phase6 gate script behavior

### Integration
Command:
- `python -m pytest tests/integration/test_phase6_learning_promotion_pipeline.py tests/integration/test_phase6_canary_rollback_trigger.py tests/integration/test_phase6_replay_safe_transitions.py tests/integration/test_phase6_remote_runner_security.py -q`
Result:
- `4 passed`

Coverage:
- end-to-end propose/judge/shadow/pr-ready flow
- canary rollback trigger path
- replay-safe transitions
- unauthorized remote runner blocked

### E2E (opt-in)
Command:
- `set ARIA_RUN_E2E=1`
- `python -m pytest tests/e2e/test_phase6_learning_artifact_lifecycle.py tests/e2e/test_phase5_safe_external_action.py tests/e2e/test_phase5_unsafe_action_blocked.py tests/e2e/test_phase5_ci_gate_simulation.py -q -m e2e`
Result:
- `4 passed`

Reality Findings:
- All mandatory Phase6 test categories are green.

Issues / Risks:
- E2E remains environment-sensitive; CI should keep deterministic opt-in controls.

Recommendations:
- Add nightly longer soak for canary/rollback drift under load.

---

## 9) Risk Mitigations R1-R3 (Closed in Phase 6)
### R1) Host Sandbox Profile Validation
Implemented:
- `LearningPromotionService.validate_sandbox_runtime()`
- Checks sandbox enabled + required profile fields (`seccomp`, `apparmor`)
- Fails closed before canary/promotion

### R2) Remote Runner Security
Implemented:
- `LearningPromotionService.validate_remote_runner_security()`
- mTLS material check (`ARIA_REMOTE_RUNNER_CLIENT_CERT/KEY/CA_CERT`)
- identity allowlist check
- signed receipt requirement for identity-attested mode
- aligned runtime fields in `tooling_execution` config

### R3) Evidence Retention and Size Policy
Implemented:
- tiered retention contract (`hot/warm/archive`)
- policy lint script + runtime load validation
- digest/content-address support in registry/signing

Code and contracts:
- `src/aria/core/learning_artifacts/promotion.py`
- `contracts/learning_artifacts/retention_policy.yml`
- `scripts/ci/check_learning_retention_policy.py`

Reality Findings:
- R1-R3 checks are wired into Phase6 gate orchestrator.

Issues / Risks:
- R2 requires production ops to provision certs/identity policy.

Recommendations:
- Block remote runner enablement unless identity allowlist is explicitly non-empty in production.

---

## 10) Phase 0..5 Gate Parity (Post-Phase6)
Executed commands:
- `python scripts/schema_check.py --repo-root .`
- `python scripts/ci/check_topic_ownership.py --repo-root .`
- `python scripts/capability_smoke_check.py --repo-root .`
- `python scripts/ci/check_capability_presence.py --repo-root .`
- `python scripts/ci/check_phase2_5_reliability_gates.py --repo-root .`
- `python scripts/ci/check_report_evidence.py --report ARIA_MASTER_PIPELINE_REPORT.md --evidence outputs/master_pipeline_evidence`

Result:
- all PASS

Reality Findings:
- Phase6 changes did not break prior governance/reliability gates.

Issues / Risks:
- check-name drift in workflows can still break branch protection despite local pass.

Recommendations:
- keep check name audit in release checklist.

---

## 11) Known Gaps + Phase 7 Recommendations
Known gaps:
- registry is local filesystem; distributed promotion coordination is not implemented here.
- score threshold calibration is static and needs workload-based tuning.
- no long-horizon canary soak in this phase.

Phase 7 recommendations:
1. add distributed artifact registry backend with optimistic locking.
2. add adaptive threshold tuning from historical regret/error windows.
3. add production rollout dashboard with rollback trigger attribution and SLO burn-rate correlation.
4. add cross-region signing verification pipeline with key-rotation attestations.

---

## 12) Evidence Files and Traceability
Primary artifacts:
- `outputs/master_pipeline_evidence/phase6_disaster_drill.json`
- `artifacts/manifest.json`
- `artifacts/rollouts/*.json`
- `artifacts/rollouts/*_events.jsonl`
- `artifacts/audit_summaries/*.md`
- `contracts/learning_artifacts/*`

Execution trace reference:
- `AGENTS.md` entries `[21.1]` to `[21.x closeout]`.
