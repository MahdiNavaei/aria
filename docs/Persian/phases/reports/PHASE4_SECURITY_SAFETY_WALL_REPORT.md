# PHASE4_SECURITY_SAFETY_WALL_REPORT

## Executive summary
Phase 4 (v2) completed with a non-bypassable two-point policy wall:
1. Input Firewall before Eye/Brain context consumption.
2. Action Firewall before Hand/Adapter execution.

The implementation is strict-by-default in CI/production and additive for V1 capability retention. Unsafe flows are gated with deterministic decisions (`DENY`, `ASK_USER`, `REQUIRE_JUDGE`, `REQUIRE_CONFIRMATION`, `QUARANTINE`) and low-cardinality `reason_code` values.

### Reality Findings
- `src/aria/core/policy_wall/**` did not exist before this slice and is now the canonical policy engine package.
- Eye now blocks unsafe raw observation paths before downstream reasoning (`src/aria/core/eye/eye.py`).
- Hand now enforces action policy before capability execution and also at runtime post-observation checks (`src/aria/core/hand/executor.py`, `src/aria/core/hand/hand.py`).
- Shared fail-closed redaction is now applied at Kafka producer and logging boundaries (`src/aria/adapters/kafka/event_bus.py`, `src/aria/utils/logging.py`).

### Issues / Risks
- Policy strictness can increase initial `ASK_USER`/`QUARANTINE` rates until allowlists are tuned.
- Supply-chain strict gate requires signing env in CI (`ARIA_SIGNING_KEY_REF`) and intentionally fails when missing.

### Recommendations
- Keep strict mode enabled in CI/prod and tune allowlists from audited telemetry only.
- Track policy decision counters in Phase 5 and optimize false-positive gates by reason-code distribution.

---

## Threat model mapped to OWASP LLM Top 10
| Threat | OWASP LLM Top 10 alignment | Enforcement point | Code |
|---|---|---|---|
| Prompt injection / instruction smuggling | LLM01 Prompt Injection | Input Firewall + sanitizer | `src/aria/core/policy_wall/input_firewall.py`, `src/aria/core/policy_wall/rules.py`, `src/aria/core/eye/eye.py` |
| Unsafe tool invocation / over-privilege | LLM06 Sensitive Information Disclosure, LLM08 Excessive Agency | Action Firewall + allowlist | `src/aria/core/policy_wall/action_firewall.py`, `src/aria/core/hand/executor.py` |
| Data exfiltration through logs/events | LLM02 Insecure Output Handling | Shared redaction fail-closed | `src/aria/core/security/redaction.py`, `src/aria/adapters/kafka/event_bus.py`, `src/aria/utils/logging.py` |
| MCP/tool trust boundary bypass | LLM08 Excessive Agency | Unknown MCP/tool hard gate | `src/aria/core/policy_wall/rules.py`, `src/aria/api/routes/mcp.py` |
| Dangerous command/path execution | LLM05 Supply Chain, LLM08 Excessive Agency | Command/path deny rules | `src/aria/core/policy_wall/rules.py`, `src/aria/core/policy_wall/action_firewall.py` |
| Domain pivot / hostile destination | LLM01/LLM08 | Domain allowlist runtime checks | `src/aria/core/policy_wall/rules.py`, `src/aria/core/hand/executor.py` |

### Reality Findings
- Every threat above has at least one deterministic blocking path and one test assertion.

### Issues / Risks
- OWASP mapping is defensive but not exhaustive against novel cross-modal attacks.

### Recommendations
- Add periodic red-team prompts and adversarial payload corpora to keep rules current.

---

## Policy engine + enforcement points
### Added package
- `src/aria/core/policy_wall/models.py`
- `src/aria/core/policy_wall/reason_codes.py`
- `src/aria/core/policy_wall/rules.py`
- `src/aria/core/policy_wall/engine.py`
- `src/aria/core/policy_wall/errors.py`
- `src/aria/core/policy_wall/input_firewall.py`
- `src/aria/core/policy_wall/action_firewall.py`

