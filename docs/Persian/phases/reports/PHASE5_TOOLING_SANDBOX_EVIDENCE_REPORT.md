# PHASE5_TOOLING_SANDBOX_EVIDENCE_REPORT.md

## 1) Executive Summary: Security Posture + Sandbox Controls
Phase 5 for Tooling & Execution Proof is implemented on top of Phases 0..4 without disabling existing capabilities. The execution boundary in `Hand` now enforces deterministic proof capture, sandbox pre-checks, trust-score gating, optional remote delegation, and CI security gates.

### Reality Findings
- External execution paths now attach a structured evidence pack via `src/aria/core/hand/evidence_pack.py` and `src/aria/core/hand/executor.py`.
- Sandbox decisions are evaluated pre-execution (`src/aria/core/hand/sandbox.py`) and enforced fail-closed when policy requires.
- Trust-score policy is persisted and enforced via `src/aria/core/hand/trust_score.py`.
- CI gate orchestration (`scripts/ci/check_phase5_tooling_gates.py`) validates adapter evidence, red-team corpus, secret scanning, dependency-review, vendor scorecard, and phase4 baseline security checks.

### Issues / Risks
- Trust-score defaults are intentionally conservative; low-score tools can increase `ASK_USER/REQUIRE_JUDGE` volume.
- Sandbox network allowlist requires operational maintenance for new domains/connectors.

### Recommendations
- Keep trust registry under code-review/governance ownership.
- Automate allowlist update workflows with explicit approvals.

---

## 2) Trust Score Design + Scoring Criteria
Implementation files:
- `src/aria/core/hand/trust_score.py`
- `src/aria/config/tooling_execution.py`
- `config/tooling_execution.yaml`

Scoring inputs:
- persisted audit score (`unknown_default_score`, thresholds)
- signed artifacts flag
- SBOM verification flag
- evidence quality
- runtime error rate

Enforcement behavior:
- low tier + high-risk => requires judge approval
- medium tier + high-risk => requires explicit confirmation
- high tier => autonomous if other policy checks pass
- explicit config off-switch now honored in runtime (`tooling_execution.trust.enabled` in `src/aria/core/hand/executor.py`)

### Reality Findings
- Trust registry persistence and history limits are active (`outputs/security/tool_trust_registry.json`).
- Runtime payload now includes `trust_resolution` in execution result evidence.

### Issues / Risks
- Bad upstream audit data can bias trust scores.

### Recommendations
- Add periodic reconciliation job for trust records.
- Require signed audit input provenance for score updates.

---

## 3) Evidence Pack Schema + Examples
Implementation files:
- `src/aria/core/hand/evidence_pack.py`
- `src/aria/core/hand/adapter_contract.py`
- `contracts/execution_evidence/v1/schema.json`
- `contracts/execution_evidence/v1/examples/valid.json`

Evidence pack fields include:
- `intent`: run/session/step/trace/action IDs and capability
- `before_state`: context digest and runtime pre-state
- `parameters`: canonical and validation status
- `outcome`: status/success/error/result digest/timestamp
- `artifacts`: typed references (`remote_run`, screenshot hash, locator, etc.)
- `policy_evaluation`, `sandbox`, `trust`
- `evidence_hash` for immutable audit correlation

### Reality Findings
- Adapter contract check fails when mandatory evidence generation is absent (`scripts/ci/check_adapter_evidence_contract.py`).
- Evidence is attached on success, block, and failure paths in `HandExecutor`.

### Issues / Risks
- Evidence volume can grow quickly for high-frequency runs.

### Recommendations
- Add retention and archival policy for evidence topic/log storage.
- Add optional compression for large artifact metadata payloads.

---

## 4) Sandbox Design & Isolation Model
Implementation files:
- `src/aria/core/hand/sandbox.py`
- `src/aria/config/tooling_execution.py`
- `config/tooling_execution.yaml`

Controls enforced:
- container-mode command model with constrained flags (`--network none`, cap drop, seccomp/apparmor knobs, read-only rootfs, no-new-privileges)
- workspace path boundary checks
- network egress allowlist checks
- fail-closed behavior for unsafe/misconfigured high-risk execution

### Reality Findings
- Sandbox decisions are integrated before adapter execution in `src/aria/core/hand/executor.py`.
- Unsafe network/path signals return blocked execution with evidence pack.

