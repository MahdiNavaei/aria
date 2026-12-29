# PHASE0 Hardening Addendum Report

Date: 2026-02-21  
Repository: `D:/Projects/WorkFinder`  
Scope: Phase 0 operational hardening addendum (A..E)

## 1) What Changed

### High-level
- Added consumer-first schema upgrade-order governance and CI enforcement.
- Implemented strict W3C trace context sanitization (invalid `traceparent` => strip `tracestate` and attached baggage).
- Added baggage boundary-clearing policy with allowlist controls.
- Added repository governance docs for GitHub rulesets and required checks stability.
- Added unit/integration/doc-lint tests and ran CI-equivalent script checks locally.

### Files Changed (Addendum scope)
- `src/aria/core/events/trace_context.py` (new)
- `src/aria/core/events/baggage_policy.py` (new)
- `src/aria/core/events/envelope_contract.py`
- `src/aria/adapters/kafka/event_bus.py`
- `src/aria/core/hand/executor.py`
- `src/aria/core/mcp/client.py`
- `src/aria/adapters/browser/adapter.py`
- `scripts/schema_check.py`
- `.github/workflows/phase0_release_gates.yml`
- `contracts/trace/baggage-allowlist.yml` (new)
- `contracts/event_envelope/README.md`
- `Docs/schema-governance.md`
- `Docs/schema-changes/TEMPLATE.md` (new)
- `Docs/schema-changes/2026-02-21-phase0-hardening-addendum.md` (new)
- `Docs/trace-and-baggage-policy.md` (new)
- `Docs/repo-rulesets.md` (new)
- `Docs/ci-required-checks.md` (new)
- `Docs/topic-ownership.md`
- `tests/unit/events/test_trace_context_sanitization.py` (new)
- `tests/unit/events/test_baggage_policy.py` (new)
- `tests/unit/events/test_envelope_contract.py`
- `tests/unit/events/test_trace_context_headers.py`
- `tests/unit/scripts/test_schema_check.py`
- `tests/unit/scripts/test_phase0_docs_lint.py` (new)
- `tests/integration/test_kafka_trace_context_policy.py` (new)

## 2) Schema Governance Addendum

### Upgrade-order rule
Added explicit section in `Docs/schema-governance.md`: **Order of Upgrading Clients**.

Rule:
1. Upgrade consumers first.
2. Verify consumer read compatibility.
3. Upgrade producers after consumer verification.

### CI enforcement
`scripts/schema_check.py` now enforces:
- schema JSON validity,
- topic/policy coverage,
- version bump checks,
- **upgrade-order guard**: schema changes require a note under `Docs/schema-changes/*.md` with:
  - `## Consumer Rollout`
  - `## Producer Rollout`
  - `## Verification`
  - explicit consumer-first wording.

Workflow integration:
- `phase0/schema_governance_check` runs `scripts/schema_check.py` and now includes upgrade-order enforcement.

### Template
- Added `Docs/schema-changes/TEMPLATE.md`
- Added example note `Docs/schema-changes/2026-02-21-phase0-hardening-addendum.md`

## 3) Trace Context Behavior (Strict Invalid Handling)

### Implemented rule
In `src/aria/core/events/trace_context.py`:
- validate `traceparent` with strict checks:
  - version `00`,
  - lowercase hex format,
  - non-zero trace-id,
  - non-zero parent-id.
- if invalid `traceparent`:
  - ignore `traceparent`,
  - drop `tracestate`,
  - drop attached `baggage`.

### Wiring
- `src/aria/core/events/envelope_contract.py`
  - `build_envelope`: sanitizes incoming trace context.
  - `inject_trace_context`: sanitizes + boundary policy before header injection.
  - `extract_trace_context`: parses headers then sanitizes.
  - `validate_envelope`: sanitizes payload trace context and enforces strict/legacy behavior.
- `src/aria/adapters/kafka/event_bus.py`
  - applies boundary policy to payload trace context before publish.

### Strict/lenient behavior
- Strict mode (`envelope_strict_mode=true`, `allow_legacy_envelope=false`):
  - invalid traceparent causes rejection.
- Lenient mode (`strict=false`, `allow_legacy=true`):
  - invalid traceparent is sanitized and accepted with warning.

## 4) Baggage Boundary Policy

### Policy file
- `contracts/trace/baggage-allowlist.yml`

### Defined untrusted boundaries
- `hand_external_tool`
- `mcp_connector`
- `subprocess_os`

