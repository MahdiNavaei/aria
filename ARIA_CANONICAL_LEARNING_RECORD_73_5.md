# ARIA Phase 73.5 - Canonical Learning Record and Memory Admission Foundation

**Date:** 2026-06-06  
**Baseline:** `[73.4] Learning Architecture, Retention, and Memory Admission Audit`  
**Verdict:** `PHASE73_5_READY_WITH_GOVERNANCE_DEFECT`

## 1. Executive Verdict

Phase 73.5 implements a safe, deterministic, test-covered foundation for
canonical learning records and selective memory/training admission.

The implemented flow is:

```text
raw source
  -> canonical learning record
  -> stable deduplication
  -> retention classification
  -> deterministic value score
  -> advisory admission decision
  -> hash-manifested dry-run artifacts
```

The implementation follows:

```text
Record broadly.
Normalize deterministically.
Admit selectively.
Train extremely selectively.
```

The foundation does not write to memory, create a QLoRA dataset, train a model,
mutate runtime policy, change planner behavior, run replay as promotion proof,
or enable autonomous self-improvement.

The verdict includes a governance qualification because
[`config/data_governance.yaml`](config/data_governance.yaml) still contains a
duplicate `data_governance.deletion` mapping. The new checker detects this
defect and exits non-zero as intended.

## 2. What Was Implemented

### Canonical Schema and Identity

Added:

- [`src/aria/core/learning/records.py`](src/aria/core/learning/records.py)

Versioned contracts:

| Contract | Purpose |
|---|---|
| `LearningRecord` | Canonical normalized learning unit |
| `LearningRecordSource` | Source kind, URI, hash, event, and topic provenance |
| `LearningRecordScope` | Tenant/user/task/run/session/trace/execution/step/domain/capability scope |
| `LearningSignal` | Polarity, outcome, error signature, recurrence, semantic success, and observed effect |
| `LearningEvidenceRef` | Bundle IDs, content hashes, references, verifier state, and redaction status |
| `LearningGovernance` | PII, consent, retention, expiry, admission state, and review requirement |
| `LearningRetention` | Dry-run retention result and reason codes |
| `LearningValueInputs` | Deterministic normalized scoring inputs |
| `LearningValueScore` | Score, component contributions, and recommendation |
| `LearningAdmissionDecision` | Target, reasons, review, expiry, evidence requirements, allowed use, and replay status |

Canonical schema version:

```text
learning-record.v1
```

Admission schema version:

```text
learning-admission.v1
```

Stable identity uses:

- source kind and normalized source hash;
- task, run, step, capability, and domain;
- outcome and normalized error signature;
- evidence content hashes.

It excludes:

- observed, ingested, and updated timestamps;
- generated action/outcome/lesson IDs;
- ledger sequence and correlation IDs.

Identity shape:

```json
{
  "record_id": "lr_<24-char-sha256-prefix>",
  "idempotency_key": "sha256:<full-digest>"
}
```

Repeated imports of the same logical record produce the same identifiers.
Changing the evidence hash changes the identifier.

### Retention Classification

Implemented dry-run classes:

```text
raw_30d
lesson_90d
audit_365d
training_candidate_30d
active_memory
quarantine
```

Implemented rules:

| Condition | Retention result |
|---|---|
| HITL, safety, policy, or verification boundary | `audit_365d` |
| Routine observation/success | `raw_30d` |
| Repeated verified failure | `lesson_90d` |
| QLoRA source with provenance | `training_candidate_30d` |
| Prohibited PII | `quarantine` |
| Unknown or sensitive PII with explicit redaction failure/non-application | `quarantine` |
| QLoRA source without provenance | `quarantine` |

No deletion, movement, or archival action is performed. Expiry is a
recommendation only.

### Deterministic Learning Value Score

Inputs:

```text
severity
novelty
recurrence
uncertainty
human_feedback
business_impact
safety_relevance
replayability
redundancy
staleness
context_specificity_risk
```

Positive component weights:

| Component | Weight |
|---|---:|
| Severity | 0.15 |
| Novelty | 0.10 |
| Recurrence | 0.14 |
| Uncertainty | 0.08 |
| Human feedback | 0.12 |
| Business impact | 0.08 |
| Safety relevance | 0.15 |
| Replayability | 0.08 |
| Verified evidence | 0.10 |

Penalties:

| Component | Maximum penalty |
|---|---:|
| Redundancy | 0.10 |
| Staleness | 0.08 |
| Context specificity | 0.10 |

Recommendations:

```text
metric_only
quarantine
review_required
admit_shadow
qlora_candidate
reject
```

High-signal, repeated, verified failures can reach review. One-off transient
failures remain metric-only. A verified semantically successful action with an
observed effect can become a shadow candidate, but only if privacy and evidence
gates pass.

### Admission Decision Engine

Decision targets:

```text
metric_only
memory_candidate
qlora_candidate
quarantine
reject
```

Allowed-use values:

```text
audit_only
retrieve_only
planner_hint
policy_hint
qlora_candidate
```

Phase 73.5 decisions enforce:

- HITL approval is execution authorization only and cannot promote memory;
- evidence and verifier records remain audit/metric records, not memory;
- missing verified evidence blocks memory and QLoRA admission;
- prohibited PII is rejected;
- unsafe redaction or missing provenance quarantines;
- QLoRA candidates require verified evidence, source hash, safe redaction,
  consent basis, and training-candidate retention;
- policy changes require human review and deterministic replay;
- current replay is always recorded as `scaffold_unverified`;
- no decision returns active memory;
- all decisions remain advisory and human-review-required.

### Pure Importers

Implemented pure adapters for:

- Phase 73 action/outcome pairs;
- runtime lesson rows;
- evidence bundle references;
- HITL response metadata;
- QLoRA source metadata.

Duplicate runtime lessons aggregate by stable idempotency key. Recurrence is
incremented instead of generating another active lesson.

### YAML Duplicate-Key Checker

Added:

- [`scripts/ci/check_yaml_duplicate_keys.py`](scripts/ci/check_yaml_duplicate_keys.py)
- [`scripts/ci/__init__.py`](scripts/ci/__init__.py)

The checker traverses the YAML syntax tree before last-value-wins parsing and
reports nested duplicate keys with first and duplicate line numbers.

Current result:

```text
YAML duplicate keys detected: 1
config/data_governance.yaml:30 duplicate 'data_governance.deletion'
(first at line 20)
```

The governance configuration was not silently modified in this phase.

### Dry-Run Generator

Added:

- [`scripts/demo/build_learning_admission_dry_run.py`](scripts/demo/build_learning_admission_dry_run.py)

The generator:

1. verifies the source Phase 73 manifest;
2. loads action and outcome ledgers;
3. joins outcomes to actions;
4. infers the locked domain from the trace;
5. verifies referenced files;
6. independently verifies evidence-bundle artifact hashes;
7. normalizes canonical records;
8. aggregates stable duplicates;
9. classifies retention;
10. scores value;
11. emits advisory admission decisions;
12. writes a SHA-256 manifest.

It does not import or call `MemoryManager`, the QLoRA pipeline, planner,
executor, Hand, BrowserAdapter, or policy mutation paths.

## 3. Current Learning Flow After Phase 73.5

```text
Phase 73 action/outcome ledger or other supported raw source
  |
  v
Pure source importer
  |
  v
learning-record.v1
  |
  +--> stable record_id/idempotency_key
  |
  +--> duplicate aggregation
  |
  +--> retention classification
  |
  +--> deterministic value score
  |
  v
learning-admission.v1
  |
  +--> metric_only
  +--> memory_candidate (shadow/retrieve-only, human review)
  +--> qlora_candidate (candidate only, human review)
  +--> quarantine
  +--> reject
  |
  v
Hash-manifested dry-run output only
```

Data-plane separation is explicit:

| Plane | Phase 73.5 treatment |
|---|---|
| Raw event/evidence | Source data, never treated directly as memory |
| Canonical record | Normalized, stable, evidence-linked |
| Memory candidate | Advisory shadow/retrieve-only target |
| QLoRA candidate | Candidate metadata only; no dataset write |
| Metric-only aggregate | Audit/measurement without retrieval admission |
| Quarantine/reject | Fail-closed privacy/provenance boundary |