### Decision contract
- `PolicyDecision`: `ALLOW | DENY | ASK_USER | REQUIRE_JUDGE | REQUIRE_CONFIRMATION | QUARANTINE`
- deterministic payload: `reason_code`, `remediation_hint`, `evidence_refs`, `details`
- fail-closed on evaluator errors:
  - strict mode: `QUARANTINE`
  - non-strict mode: `ASK_USER`

### Config/contract wiring
- `src/aria/config/policy_wall.py`
- `src/aria/config/settings.py`
- `config/policy_wall.yaml`
- `config/safety.yaml` (policy block)
- `contracts/policy_wall/rules.yml`
- `contracts/policy_wall/allowlists.yml`

### Reality Findings
- Engine refreshes config from settings each retrieval (`get_policy_engine()`), so runtime flags/allowlists apply without code changes.

### Issues / Risks
- Misconfigured allowlists can over-block in strict mode.

### Recommendations
- Manage allowlist updates through PR + review + staged rollout.

---

## Eye firewall details + examples
### Integration
- `src/aria/core/eye/models.py`: added `trust_boundary`, `risk_flags`, `context_digest`, `policy_decision`, `policy_reason_code`.
- `src/aria/core/eye/eye.py`: runs `InputFirewall.inspect(...)`, applies sanitizer, and blocks unsafe observation state transitions.

### Behaviors
- Prompt-injection markers detected and flagged.
- Tool-spec smuggling patterns flagged.
- Unknown tools/MCP server references gated.
- RAG/context payload treated as untrusted.

### Reality Findings
- Unsafe input no longer reaches downstream raw path in integration tests.

### Issues / Risks
- Heuristic-only detection can miss novel phrasing.

### Recommendations
- Add continuously-updated detection patterns sourced from real incident telemetry.

---

## Hand firewall details + examples
### Integration
- `src/aria/core/hand/executor.py`
  - pre-execution action policy evaluation
  - runtime policy evaluation on post-action state
  - policy evidence attached to output payload (`policy_evaluation`)
- `src/aria/core/hand/hand.py`
  - defense-in-depth policy check before adapter execution

### Enforced controls
- adapter contract validation
- unsafe command/path deny rules
- domain policy gating
- captcha => `ASK_USER`
- high-impact action => `REQUIRE_CONFIRMATION`/`REQUIRE_JUDGE`
- model output treated as untrusted until validated

### Reality Findings
- Unsafe actions are blocked before adapter execute in unit/integration tests.

### Issues / Risks
- If policy metadata is absent, strict mode can produce intentional `ASK_USER` inflation.

### Recommendations
- Include explicit policy metadata for high-throughput automation paths.

---

## Redaction patterns/limits/fail-closed
### Shared redaction module
- `src/aria/core/security/redaction.py`
  - `SharedRedactor`, `RedactionResult`, `RedactionFailure`

### Boundary wiring
- Kafka producer boundary: `src/aria/adapters/kafka/event_bus.py`
- logging processor: `src/aria/utils/logging.py`
- teacher/judge pipeline: `src/aria/core/teacher_judge/redaction.py`

### Fail-closed behavior
- Redaction failure blocks externalization path instead of leaking raw payload.

### Reality Findings
- Raw PII/secret patterns are sanitized or blocked before log/event output.

### Issues / Risks
- Over-redaction may reduce troubleshooting fidelity.

### Recommendations
- Keep structured, non-sensitive evidence fields for debugging while preserving secrecy.

---

## Integration checklist coverage
### Added assets
- `Docs/integration-security-checklist.md`
- `src/aria/core/security/secrets.py` (`SecretProvider`, env + manager providers)
- `src/aria/api/routes/mcp.py` policy + audit trail integration

### Audit trail fields
- capability/server/action
- correlation ids (trace/session/step/call where available)
- decision and error context

### Reality Findings
- connect/disconnect/call paths now emit auditable events with policy outcome.

### Issues / Risks
- Optional external secret managers require environment-specific validation.

### Recommendations
- Standardize production secret provider selection in deployment manifests.

---

