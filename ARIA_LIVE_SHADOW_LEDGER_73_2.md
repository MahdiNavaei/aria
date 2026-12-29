# ARIA Phase 73.2 - Live Shadow Action/Outcome Ledger Emission

Timestamp: `2026-06-06T07:23:41.1839392+03:30`

Verdict: `PHASE73_LIVE_SHADOW_LEDGER_READY`

## Assumptions

- Latest verified checkpoint used: `[73.1] Action/Outcome Ledger and Advisory Learning Trace Foundation`.
- This phase is implementation plus safe validation only. The live restart-resume harness was not run.
- No human HITL approval was submitted by Codex in this phase.
- Shadow ledger output is audit-only and may be disabled with `ARIA_PHASE73_SHADOW_LEDGER_DISABLED`.
- Existing runtime files already contained uncommitted Phase 69-72 changes; this phase only adds Phase 73.2 shadow emission hooks.

## Existing Phase 73.1 Foundation Used

| Foundation | Source | Used In 73.2 |
| --- | --- | --- |
| Action ledger schema | `scripts/demo/build_phase72_learning_trace.py` | Reused as `phase73.action_ledger.v1` live JSONL records. |
| Outcome ledger schema | `scripts/demo/build_phase72_learning_trace.py` | Reused as `phase73.outcome_ledger.v1` live JSONL records. |
| Advisory-only contract | `ARIA_LEARNING_TRACE_FOUNDATION_73_1.md` | Preserved in live `summary.json`. |
| Hash manifest model | `scripts/demo/verify_learning_trace.py` | Extended for live shadow ledger manifest validation. |
| Offline trace baseline | `output/phase73/learning_trace_from_phase72_20260606_032046/` | Used as the model for live/offline parity checks. |

## Runtime Emission Design

The design records what runtime code already did. It does not control policy, approve HITL, change task state, invoke LLMs, execute browser actions, or start learning.

Runtime output path:

```text
output/tasks/<task_id>/learning_trace/
```

Files emitted:

| File | Purpose |
| --- | --- |
| `action_ledger.jsonl` | Append-only action records with component, capability, parameters, HITL flags, safety decision, and evidence refs. |
| `outcome_ledger.jsonl` | Append-only outcome records linked to action ids. |
| `summary.json` | Trace summary with advisory-only, no-QLoRA, no-self-improvement, and no-runtime-policy-mutation claims. |
| `manifest.json` | SHA-256 hashes for ledger and summary files. |

All live writes use best-effort error handling. Ledger write failures are logged as warnings and do not change task execution results.

## Files Changed

| Path | Status | Notes |
| --- | --- | --- |
| `src/aria/core/learning/action_outcome_ledger.py` | Added | Reusable append-only writer and runtime emission helpers. |
| `src/aria/api/routes/tasks.py` | Modified | Added shadow emission calls for submit, resume, HITL response, and terminal verification. File had prior uncommitted Phase 69-72 changes. |
| `src/aria/core/hand/executor.py` | Modified | Added best-effort Hand execution shadow emission after producer instrumentation. |
| `scripts/demo/verify_live_shadow_ledger.py` | Added | Strict offline verifier for live shadow ledger directories. |
| `scripts/demo/compare_phase73_offline_vs_live_ledger.py` | Added | Offline-vs-live action/outcome parity comparator. |
| `tests/unit/learning/test_action_outcome_ledger.py` | Added | Writer and Hand emission unit coverage. |
| `tests/unit/scripts/test_verify_live_shadow_ledger.py` | Added | Positive and negative verifier coverage. |
| `tests/unit/scripts/test_compare_phase73_offline_vs_live_ledger.py` | Added | Comparator positive and negative coverage. |
| `output/phase73/live_shadow_ledger_synthetic_73_2/` | Added artifact | Synthetic live trace used for verifier and parity proof. |
| `output/phase73/offline_shadow_ledger_synthetic_73_2/` | Added artifact | Synthetic offline baseline for parity comparison. |
| `output/phase73/phase73_2_synthetic_evidence.json` | Added artifact | Local synthetic evidence target used by trace refs. |

## Action Ledger Emission Points