## 4. What Is Still Not Enabled

- No autonomous self-improvement.
- No QLoRA training.
- No QLoRA dataset materialization.
- No memory write.
- No memory auto-promotion.
- No active-memory admission.
- No runtime policy mutation.
- No planner behavior change.
- No Hand or BrowserAdapter behavior change.
- No live browser execution.
- No live HITL action.
- No Digikala or Indeed automation.
- No claim that ARIA improved future behavior.
- No use of the replay scaffold as promotion proof.

## 5. Dry-Run Results

Source:

- [`output/phase73/learning_trace_from_phase72_20260606_032046/`](output/phase73/learning_trace_from_phase72_20260606_032046/)

Output:

- [`output/phase73/admission_dry_run_73_5/`](output/phase73/admission_dry_run_73_5/)

Manifest:

- [`output/phase73/admission_dry_run_73_5/manifest.json`](output/phase73/admission_dry_run_73_5/manifest.json)

Files:

```text
learning_records.jsonl
admission_decisions.jsonl
summary.json
manifest.json
```

Results:

| Metric | Result |
|---|---:|
| Canonical records | 11 |
| Admission decisions | 11 |
| Source manifest verified | Yes |
| Evidence manifests found | 1 |
| Evidence manifests hash-verified | 1 |
| Evidence manifest failures | 0 |
| Metric-only decisions | 8 |
| Memory candidates | 0 |
| QLoRA candidates | 0 |
| Quarantined | 3 |
| Rejected | 0 |
| Memory writes | 0 |
| QLoRA dataset writes | 0 |
| Runtime policy mutations | 0 |
| Planner behavior changes | 0 |

Retention distribution:

| Retention class | Count |
|---|---:|
| `raw_30d` | 4 |
| `audit_365d` | 4 |
| `quarantine` | 3 |

The three quarantined records are associated with the extraction evidence path:

- the extraction action/outcome;
- the evidence bundle record;
- the evidence-hash verification action/outcome.

The evidence bundle hashes validate, but the evidence metadata reports
`redaction_status=not_applied` while PII classification is unknown. Phase 73.5
therefore fails closed and does not admit the otherwise valuable extraction
success to memory.

Real-artifact regeneration produced the same 11 record IDs despite new
ingestion timestamps.

The output manifest independently validated:

```json
{
  "ok": true,
  "checked_count": 3,
  "errors": []
}
```

## 6. Governance Defects

### Confirmed Existing Defect

[`config/data_governance.yaml`](config/data_governance.yaml) defines
`data_governance.deletion` twice.

Effect:

- standard YAML parsers retain only the second mapping;
- `hard_delete_enabled`, `logical_delete_enabled`, and `redaction_enabled` are
  silently discarded from effective configuration;
- the visible file does not match effective runtime configuration.

Classification:

```text
KNOWN_GOVERNANCE_DEFECT_DETECTED
```

This defect is not introduced by Phase 73.5.

### Evidence Governance Gap

The locked Phase 72 evidence bundle is hash-valid but reports redaction was not
applied. Until PII classification and redaction are resolved, the extraction
record remains quarantined.

### Replay Governance Gap

Current replay remains `scaffold_unverified`. It cannot satisfy a policy or
memory promotion requirement.

## 7. Tests and Commands

Commands ran from `D:\Projects\ARIA`.

### Compile

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
.\.venv\Scripts\python.exe -m py_compile `
  src\aria\core\learning\records.py `
  scripts\demo\build_learning_admission_dry_run.py `
  scripts\ci\check_yaml_duplicate_keys.py
```

Result: passed.

### Focused Tests

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
.\.venv\Scripts\python.exe -m pytest `
  tests\unit\learning\test_learning_records.py `
  tests\unit\scripts\test_build_learning_admission_dry_run.py `
  tests\unit\scripts\test_yaml_duplicate_keys.py `
  tests\unit\learning\test_action_outcome_ledger.py `
  tests\unit\core\artifacts\test_evidence_bundle.py `
  tests\unit\core\test_qlora_pipeline.py `
  -q
```

