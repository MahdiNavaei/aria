# ARIA Phase 73.8 - Shadow Memory Review API and Operator Workflow

## 1. Executive Verdict

Verdict: `PHASE73_8_SHADOW_REVIEW_READY`

Phase 73.8 added a safe review-only operator surface over the isolated Phase
73.7 shadow memory admission store. The implementation supports listing,
inspection, review transitions, API access, CLI operation, review-summary export,
and offline verification.

No active memory promotion path was added. No candidate can become operational
memory, planner-visible memory, QLoRA dataset input, policy mutation, or active
self-improvement through this service, CLI, API, verifier, or tests.

## 2. What Was Implemented

| Area | Status | Path |
| --- | --- | --- |
| Review service | Implemented | `src/aria/core/learning/shadow_review_service.py` |
| Review API routes | Implemented | `src/aria/api/routes/shadow_admissions.py` |
| API router registration | Implemented | `src/aria/api/main.py` |
| CLI helper | Implemented | `scripts/demo/review_shadow_memory_admissions.py` |
| Verifier extension | Implemented | `scripts/demo/verify_shadow_memory_admission.py` |
| Service tests | Implemented | `tests/unit/learning/test_shadow_review_service.py` |
| CLI tests | Implemented | `tests/unit/scripts/test_review_shadow_memory_admissions.py` |
| API tests | Implemented | `tests/unit/api/test_shadow_admissions_api.py` |
| Review summary artifact | Generated | `output/phase73/shadow_memory_admission_73_7/review_summary.json` |

API prefix:

```text
/api/learning/shadow-admissions
```

Endpoints:

```text
GET  /api/learning/shadow-admissions
GET  /api/learning/shadow-admissions/summary
GET  /api/learning/shadow-admissions/{candidate_id}
POST /api/learning/shadow-admissions/{candidate_id}/review
```

The service supports filters for:

- state;
- admission target;
- PII class;
- redaction status;
- source kind;
- task id;
- domain;
- minimum score;
- human-review requirement.

## 3. Review Workflow

```text
list -> inspect -> review transition -> audit -> verify
```

Operator flow:

1. List candidates with optional filters.
2. Inspect a candidate and review evidence refs, reason codes, privacy/redaction
   state, score, allowed use, current state, and allowed next states.
3. Submit a review transition with `transition_id`, `reviewer`, and `reason`.
4. The service appends an audit transition and refreshes review artifacts.
5. Run the offline verifier to validate hashes, state-machine safety, and
   contamination counters.

## 4. Allowed and Forbidden Transitions

Allowed transitions:

```text
shadow_pending -> shadow_review_required
shadow_pending -> shadow_quarantined
shadow_pending -> shadow_rejected
shadow_review_required -> shadow_quarantined
shadow_review_required -> shadow_rejected
shadow_quarantined -> shadow_retired
shadow_rejected -> shadow_retired
```

Forbidden review targets rejected by the service/API/CLI:

```text
active
operational_memory
planner_visible
qlora_dataset
policy_patch
```

Required review metadata:

- `transition_id`
- `reviewer`
- `reason`

Transition retries are idempotent by `transition_id` when the retried payload
matches the original transition.

## 5. Current Store Summary

Real store:

```text
output/phase73/shadow_memory_admission_73_7
```

Review summary:

```text
output/phase73/shadow_memory_admission_73_7/review_summary.json
```

Manifest:

```text
output/phase73/shadow_memory_admission_73_7/manifest.json
```

| Metric | Value |
| --- | ---: |
| total candidates | `3` |
| quarantined | `3` |
| rejected | `0` |
| review-required | `0` |
| retired | `0` |
| transition audit rows | `0` |
| human-review-required rows | `3` |
| active contamination | `0` |
| planner-visible contamination | `0` |
| operational-memory contamination | `0` |
| QLoRA-dataset contamination | `0` |
| memory writes | `0` |
| policy mutations | `0` |

Current candidates are still blocked because all three have:

- `pii_class=unknown`
- `redaction_status=not_applied`
- quarantine reason codes preserving privacy/redaction blockers

## 6. Example Operator Commands

List:

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
.\.venv\Scripts\python.exe scripts\demo\review_shadow_memory_admissions.py `
  --store-dir output\phase73\shadow_memory_admission_73_7 `
  list --state shadow_quarantined
```

Show:

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
.\.venv\Scripts\python.exe scripts\demo\review_shadow_memory_admissions.py `
  --store-dir output\phase73\shadow_memory_admission_73_7 `
  show <candidate_id>
```

Transition:

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
.\.venv\Scripts\python.exe scripts\demo\review_shadow_memory_admissions.py `
  --store-dir output\phase73\shadow_memory_admission_73_7 `
  transition <candidate_id> `
  --to shadow_retired `
  --reviewer <operator-name> `
  --reason "retire quarantined stale candidate" `
  --transition-id <stable-transition-id>
```

Summary:

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
.\.venv\Scripts\python.exe scripts\demo\review_shadow_memory_admissions.py `
  --store-dir output\phase73\shadow_memory_admission_73_7 `
  summary
```

Export:

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
.\.venv\Scripts\python.exe scripts\demo\review_shadow_memory_admissions.py `
  --store-dir output\phase73\shadow_memory_admission_73_7 `
  export