| Emission Point | File | Action Type(s) | Notes |
| --- | --- | --- | --- |
| Task submission | `src/aria/api/routes/tasks.py` | `task_submission` | Records goal/domain/status after task state persistence. |
| Resume API call | `src/aria/api/routes/tasks.py` | `resume_api_call` | Records `not_resumable`, `resume_already_in_progress`, or `resume_started`. |
| HITL response | `src/aria/api/routes/tasks.py` | `manual_hitl_approval`, `manual_hitl_response` | Records applied/ignored response, expected request id, and manual-safety flags. |
| Hand execution | `src/aria/core/hand/executor.py` | `browser_navigate`, `browser_extract`, `hitl_request`, generic capability action | Maps `web.navigate` and `web.extract`; HITL-required results are marked blocked/waiting human. |
| Terminal verification | `src/aria/api/routes/tasks.py` | `structured_result_verification`, `evidence_hash_verification` | Records final structured-result checks and linked evidence manifest refs when available. |

## Outcome Ledger Emission Points

Every Phase 73.2 helper appends an outcome for its action in the same writer operation:

| Action Type | Outcome Semantics |
| --- | --- |
| `task_submission` | Submitted, quarantined, or failed based on existing task status. |
| `resume_api_call` | Completed for API response status; no resume behavior changes. |
| `manual_hitl_approval` / `manual_hitl_response` | Accepted or ignored based on existing HITL path result. |
| `browser_navigate` / `browser_extract` | Completed, failed, or blocked waiting human based on existing `ExecutionResult`. |
| `structured_result_verification` | Verified or failed based on fields present in persisted result shape. |
| `evidence_hash_verification` | Linked manifest reference for downstream hash validation. |

## Verifier Coverage

`scripts/demo/verify_live_shadow_ledger.py` verifies:

- required files exist: `summary.json`, `manifest.json`, `action_ledger.jsonl`, `outcome_ledger.jsonl`;
- task id is present and consistent;
- schema versions match Phase 73.2 live shadow schemas;
- summary is advisory-only and claims no runtime policy mutation, no QLoRA, no self-improvement, and no runtime behavior change;
- action and outcome ids are unique;
- action/outcome ledger sequences are append-compatible;
- every action has at least one outcome;
- every executed or approved action has an outcome;
- HITL action records include a request id;
- manual HITL records do not claim hidden approval, auto approval, or automation mode;
- forbidden live-learning claims are absent from record text;
- manifest file hashes match;
- executed `browser_extract` and `evidence_hash_verification` actions include evidence refs.

Negative unit tests cover:

- missing outcome for executed action;
- HITL approval without request id;
- hidden approval claim;
- QLoRA or self-improvement claim;
- runtime policy mutation claim;
- malformed schema;
- outcome referencing an unknown action id;
- missing task id.

## Parity Comparison Status

`scripts/demo/compare_phase73_offline_vs_live_ledger.py` compares offline and live trace directories for:

- core action type coverage;
- missing live action types;
- extra live action types;
- live outcomes for live actions;
- HITL action coverage;
- evidence-reference coverage.

Synthetic parity result:

```json
{
  "ok": true,
  "missing_core_action_types": [],
  "missing_live_outcomes": [],
  "extra_live_action_types": [],
  "hitl_coverage_ok": true,
  "evidence_ref_coverage_ok": true
}
```

Real live parity against a fresh human-operated restart-resume run is not proven in this phase because the live harness was intentionally not run.