Result: passed, `39` tests.

Coverage includes:

- timestamp-independent identity;
- evidence-sensitive identity;
- duplicate lesson aggregation;
- retention classes;
- high-signal versus routine scoring;
- transient failure suppression;
- gold-success shadow eligibility;
- missing-evidence blocking;
- QLoRA provenance/redaction gates;
- HITL non-promotion;
- replay-scaffold non-proof;
- evidence/verifier metric-only treatment;
- all importer types;
- YAML duplicate detection;
- source-manifest tamper rejection;
- evidence-bundle hash verification;
- no memory/QLoRA writes.

### Dry Run

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
.\.venv\Scripts\python.exe scripts\demo\build_learning_admission_dry_run.py `
  output\phase73\learning_trace_from_phase72_20260606_032046 `
  --repo-root . `
  --output-dir output\phase73\admission_dry_run_73_5
```

Result: passed.

### Duplicate-Key Check

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
.\.venv\Scripts\python.exe scripts\ci\check_yaml_duplicate_keys.py `
  config\data_governance.yaml
```

Result: exited `1` as designed and detected one existing duplicate key.

Interpretation:

```text
KNOWN_GOVERNANCE_DEFECT_DETECTED
```

### Ruff

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
.\.venv\Scripts\python.exe -m ruff check `
  src\aria\core\learning\records.py `
  scripts\demo\build_learning_admission_dry_run.py `
  scripts\ci\check_yaml_duplicate_keys.py `
  scripts\ci\__init__.py `
  tests\unit\learning\test_learning_records.py `
  tests\unit\scripts\test_build_learning_admission_dry_run.py `
  tests\unit\scripts\test_yaml_duplicate_keys.py
```

Result: passed.

## 8. Risks and Limitations

### Acceptable for Phase 73.5

- Decisions are JSONL dry-run artifacts, not a durable transactional admission
  database.
- Ingestion timestamps change between regenerations, while stable identities do
  not.
- Scoring weights are deterministic initial policy values and require future
  calibration.
- Source adapters support the required current formats, not every historical
  learning artifact.
- PII defaults to unknown and therefore blocks explicitly unredacted data.

### Must Fix Before Active Memory Admission

1. Repair the duplicate governance YAML mapping.
2. Require effective PII classification and redaction verification.
3. Persist admission records with a unique idempotency constraint.
4. Add atomic state transitions and review disposition.
5. Implement real deterministic replay.
6. Define cross-store expiry and deletion propagation.
7. Add effect monitoring, rollback, and retirement.
8. Prove restart-safe admission state.

### Must Fix Before QLoRA Training

1. Require an immutable dataset manifest.
2. Track source hash, license/consent, PII class, evidence, retention, and
   deletion lineage per row.
3. Apply hygiene to every materialized row.
4. Split by user, task, trace, and time to prevent leakage.
5. Freeze independent evaluation data.
6. Disable background training by default.
7. Add retry ceilings and stale-path rejection.
8. Prevent training from quarantined, expired, unverified, or unredacted data.

### Must Fix Before Public Beta

1. Wire a visible governance status for memory and training admission.
2. Add operator review and deletion controls.
3. Add retention reconciler dry-run/apply reports.
4. Validate privacy deletion across JSONL, Redis, Mem0, Qdrant, SQLite,
   evidence, datasets, and model lineage.
5. Complete the pending human-operated Phase 73.3 live shadow-ledger proof.
6. Establish production Judge behavior instead of permissive scaffolding.

## 9. Next Recommended Step

`Fix Governance Defects`

Minimum next work:

1. merge the duplicate `data_governance.deletion` mapping without changing the
   intended values;
2. add a repository-wide YAML duplicate-key CI gate;
3. define effective PII/redaction requirements for memory candidates;
4. regenerate the Phase 73.5 dry run and confirm the extraction record remains
   quarantined or becomes eligible only after verified redaction;
5. do not proceed to shadow memory writes until these gates pass.

