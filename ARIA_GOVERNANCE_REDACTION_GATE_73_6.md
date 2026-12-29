# ARIA Phase 73.6 - Governance Redaction and Admission Gate

**Date:** 2026-06-06  
**Baseline:** `[73.5] Canonical Learning Record and Memory Admission Foundation`  
**Verdict:** `PHASE73_6_GOVERNANCE_GATE_READY`

## 1. Executive Verdict

Phase 73.6 resolves the duplicate governance configuration defect and makes
memory/QLoRA privacy eligibility explicit and fail-closed.

Verified outcomes:

- the two `data_governance.deletion` mappings are merged without losing values;
- the single-file duplicate-key check passes;
- repository-wide `--all` scanning covers 89 scoped YAML/YML files and finds no
  duplicate mapping keys;
- memory candidates require safe PII and redaction state;
- QLoRA candidates require evidence, provenance, consent, safe PII, safe
  redaction, and the training-candidate retention class;
- prohibited PII is rejected;
- sensitive PII, failed redaction, and unknown PII with unapplied redaction are
  quarantined;
- the preserved Phase 73.6 dry run produces the same 11 canonical record IDs as
  Phase 73.5;
- the real extraction evidence remains quarantined because its redaction status
  is `not_applied` and PII classification is unknown;
- no memory, QLoRA, policy, planner, Hand, or browser behavior is enabled.

## 2. Governance Fix

File:

- [`config/data_governance.yaml`](config/data_governance.yaml)

### Before

The file contained two sibling mappings named `deletion`.

The first declared:

```yaml
hard_delete_enabled: true
logical_delete_enabled: true
redaction_enabled: true
```

The second declared:

```yaml
secure_wipe_enabled: false
require_confirmation: true
grace_period_days: 7
```

Standard YAML parsing retained only the second mapping and silently discarded
the first.

### After

The effective configuration now contains one mapping:

```yaml
deletion:
  hard_delete_enabled: true
  logical_delete_enabled: true
  redaction_enabled: true
  secure_wipe_enabled: false
  require_confirmation: true
  grace_period_days: 7
```

Effective parsed keys:

| Key | Value |
|---|---|
| `hard_delete_enabled` | `true` |
| `logical_delete_enabled` | `true` |
| `redaction_enabled` | `true` |
| `secure_wipe_enabled` | `false` |
| `require_confirmation` | `true` |
| `grace_period_days` | `7` |

There were no conflicting keys between the original mappings. Every intended
value was preserved, and no unrelated configuration was changed.

## 3. YAML Duplicate-Key Gate

Checker:

- [`scripts/ci/check_yaml_duplicate_keys.py`](scripts/ci/check_yaml_duplicate_keys.py)

Supported modes:

```powershell
.\.venv\Scripts\python.exe scripts\ci\check_yaml_duplicate_keys.py `
  config\data_governance.yaml

.\.venv\Scripts\python.exe scripts\ci\check_yaml_duplicate_keys.py --all
```

`--all` scans:

```text
config/**/*.yaml
config/**/*.yml
contracts/**/*.yaml
contracts/**/*.yml
.github/**/*.yaml
.github/**/*.yml
*.yaml
*.yml
```

The scan:

- resolves and deduplicates file paths;
- sorts paths deterministically;
- traverses YAML mapping nodes before last-value-wins parsing;
- reports file path, nested key path, first line, and duplicate line;
- exits non-zero when duplicates are found;
- supports JSON output for CI evidence.

### Single-File Result

```text
YAML duplicate key check passed.
```

### Repository-Wide Result

```json
{
  "duplicate_count": 0,
  "files": {},
  "ok": true,
  "scanned_file_count": 89
}
```

No external or pre-existing duplicate-key defect remains in the scoped YAML
set.

## 4. Redaction/PII Admission Rules

Implementation:

- [`src/aria/core/learning/records.py`](src/aria/core/learning/records.py)

### Metric-Only

A record remains metric/audit-only when:

- it is a HITL approval or response;
- it is an evidence or verifier record;
- verified evidence is missing;
- it has routine/low-value information;
- it does not satisfy memory or QLoRA candidate gates.

Missing evidence never becomes memory or a QLoRA candidate.

### Memory Candidate

A memory candidate requires:

- verified evidence; or
- an explicit `manual_feedback` source that is:
  - PII class `none`;
  - consent basis not `unknown`;
  - redaction status `not_required`;
- PII class `none` or `low`;
- redaction status `applied` or `not_required`;
- a value recommendation of `review_required` or `admit_shadow`;
- human review.

Allowed use remains:

```text
retrieve_only
```

No candidate is promoted to active memory.

### QLoRA Candidate

A QLoRA candidate requires:

- verified evidence;
- a source hash/provenance;
- consent basis not `unknown`;
- PII class `none` or `low`;
- redaction status `applied` or `not_required`;
- retention class exactly `training_candidate_30d`;
- human dataset review and leakage-safe split requirements.

Allowed use remains:

```text
qlora_candidate
```

No dataset is written and no training is started.

### Quarantine

Quarantine applies to:

- failed redaction;
- sensitive PII without an explicit approved policy;
- unknown PII with `not_applied` redaction;
- candidate-level unknown PII even when redaction is marked applied;
- unsafe/missing redaction state for memory or QLoRA candidacy;
- missing QLoRA provenance or consent;
- an incorrect QLoRA retention class.

### Reject

PII class `prohibited` is rejected.

### Replay

Policy changes still require deterministic replay, but the current replay
implementation remains:

```text
scaffold_unverified
```

It cannot satisfy promotion proof.

## 5. Dry-Run Results

Source:

- [`output/phase73/learning_trace_from_phase72_20260606_032046/`](output/phase73/learning_trace_from_phase72_20260606_032046/)

Preserved Phase 73.6 output:

- [`output/phase73/admission_dry_run_73_6/`](output/phase73/admission_dry_run_73_6/)

Manifest:

- [`output/phase73/admission_dry_run_73_6/manifest.json`](output/phase73/admission_dry_run_73_6/manifest.json)

| Metric | Result |
|---|---:|
| Canonical records | 11 |
| Admission decisions | 11 |
| Metric-only | 8 |
| Memory candidates | 0 |
| QLoRA candidates | 0 |
| Quarantined | 3 |
| Rejected | 0 |
| Evidence manifests found | 1 |
| Evidence manifests verified | 1 |
| Evidence manifest failures | 0 |
| Memory writes | 0 |
| QLoRA dataset writes | 0 |
| Runtime policy mutations | 0 |
| Planner behavior changes | 0 |

Retention distribution:

| Class | Count |
|---|---:|
| `raw_30d` | 4 |
| `audit_365d` | 4 |
| `quarantine` | 3 |

Target distribution:

| Target | Count |
|---|---:|
| `metric_only` | 8 |
| `quarantine` | 3 |

The quarantined records are still linked to successful extraction/evidence
verification. Their hashes are valid, but:

```text
redaction_status = not_applied
pii_class = unknown
```

The gate correctly prevents memory and QLoRA admission.

Determinism check:

```json
{
  "same_count": true,
  "same_ids": true,
  "old_count": 11,
  "new_count": 11
}
```

Manifest verification:

```json
{
  "ok": true,
  "checked_count": 3,
  "mismatches": []
}
```

## 6. What Is Still Not Enabled

- No operational memory write.
- No active memory.
- No memory auto-promotion.
- No QLoRA dataset.
- No QLoRA training.
- No autonomous self-improvement.
- No runtime policy mutation.
- No planner behavior change.
- No Hand or BrowserAdapter behavior change.
- No live browser automation.
- No Digikala or Indeed automation.
- No use of replay scaffolding as promotion proof.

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
  -q
```