## Tests Run and Results

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe -m py_compile ...` for touched Python files | Passed |
| `.\.venv\Scripts\python.exe -m pytest tests\unit\learning\test_action_outcome_ledger.py tests\unit\scripts\test_verify_live_shadow_ledger.py tests\unit\scripts\test_compare_phase73_offline_vs_live_ledger.py -q` | Passed, `14` tests |
| `.\.venv\Scripts\python.exe -m pytest tests\unit\api\test_tasks_mcp_bootstrap.py tests\unit\api\test_task_runtime.py tests\unit\core\test_hand_executor.py tests\unit\core\hand\test_hand_executor_producer_instrumentation_phase56.py -q` | Passed, `22` tests |
| `.\.venv\Scripts\python.exe scripts\demo\verify_live_shadow_ledger.py output\phase73\live_shadow_ledger_synthetic_73_2 --repo-root . --expected-task-id phase73-2-synthetic` | Passed, `ok=true`; warnings only for action types that do not naturally carry evidence refs |
| `.\.venv\Scripts\python.exe scripts\demo\compare_phase73_offline_vs_live_ledger.py output\phase73\offline_shadow_ledger_synthetic_73_2 output\phase73\live_shadow_ledger_synthetic_73_2` | Passed, `ok=true` |
| `.\.venv\Scripts\python.exe -m ruff check src\aria\core\learning\action_outcome_ledger.py scripts\demo\verify_live_shadow_ledger.py scripts\demo\compare_phase73_offline_vs_live_ledger.py tests\unit\learning\test_action_outcome_ledger.py tests\unit\scripts\test_verify_live_shadow_ledger.py tests\unit\scripts\test_compare_phase73_offline_vs_live_ledger.py` | Passed |
| `.\.venv\Scripts\python.exe -m ruff check --select I src\aria\api\routes\tasks.py src\aria\core\hand\executor.py` | Passed |
| Broad `ruff check` over `src\aria\api\routes\tasks.py` and `src\aria\core\hand\executor.py` | Failed due existing legacy lint backlog unrelated to Phase 73.2 import/order changes. |
| `git diff --check -- ...` for scoped touched code | Passed with line-ending warnings only for existing LF/CRLF normalization. |

## Behavior Unchanged Guarantees

- No autonomous self-improvement was enabled.
- No QLoRA path was enabled.
- No runtime policy mutation was added.
- No HITL approval path was automated or bypassed.
- No hidden approval field is emitted as true.
- No browser action is initiated by the ledger writer.
- No API return contract is changed by ledger write success or failure.
- Ledger write exceptions are contained and logged as warnings.
- Existing Hand execution result is emitted after execution and producer instrumentation; it is not modified by the ledger hook.
- The writer only appends local JSON/JSONL audit artifacts under task-scoped output directories.

## What Is Now Proven

- A reusable append-only action/outcome ledger writer exists.
- API task submission, resume, HITL response, terminal result verification, and Hand execution have live shadow emission hooks.
- Live shadow summaries honestly declare advisory-only, no QLoRA, no self-improvement, no runtime policy mutation, and no behavior change.
- The live verifier catches missing outcomes, malformed schemas, unsafe learning claims, hidden approvals, missing HITL request ids, and manifest hash mismatches.
- Synthetic live and offline traces have parity for the core Phase 73 action set.
- Focused API/Hand tests still pass with the emission hooks installed.

## What Is Still Not Proven

- A fresh human-operated restart-resume run has not emitted and verified a live Phase 73.2 ledger.
- Pre-restart versus post-resume HITL sequencing is not proven by a real run in this phase.
- BrowserAdapter extraction on `https://www.python.org/downloads/` was not executed in this phase.
- Full deterministic replay and simulation remain unimplemented.
- Memory writes, embeddings, policy refinement, and adaptive strategy selection remain absent or advisory-only.
- Broad ruff cleanup of legacy runtime files remains unresolved.

## Risks / Limitations

- Runtime shadow output is best-effort; if local artifact writing fails, runtime behavior continues and the verifier must catch missing or incomplete traces afterward.
- Existing test suites generated additional task-scoped learning traces under `output/tasks/`; these are test artifacts, not live demo proof.
- `browser_extract` and `evidence_hash_verification` are intentionally strict about evidence refs; a live run without evidence linkage will fail verification.
- The parity comparator checks action/outcome coverage and evidence coverage, not exact timestamp equality.

## Next Safe Step

Run a controlled human-operated restart-resume regression with Phase 73.2 shadow ledger enabled, then verify:

```powershell
$env:PYTHONPATH="D:\Projects\ARIA\src;D:\Projects\ARIA"
.\.venv\Scripts\python.exe scripts\demo\verify_live_shadow_ledger.py output\tasks\<task_id>\learning_trace --repo-root . --expected-task-id <task_id>
.\.venv\Scripts\python.exe scripts\demo\compare_phase73_offline_vs_live_ledger.py output\phase73\learning_trace_from_phase72_20260606_032046 output\tasks\<task_id>\learning_trace
```