## Supply-chain controls (SAST/SCA/secrets/SBOM/provenance/signing)
### Added scripts/workflow/contracts
- `scripts/ci/check_phase4_security_gates.py`
- `scripts/ci/check_vendor_pinning.py`
- `scripts/ci/check_no_raw_pii_secrets.py`
- `scripts/generate_sbom.py`
- `scripts/generate_provenance.py`
- `.github/workflows/phase4_security_wall_gates.yml`
- `contracts/supply_chain/vendor_sources.yml`

### Strict signing behavior
- gate intentionally fails when `ARIA_SIGNING_KEY_REF` is not configured.

### Reality Findings
- strict fail is verified by command evidence (see Test matrix section).

### Issues / Risks
- local/dev pipelines may fail until signing ref is explicitly set.

### Recommendations
- Keep strict mode in protected branches; allow documented local override only for non-protected runs.

---

## Test matrix + commands + outputs
### Unit/regression (PASS)
Command:
```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit/core/policy_wall tests/unit/core/security/test_redaction_fail_closed.py tests/unit/scripts/test_phase4_security_gate_scripts.py tests/unit/core/test_hand_executor.py tests/unit/adapters/test_kafka_event_bus.py -q
```
Result: `29 passed`

### Integration (PASS)
Command:
```powershell
.\.venv\Scripts\python.exe -m pytest tests/integration/test_phase4_eye_to_hand_firewall_safe_path.py tests/integration/test_phase4_unknown_mcp_requires_user.py tests/integration/test_phase4_permission_denied_audit.py tests/integration/test_phase4_teacher_judge_payload_redaction.py tests/integration/test_phase4_replay_cannot_bypass_policy.py -q
```
Result: `5 passed`

### E2E opt-in (PASS)
Command:
```powershell
$env:ARIA_RUN_E2E='1'; .\.venv\Scripts\python.exe -m pytest tests/e2e/test_phase4_allowlisted_web_flow.py tests/e2e/test_phase4_blocked_domain_or_path_flow.py -q -m e2e
```
Result: `2 passed`

### Security gates strict behavior (verified)
Command (expected FAIL without signing env):
```powershell
.\.venv\Scripts\python.exe scripts/ci/check_phase4_security_gates.py --repo-root .
```
Result: `pass=false`, failed check: `signing_config`

Command (PASS with signing env):
```powershell
$env:ARIA_SIGNING_KEY_REF='local-test-key'; .\.venv\Scripts\python.exe scripts/ci/check_phase4_security_gates.py --repo-root .
```
Result: `pass=true`

### Governance parity (PASS)
Commands:
```powershell
.\.venv\Scripts\python.exe scripts/schema_check.py --repo-root .
.\.venv\Scripts\python.exe scripts/ci/check_topic_ownership.py --repo-root .
.\.venv\Scripts\python.exe scripts/capability_smoke_check.py --repo-root .
.\.venv\Scripts\python.exe scripts/ci/check_capability_presence.py --repo-root .
.\.venv\Scripts\python.exe scripts/ci/check_phase2_5_reliability_gates.py --repo-root .
.\.venv\Scripts\python.exe scripts/ci/check_report_evidence.py --report ARIA_MASTER_PIPELINE_REPORT.md --evidence outputs/master_pipeline_evidence
```
Result: all `pass=true`

### Reality Findings
- Phase4 changes are green with no gate drift in previously-required checks.

### Issues / Risks
- Strict signing gate introduces intentional hard dependency on CI secret setup.

### Recommendations
- Keep `Docs/ci-required-checks.md` synchronized with workflow job names.

---

## Known gaps + Phase 5 recommendations
1. Expand policy rules toward behavior-based anomaly scoring (not only static heuristics).
2. Add long-horizon replay simulation for mixed trusted/untrusted context transitions.
3. Add richer redaction metrics dashboards (false positive/false negative estimation).
4. Add policy decision budget controls per tenant/session to avoid alert floods.

### Reality Findings
- Current wall is deterministic and enforceable, but still mostly rule-based.

### Issues / Risks
- Rule-based systems require continual update for new attack patterns.

### Recommendations
- Prioritize telemetry-driven rule tuning and adversarial regression suites in Phase 5.