### Issues / Risks
- Current implementation is a policy enforcer + command builder; runtime seccomp/apparmor profile availability depends on deployment host.

### Recommendations
- In production, enforce host-level runtime policy validation (profile existence and runtime support) at startup.
- Add microVM/WASI path as opt-in for untrusted plugin workloads.

---

## 5) Adapter Contract Tests & Results
Key tests:
- `tests/unit/core/hand/test_adapter_contract_phase5.py`
- `tests/unit/core/hand/test_evidence_pack_phase5.py`
- `tests/integration/test_phase5_sandbox_block_and_evidence.py`

Executed commands and outcomes:
- `\.venv\Scripts\python.exe -m pytest tests/unit/core/hand/test_evidence_pack_phase5.py tests/unit/core/hand/test_sandbox_phase5.py tests/unit/core/hand/test_trust_score_phase5.py tests/unit/core/hand/test_remote_runner_phase5.py tests/unit/core/hand/test_adapter_contract_phase5.py tests/unit/scripts/test_phase5_security_gate_scripts.py tests/unit/scripts/test_phase5_aux_scripts.py -q` => `13 passed`
- `\.venv\Scripts\python.exe -m pytest tests/integration/test_phase5_sandbox_block_and_evidence.py tests/integration/test_phase5_high_risk_confirmation_gate.py tests/integration/test_phase5_remote_runner_isolation.py -q` => `3 passed`

### Reality Findings
- Contract checks correctly reject missing evidence behavior.
- Integration confirms blocked sandbox execution still emits evidence payload.

### Issues / Risks
- Contract tests currently focus on Hand path; adapter-specific deep contracts should keep expanding as adapters grow.

### Recommendations
- Add per-adapter contract fixtures shared by browser/desktop/MCP adapters.

---

## 6) High-Risk Gating Policies
High-risk enforcement path:
- `src/aria/core/policy_wall/*`
- `src/aria/core/hand/safety_matrix.py`
- `src/aria/core/hand/executor.py`

Gates:
- capability policy wall decision (`ALLOW | ASK_USER | REQUIRE_CONFIRMATION | REQUIRE_JUDGE | DENY | QUARANTINE`)
- two-phase confirmation for submit-like flows
- trust-score escalation for low/medium trust + high-risk
- sandbox deny for unsafe path/network/command context

Test coverage:
- `tests/integration/test_phase5_high_risk_confirmation_gate.py`
- `tests/e2e/test_phase5_unsafe_action_blocked.py`

### Reality Findings
- High-risk operations without required confirmation/approval are blocked deterministically.
- Blocked results include `hitl_request` and evidence details for audit.

### Issues / Risks
- Overly strict defaults can slow autonomous workflows if metadata is incomplete.

### Recommendations
- Provide explicit runbook for metadata requirements per capability class.

---

## 7) Remote Runner Design & Tests
Implementation files:
- `src/aria/core/hand/remote_runner.py`
- `src/aria/core/hand/executor.py`
- `src/aria/config/tooling_execution.py`

Design:
- feature-flagged delegation (`tooling_execution.remote_runner.enabled`)
- capability allowlist for delegation
- context isolation for delegated payload
- remote execution metadata returned as artifact in evidence pack

Tests:
- `tests/unit/core/hand/test_remote_runner_phase5.py`
- `tests/integration/test_phase5_remote_runner_isolation.py`

### Reality Findings
- Delegation path works with context sanitization; internal routing metadata is not leaked to Hand adapter context.
- Evidence pack contains `remote_run` artifact references when delegated.

### Issues / Risks
- Remote runner endpoint auth/z hardening remains deployment-sensitive.

### Recommendations
- Add mTLS/identity attestation requirement for non-local remote runners.

---

## 8) CI/CD Security Gates List + Outcomes
Workflow:
- `.github/workflows/phase5_tooling_sandbox_gates.yml`

Gate scripts:
- `scripts/ci/check_phase5_tooling_gates.py`
- `scripts/ci/check_adapter_evidence_contract.py`
- `scripts/ci/check_secret_scan_dual_layer.py`
- `scripts/ci/check_dependency_review_gate.py`
- `scripts/ci/check_openssf_scorecard.py`
- `scripts/security/run_redteam_corpus.py`

Strict-signing behavior evidence:
- Without signing env:
  - `\.venv\Scripts\python.exe scripts/ci/check_phase5_tooling_gates.py --repo-root .` => **fail expected** (`signing_config`)
