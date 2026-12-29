# ARIA Phase 73.7 - Shadow Memory Admission Store

## 1. Executive Verdict

Verdict: `PHASE73_7_READY_WITH_NO_ELIGIBLE_MEMORY`

Phase 73.7 implemented a restart-safe, isolated shadow memory admission store and
import/verifier tooling. The real Phase 73.6 dry-run imported only quarantined
records:

- memory candidates imported: `0`
- quarantined imported: `3`
- rejected imported: `0`
- metric-only skipped: `8`

This is a pass for Phase 73.7 because the objective is a governed review store,
not active memory promotion. No shadow candidate became operational memory,
planner-visible memory, QLoRA dataset input, or active policy.

## 2. What Was Implemented

| Area | Status | Path |
| --- | --- | --- |
| Shadow admission store | Implemented | `src/aria/core/learning/shadow_admission_store.py` |
| Dry-run importer | Implemented | `scripts/demo/import_shadow_memory_admissions.py` |
| Store verifier | Implemented | `scripts/demo/verify_shadow_memory_admission.py` |
| Store tests | Implemented | `tests/unit/learning/test_shadow_admission_store.py` |
| Importer tests | Implemented | `tests/unit/scripts/test_import_shadow_memory_admissions.py` |
| Verifier tests | Implemented | `tests/unit/scripts/test_verify_shadow_memory_admission.py` |
| Real Phase 73.6 import artifact | Generated | `output/phase73/shadow_memory_admission_73_7/` |

The implementation is audit/review only. It does not import metric-only decisions
as candidates and does not write to operational memory, planner retrieval, policy,
BrowserAdapter, HandExecutor, or QLoRA paths.

## 3. Store Schema

Store path:

```text
output/phase73/shadow_memory_admission_73_7/shadow_memory_admission.sqlite
```

Schema version:

```text
phase73.shadow_memory_admission.v1
```

Candidate fields persisted:

| Field | Purpose |
| --- | --- |
| `candidate_id` | Deterministic shadow id derived from record identity |
| `record_id` | Canonical `learning-record.v1` id |
| `idempotency_key` | Unique deterministic key for restart-safe upsert |
| `source_kind` | Learning source kind |
| `scope_json` | Task/run/step/domain/capability scope |
| `signal_summary_json` | Outcome, polarity, repeat count, success/effect flags |
| `evidence_refs_json` | Evidence reference URIs |
| `evidence_bundle_ids_json` | Evidence bundle ids |
| `evidence_hashes_json` | Evidence content hashes |
| `retention_class` | Advisory retention class |
| `admission_target` | `memory_candidate`, `quarantine`, or `reject` |
| `allowed_use` | Advisory allowed use from the admission decision |
| `human_review_required` | Whether human review is required |
| `pii_class` | Privacy classification |
| `redaction_status` | Evidence redaction state |
| `score` | Deterministic learning-value score |
| `reason_codes_json` | Admission/governance reason codes |
| `evidence_requirements_json` | Required follow-up evidence gates |
| `state` | Phase 73.7 shadow state |
| `planner_visible` | Always `0` in Phase 73.7 |
| `operational_memory_written` | Always `0` in Phase 73.7 |
| `qlora_dataset_written` | Always `0` in Phase 73.7 |
| `created_at`, `updated_at`, `last_seen_at` | Restart/upsert timestamps |
| `seen_count` | Re-import count for the same idempotency key |
| `reviewer`, `disposition`, `disposition_reason`, `disposed_at` | Review/disposition metadata |

Allowed states:

```text
shadow_pending
shadow_review_required
shadow_quarantined
shadow_rejected
shadow_retired
```

Allowed Phase 73.7 transitions:

```text
shadow_pending -> shadow_review_required
shadow_pending -> shadow_quarantined
shadow_pending -> shadow_rejected
shadow_review_required -> shadow_quarantined
shadow_review_required -> shadow_rejected
shadow_quarantined -> shadow_retired
shadow_rejected -> shadow_retired
```

Forbidden:

```text
any -> active
any -> operational_memory
any -> planner_visible
```

Idempotency behavior:

- `idempotency_key` is unique.
- Duplicate imports update `last_seen_at`, `updated_at`, and increment `seen_count`.
- Duplicate imports do not create duplicate rows.
- `created_at` remains stable.
- Quarantined/rejected/retired states are not downgraded by re-import.
- Review transitions require `transition_id`, `reviewer`, `reason`, timestamp, and append an audit row.

## 4. Import Results

Source dry-run:

```text
output/phase73/admission_dry_run_73_6
```

Output store:

```text
output/phase73/shadow_memory_admission_73_7
```

Manifest:

```text
output/phase73/shadow_memory_admission_73_7/manifest.json
```

Import summary:

| Metric | Value |
| --- | ---: |
| dry-run files hash-verified | `3` |
| canonical records | `11` |
| admission decisions | `11` |
| imported candidates | `3` |
| memory candidates imported | `0` |
| quarantined imported | `3` |
| rejected imported | `0` |
| metric-only skipped | `8` |
| QLoRA candidates skipped | `0` |
| planner behavior changes | `0` |
| memory writes | `0` |
| QLoRA dataset writes | `0` |
| runtime policy mutations | `0` |

Final candidate rows:

| Candidate | Record | Target | State | PII | Redaction | Seen |
| --- | --- | --- | --- | --- | --- | ---: |
| `smc_32ea2338226d8d7804bb22bc` | `lr_dfc65dc98ef119dc7c9bc122` | `quarantine` | `shadow_quarantined` | `unknown` | `not_applied` | `2` |
| `smc_81b5e8107c2b4ab94e6bd9e4` | `lr_55c670a64137410d9053122e` | `quarantine` | `shadow_quarantined` | `unknown` | `not_applied` | `2` |
| `smc_f9bab4bc959055688769c32c` | `lr_5c1b670071ca9d04a7bf571c` | `quarantine` | `shadow_quarantined` | `unknown` | `not_applied` | `2` |

The `seen_count=2` values are expected for this checkpoint because the final
import was run against an already-created Phase 73.7 store, proving deterministic
upsert rather than duplicate row creation.

## 5. Verifier Results

Verifier command:

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
.\.venv\Scripts\python.exe scripts\demo\verify_shadow_memory_admission.py `
  output\phase73\shadow_memory_admission_73_7 `
  --repo-root .
```

Result:

```json
{
  "candidate_count": 3,
  "errors": [],
  "manifest_files_checked": 2,
  "manifest_verified": true,
  "ok": true,
  "schema_version": "phase73.shadow_memory_admission.verification.v1",
  "store_dir": "output/phase73/shadow_memory_admission_73_7",
  "transition_count": 0,
  "warnings": []
}
```

Verifier checks covered:

- store exists;
- manifest hashes match;
- no active candidates exist;
- no planner-visible candidates exist;
- no operational memory writes exist;
- no QLoRA dataset writes exist;
- idempotency keys are unique;
- quarantined records include privacy/redaction reason codes;
- evidence refs/hashes/bundle ids are preserved;
- review-transition audit table exists;
- existing transitions, if any, must match the allowed state machine.

## 6. What Is Still Not Enabled

- No operational semantic memory write.
- No operational episodic memory write.
- No active memory state.
- No planner retrieval.
- No planner behavior change.
- No policy mutation.
- No QLoRA dataset creation.
- No QLoRA training.
- No BrowserAdapter or HandExecutor execution.
- No live automation.
- No Digikala/Indeed automation.
- No claim of improved agent behavior.
- No use of replay scaffold as promotion proof.

## 7. Tests and Commands

Commands run from `D:\Projects\ARIA`:

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
.\.venv\Scripts\python.exe -m py_compile `
  src\aria\core\learning\shadow_admission_store.py `
  scripts\demo\import_shadow_memory_admissions.py `
  scripts\demo\verify_shadow_memory_admission.py
```

Result: passed.

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
.\.venv\Scripts\python.exe -m pytest `
  tests\unit\learning\test_shadow_admission_store.py `
  tests\unit\scripts\test_import_shadow_memory_admissions.py `
  tests\unit\scripts\test_verify_shadow_memory_admission.py `
  tests\unit\learning\test_learning_records.py `
  -q
```

Result: passed, `37 passed`.

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
.\.venv\Scripts\python.exe scripts\demo\import_shadow_memory_admissions.py `
  output\phase73\admission_dry_run_73_6 `
  --repo-root . `
  --output-dir output\phase73\shadow_memory_admission_73_7
```

Result: passed, `imported_count=3`, `quarantined_imported=3`.

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
.\.venv\Scripts\python.exe scripts\demo\verify_shadow_memory_admission.py `
  output\phase73\shadow_memory_admission_73_7 `
  --repo-root .
```

Result: passed, `ok=true`.

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
.\.venv\Scripts\python.exe -m ruff check `
  src\aria\core\learning\shadow_admission_store.py `
  scripts\demo\import_shadow_memory_admissions.py `
  scripts\demo\verify_shadow_memory_admission.py `
  tests\unit\learning\test_shadow_admission_store.py `
  tests\unit\scripts\test_import_shadow_memory_admissions.py `
  tests\unit\scripts\test_verify_shadow_memory_admission.py
```

Result: passed.

## 8. Risks and Limitations

Acceptable for this phase:

- The store is SQLite and local-artifact based, not a distributed admission service.
- The real Phase 73.6 source has no eligible memory candidates.
- Review state exists as code and DB audit, but no UI/API review workflow is enabled.

Must fix before active memory admission:

- Add explicit human review API/UI or operator workflow.
- Add transactional cross-store lifecycle handling.
- Add deterministic replay that re-executes real decision paths.
- Add redaction/PII classification resolution for currently quarantined extraction evidence.

Must fix before Digikala learning:

- Keep domain-specific learning disabled until site-specific read-only contracts,
  safety policies, and redaction classifiers are proven.
- Add environment-specific admission tests and forbidden-action scans.

Must fix before QLoRA:

- Add source manifests, consent lineage, PII/redaction lineage, deletion propagation,
  and leakage-safe split verification.
- Keep `qlora_dataset_writes=0` until candidate governance is complete.

Must fix before public beta:

- Move from artifact-local SQLite to an auditable durable service or explicitly
  governed artifact retention process.
- Add monitoring for stale quarantine, review backlog, and retention expiry.
- Add CI enforcement for verifier checks on generated admission artifacts.

## 9. Next Recommended Step

`Proceed to Shadow Memory Review API`

The next safe step is to add a read-only/review-only operator interface or API
around this store, keeping active memory promotion disabled until redaction,
review, retention, and replay gates are enforceable.