### Default behavior
- `default_action: clear`
- baggage cleared unless boundary-specific allowlist permits keys.

### Runtime wiring
- Kafka: `envelope_contract.py` + `event_bus.py`
- Hand boundary: `src/aria/core/hand/executor.py`
- MCP boundary: `src/aria/core/mcp/client.py`
- Subprocess boundary: `src/aria/adapters/browser/adapter.py` (`sanitize_subprocess_env`)

### Documentation
- `Docs/trace-and-baggage-policy.md`
- Includes explicit rule: never place PII/secrets in baggage.

## 5) Repo Governance (Rulesets + Required Checks)

### Rulesets instructions
- Added `Docs/repo-rulesets.md` with exact GitHub UI steps:
  - Branch ruleset setup
  - required status checks
  - path-based required reviewer patterns for critical files.

### Required checks stability
- Added `Docs/ci-required-checks.md`
- Stable check names documented:
  - `phase0/schema_governance_check`
  - `phase0/topic_ownership_check`
  - `phase0/capability_guard`
  - `phase0/master_report_evidence_gate`
- Includes troubleshooting for check-name mismatch and non-triggered checks.

## 6) Test Results and Evidence

### Unit tests (trace + baggage + governance docs)
Command:
```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe -m pytest `
  tests/unit/events/test_trace_context_sanitization.py `
  tests/unit/events/test_baggage_policy.py `
  tests/unit/events/test_trace_context_headers.py `
  tests/unit/events/test_envelope_contract.py `
  tests/unit/scripts/test_schema_check.py `
  tests/unit/scripts/test_phase0_docs_lint.py -q
```
Result: `19 passed`

### Integration tests (Kafka valid/invalid trace cases + boundary policy)
Command:
```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe -m pytest `
  tests/integration/test_kafka_trace_context_policy.py `
  tests/integration/test_kafka_invalid_envelope_rejected.py `
  tests/integration/test_kafka_envelope_roundtrip.py -q
```
Result: `5 passed`

Coverage proven by tests:
- valid trace + baggage filtered by boundary policy,
- invalid `traceparent` + `tracestate` rejected in strict mode,
- invalid `traceparent` sanitized/accepted in lenient mode with dropped `tracestate`.

### CI simulation (local)
Commands:
```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe scripts\schema_check.py --repo-root .
.\.venv\Scripts\python.exe scripts\schema_register_dry_run.py --repo-root . --unavailable-exit-code 0
.\.venv\Scripts\python.exe scripts\ci\check_topic_ownership.py --repo-root .
.\.venv\Scripts\python.exe scripts\capability_smoke_check.py --repo-root .
.\.venv\Scripts\python.exe scripts\ci\check_capability_presence.py --repo-root .
```
Result:
- all commands returned pass (`errors: []` where applicable),
- schema registry dry-run completed with `subject_missing_bootstrap` status (expected bootstrap state).

## 7) Requirement-by-Requirement Status

- A) Schema upgrade-order rule + enforcement: **PASS**
  - evidence: `Docs/schema-governance.md`, `scripts/schema_check.py`, `tests/unit/scripts/test_schema_check.py`
- B) Strict invalid-header handling (`traceparent` invalid => strip `tracestate`): **PASS**
  - evidence: `src/aria/core/events/trace_context.py`, `tests/unit/events/test_trace_context_sanitization.py`, `tests/integration/test_kafka_trace_context_policy.py`
- C) Baggage boundary clearing policy + allowlist: **PASS**
  - evidence: `contracts/trace/baggage-allowlist.yml`, `src/aria/core/events/baggage_policy.py`, `tests/unit/events/test_baggage_policy.py`
- D) Repo rulesets required-reviewer guidance: **PASS**
  - evidence: `Docs/repo-rulesets.md`
- E) Required status checks naming + troubleshooting: **PASS**
  - evidence: `Docs/ci-required-checks.md`, `.github/workflows/phase0_release_gates.yml`, `tests/unit/scripts/test_phase0_docs_lint.py`

## 8) Risks and Follow-ups for Phase 1

1. Add runtime metrics counters for trace sanitization outcomes (invalid vs missing vs accepted).
2. Extend boundary policy coverage to any remaining subprocess launch paths outside browser adapter.
3. Consider stricter production mode to reject messages with missing trace context even in legacy mode after migration window.
4. Add branch protection screenshot/runbook artifact to `Docs/repo-rulesets.md` once GitHub org rulesets are actually enabled.