```

Verify:

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
.\.venv\Scripts\python.exe scripts\demo\verify_shadow_memory_admission.py `
  output\phase73\shadow_memory_admission_73_7 `
  --repo-root .
```

## 7. Tests and Commands

Commands run from `D:\Projects\ARIA`:

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
.\.venv\Scripts\python.exe -m py_compile `
  src\aria\core\learning\shadow_review_service.py `
  scripts\demo\review_shadow_memory_admissions.py `
  scripts\demo\verify_shadow_memory_admission.py `
  src\aria\api\routes\shadow_admissions.py `
  src\aria\api\main.py
```

Result: passed.

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
.\.venv\Scripts\python.exe -m pytest `
  tests\unit\learning\test_shadow_admission_store.py `
  tests\unit\learning\test_shadow_review_service.py `
  tests\unit\scripts\test_review_shadow_memory_admissions.py `
  tests\unit\scripts\test_verify_shadow_memory_admission.py `
  tests\unit\api\test_shadow_admissions_api.py `
  -q
```

Result: passed, `22 passed`.

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
.\.venv\Scripts\python.exe scripts\demo\review_shadow_memory_admissions.py `
  --store-dir output\phase73\shadow_memory_admission_73_7 `
  summary
```

Result: passed, `candidate_count=3`, contamination counters all `0`.

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
.\.venv\Scripts\python.exe scripts\demo\review_shadow_memory_admissions.py `
  --store-dir output\phase73\shadow_memory_admission_73_7 `
  export
```

Result: passed, wrote `review_summary.json` and refreshed `manifest.json`.

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
.\.venv\Scripts\python.exe scripts\demo\verify_shadow_memory_admission.py `
  output\phase73\shadow_memory_admission_73_7 `
  --repo-root .
```

Result: passed:

```json
{
  "candidate_count": 3,
  "errors": [],
  "manifest_files_checked": 3,
  "manifest_verified": true,
  "ok": true,
  "transition_count": 0,
  "warnings": []
}
```

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
.\.venv\Scripts\python.exe -m ruff check `
  src\aria\core\learning\shadow_review_service.py `
  scripts\demo\review_shadow_memory_admissions.py `
  scripts\demo\verify_shadow_memory_admission.py `
  src\aria\api\routes\shadow_admissions.py `
  src\aria\api\main.py `
  tests\unit\learning\test_shadow_review_service.py `
  tests\unit\scripts\test_review_shadow_memory_admissions.py `
  tests\unit\api\test_shadow_admissions_api.py `
  tests\unit\api\__init__.py
```

Result: passed.

```powershell
git diff --check -- `
  src\aria\core\learning\shadow_review_service.py `
  scripts\demo\review_shadow_memory_admissions.py `
  scripts\demo\verify_shadow_memory_admission.py `
  src\aria\api\routes\shadow_admissions.py `
  src\aria\api\main.py `
  tests\unit\learning\test_shadow_review_service.py `
  tests\unit\scripts\test_review_shadow_memory_admissions.py `
  tests\unit\api\test_shadow_admissions_api.py `
  tests\unit\api\__init__.py `
  output\phase73\shadow_memory_admission_73_7 `
  ARIA_SHADOW_MEMORY_REVIEW_API_73_8.md `
  Docs\AGENTS_LEDGER.md
```

Result: passed with LF/CRLF normalization warning for `src/aria/api/main.py`.

Full `git diff --check` also passed with existing LF/CRLF normalization warnings
across previously dirty files.

## 8. What Is Still Not Enabled

- No active memory.
- No operational semantic memory write.
- No operational episodic memory write.
- No planner retrieval.
- No planner-visible candidate flag.
- No QLoRA dataset write.
- No QLoRA training.
- No policy mutation.
- No BrowserAdapter/HandExecutor/live automation.
- No Digikala/Indeed automation.
- No HITL approval or bypass.
- No autonomous self-improvement.
- No use of replay scaffold as promotion proof.

## 9. Risks and Limitations

Acceptable for this phase:

- API has no custom authentication layer in this phase; it is review-only and
  local-store scoped.
- The real store contains no eligible memory candidates, only quarantined
  candidates.
- No frontend was added.

Must fix before active memory:

- Add explicit authorization around review endpoints.
- Add redaction/PII resolution and documented reviewer policy.
- Add deterministic replay that re-executes the real decision path.
- Add an explicit, separate promotion gate if active memory is ever introduced.

Must fix before Digikala learning:

- Add domain-specific safety contracts and redaction classification.
- Keep all external-site learning read-only until evidence and retention gates are
  enforced.

Must fix before QLoRA/public beta:

- Add QLoRA lineage manifests, consent lineage, deletion propagation, and
  leakage-safe split checks.
- Add CI verifier enforcement for store/review artifacts.
- Add retention expiry enforcement and monitoring for review backlog.

## 10. Next Recommended Step

`Proceed to Redaction Resolution Pipeline`

The current blocker for eligible memory remains unresolved privacy governance:
the real quarantined extraction records have unknown PII and unapplied redaction.
The safest next step is resolving classification/redaction before adding any
memory promotion path.