Result: passed, `31` tests.

Coverage includes:

- merged governance values and no duplicate deletion mapping;
- repository-wide YAML discovery with clean and duplicate fixtures;
- single-file duplicate detection;
- unknown PII/unapplied redaction quarantine;
- failed-redaction quarantine;
- sensitive-PII quarantine;
- safe `none`/`low` memory candidates;
- explicit non-sensitive manual-feedback exception;
- QLoRA evidence, provenance, consent, PII, redaction, and retention gates;
- advisory-only dry-run decisions;
- no active decisions or memory/QLoRA writes.

### Focused Regression Slice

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

Result: passed, `47` tests.

### Single-File YAML Check

```powershell
.\.venv\Scripts\python.exe scripts\ci\check_yaml_duplicate_keys.py `
  config\data_governance.yaml
```

Result: passed.

### Repository-Wide YAML Check

```powershell
.\.venv\Scripts\python.exe scripts\ci\check_yaml_duplicate_keys.py --all
```

Result: passed, `89` files scanned and `0` duplicate keys.

### Dry Run

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
.\.venv\Scripts\python.exe scripts\demo\build_learning_admission_dry_run.py `
  output\phase73\learning_trace_from_phase72_20260606_032046 `
  --repo-root . `
  --output-dir output\phase73\admission_dry_run_73_6
```

Result: passed.

### Ruff

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
.\.venv\Scripts\python.exe -m ruff check `
  src\aria\core\learning\records.py `
  scripts\demo\build_learning_admission_dry_run.py `
  scripts\ci\check_yaml_duplicate_keys.py `
  tests\unit\learning\test_learning_records.py `
  tests\unit\scripts\test_build_learning_admission_dry_run.py `
  tests\unit\scripts\test_yaml_duplicate_keys.py
```

Result: passed.

## 8. Risks and Limitations

### Acceptable for This Phase

- Admission remains file-based and advisory.
- PII is conservative: unknown classification blocks candidate admission.
- The repository-wide scanner covers the required project paths, not arbitrary
  vendor or virtual-environment trees.
- Retention classes remain recommendations rather than deletion actions.
- Scoring weights remain initial deterministic policy values.

### Must Fix Before Shadow Memory Admission

- Persist admission candidates in a restart-safe transactional store.
- Add explicit human disposition and reviewer identity.
- Add candidate versioning, state-transition idempotency, and rollback.
- Define how safe PII classification is generated and verified.
- Keep planner retrieval disconnected until shadow candidate behavior is
  independently evaluated.

### Must Fix Before QLoRA

- Add immutable dataset manifests and source-to-row lineage.
- Enforce deletion propagation.
- Apply hygiene to every source row.
- Add user/task/trace/time leakage-safe splits.
- Freeze independent evaluation data.
- Disable training worker auto-start by default.
- Add retry ceilings and path validation.

### Must Fix Before Public Beta

- Implement cross-store retention enforcement and deletion verification.
- Add operator-visible governance and quarantine review.
- Complete real deterministic replay.
- Complete the pending Phase 73.3 human live shadow-ledger proof.
- Replace permissive Judge scaffolding in production paths.

## 9. Next Recommended Step

`Proceed to Shadow Memory Admission`

This recommendation means:

- persist eligible candidate and review states in an isolated shadow store;
- do not write to operational semantic/episodic memory;
- do not expose candidates to planner retrieval;
- use safe synthetic or explicitly non-sensitive reviewed fixtures first;
- retain human review, evidence, privacy, and replay gates.