- With signing env:
  - `$env:ARIA_SIGNING_KEY_REF='local-test-key'; \.venv\Scripts\python.exe scripts/ci/check_phase5_tooling_gates.py --repo-root .` => **pass**

### Reality Findings
- Vendor pinning, dual secret scan, red-team corpus, dependency-review workflow checks, SBOM/provenance generation all pass under configured conditions.

### Issues / Risks
- If required env vars are absent in CI, strict mode intentionally fails.

### Recommendations
- Keep signing/provenance secrets in CI environment with rotation policy.

---

## 9) Security Regression Suite Coverage
Security regression assets:
- `contracts/security/redteam_corpus.yml`
- `contracts/security/semgrep-rules.yml`
- `contracts/security/nist_ai_rmf_mapping.yml`
- `contracts/supply_chain/vendor_sources.yml`

Key regression results:
- red-team corpus: `6/6` pass
- dual-layer secret scan: pass (diff + full scan)
- OpenSSF scorecard threshold: pass (`min_score=5.0`, all listed vendors above threshold)

Additional parity checks passed:
- `scripts/schema_check.py --repo-root .`
- `scripts/ci/check_topic_ownership.py --repo-root .`
- `scripts/capability_smoke_check.py --repo-root .`
- `scripts/ci/check_capability_presence.py --repo-root .`
- `scripts/ci/check_phase2_5_reliability_gates.py --repo-root .`
- `scripts/ci/check_report_evidence.py --report ARIA_MASTER_PIPELINE_REPORT.md --evidence outputs/master_pipeline_evidence`

### Reality Findings
- Phase5 changes did not break previous governance/reliability gates.

### Issues / Risks
- Secret scanning can regress into false positives if patterns are too broad.

### Recommendations
- Keep detector patterns low-noise and validate with dedicated script tests.

---

## 10) Known Gaps + Phase 6 Recommendations
Known gaps:
1. Sandbox runtime enforcement depends on deployment environment support for seccomp/apparmor profiles.
2. Remote runner path is intentionally opt-in and local-first; production-grade distributed scheduling/auth is not yet complete.
3. Trust scoring currently uses deterministic heuristics; stronger external attestations can improve confidence.

Phase 6 recommendations:
1. Add attested remote-runner identity and signed execution receipts.
2. Add policy-driven evidence retention tiers (hot/warm/archive).
3. Add adapter-specific contract suites for each external connector and MCP server profile.
4. Expand red-team corpus with MCP-specific payload smuggling and desktop automation misuse patterns.
5. Add operational dashboards for trust transitions, sandbox blocks, and evidence coverage rate.

---

## Command Transcript Summary (Phase 5)
- `\.venv\Scripts\python.exe scripts/ci/check_phase5_tooling_gates.py --repo-root . --allow-missing-signing-config` => pass
- `\.venv\Scripts\python.exe -m pytest tests/unit/core/hand/test_evidence_pack_phase5.py tests/unit/core/hand/test_sandbox_phase5.py tests/unit/core/hand/test_trust_score_phase5.py tests/unit/core/hand/test_remote_runner_phase5.py tests/unit/core/hand/test_adapter_contract_phase5.py tests/unit/scripts/test_phase5_security_gate_scripts.py tests/unit/scripts/test_phase5_aux_scripts.py -q` => 13 passed
- `\.venv\Scripts\python.exe -m pytest tests/integration/test_phase5_sandbox_block_and_evidence.py tests/integration/test_phase5_high_risk_confirmation_gate.py tests/integration/test_phase5_remote_runner_isolation.py -q` => 3 passed
- `$env:ARIA_RUN_E2E='1'; \.venv\Scripts\python.exe -m pytest tests/e2e/test_phase5_safe_external_action.py tests/e2e/test_phase5_unsafe_action_blocked.py tests/e2e/test_phase5_ci_gate_simulation.py -q -m e2e` => 3 passed
- `\.venv\Scripts\python.exe scripts/ci/check_phase5_tooling_gates.py --repo-root .` => expected fail in strict mode without signing env
- `$env:ARIA_SIGNING_KEY_REF='local-test-key'; \.venv\Scripts\python.exe scripts/ci/check_phase5_tooling_gates.py --repo-root .` => pass
- parity scripts listed in section 9 => all pass
