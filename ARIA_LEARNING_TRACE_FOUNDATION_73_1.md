# ARIA Phase 73.1 - Action/Outcome Ledger and Advisory Learning Trace Foundation

## Executive Verdict

`PHASE73_LEARNING_TRACE_FOUNDATION_READY`

Phase 73.1 creates a first-class, offline, evidence-linked learning trace from the locked Phase 72 restart-resume run. It does not enable autonomous self-improvement, QLoRA, hidden approvals, policy mutation, or runtime behavior changes. The output is an audit foundation: every reconstructed action has an outcome, every advisory learning candidate references source actions/outcomes and evidence, and a strict offline verifier checks the trace.

## Scope

- Source run: `output/phase72/restart_resume_regression_14050316_041020`
- Locked task id: `eb9cd3c8-ab49-4dfb-acbd-4172664196a5`
- Target URL: `https://www.python.org/downloads/`
- Generated trace: `output/phase73/learning_trace_from_phase72_20260606_032046`
- Runtime behavior: unchanged
- Learning mode: `advisory_only`

## Existing Adaptive Foundations Used

| Foundation | Existing Source | How Phase 73.1 Uses It |
|---|---|---|
| Task history | `src/aria/api/task_history.py` | Uses Phase 72 `task_history.json` as source evidence for persisted task state. |
| Task API/runtime routes | `src/aria/api/routes/tasks.py` | Confirms create, resume, HITL, and history endpoints that produced the Phase 72 artifacts. |
| Brain executor | `src/aria/core/brain/nodes/executor.py` | Confirms existing Brain-to-Hand execution, learning metadata, policy learning, and memory references are runtime-scoped and not modified in this phase. |
| Outcome tracking | `src/aria/core/outcomes/tracker.py` | Confirms separate outcome persistence exists, but Phase 73.1 creates a trace-specific outcome ledger instead of changing this store. |
| Restart-resume artifacts | `output/phase72/restart_resume_regression_14050316_041020` | Imports timeline, HITL state, resume response, task result, metrics, validation, and offline verifier output. |
| Evidence bundles | `src/aria/core/artifacts/evidence_bundle.py` | Links action/outcome/candidate records to the verified Phase 72 evidence manifest and result payload. |
| Offline verification | `scripts/demo/verify_restart_resume_artifacts.py` | Reuses the Phase 72 verified artifact set as source of truth. |
| Learning scaffolding | `src/aria/core/learning/` | Confirms learning engine, trace store, and guardrails exist; Phase 73.1 produces advisory candidates only and does not start/apply learning. |
| Memory scaffolding | `src/aria/core/memory/` | Confirms memory read/write tiers exist; Phase 73.1 recommends reviewed memory linkage but performs no memory write/read. |
| Replay scaffolding | `src/aria/replay/`, `src/aria/eval_harness/replay.py` | Adds a replay requirement candidate because Phase 72 is artifact-verified but not full trace replay-verified. |

## Files Changed

| Path | Change | Purpose |
|---|---|---|
| `scripts/demo/build_phase72_learning_trace.py` | Added | Offline importer from locked Phase 72 artifacts into Phase 73 action/outcome/candidate ledgers. |
| `scripts/demo/verify_learning_trace.py` | Added | Strict offline verifier for Phase 73 learning trace artifacts. |
| `tests/unit/scripts/test_build_phase72_learning_trace.py` | Added | Builder test using synthetic Phase 72 artifacts and end-to-end verifier check. |
| `tests/unit/scripts/test_verify_learning_trace.py` | Added | Verifier positive and negative tests. |
| `ARIA_LEARNING_TRACE_FOUNDATION_73_1.md` | Added | Phase report. |
| `Docs/AGENTS_LEDGER.md` | Modified | Checkpoint `[73.1]` appended. |

## Action Ledger Schema

Output file: `output/phase73/learning_trace_from_phase72_20260606_032046/action_ledger.jsonl`

Each record uses `schema_version=phase73.action_ledger.v1` and includes:

| Field | Purpose |
|---|---|
| `task_id` | Locked task id from Phase 72. |
| `run_id` / `execution_id` | Run/execution identifiers from evidence ref when available. |
| `step_id` / `action_id` | Step and stable action identity. |
| `timestamp` | Source timestamp from Phase 72 timeline when available. |
| `actor_component` | API, HITL gate, operator harness, Hand/BrowserAdapter, or verifier. |
| `capability` / `action_type` | Tool/capability and normalized action category. |
| `input_summary` / `normalized_parameters` | Bounded action input context. |
| `safety_policy_decision` | Allow, require-human, or human-approved decision context. |
| `hitl_required` / `hitl_request_id` | HITL linkage where applicable. |
| `evidence_refs` | Existing artifacts supporting the action. |
| `status` | `planned`, `blocked`, `approved`, `executed`, `failed`, or `skipped`. |
| `error_summary` / `correlation_id` | Error and stable correlation metadata. |

Generated action count: `10`

Covered action types:

- `task_submission`
- `pre_restart_hitl_request`
- `backend_redis_restart`
- `resume_api_call`
- `post_resume_hitl_request`
- `manual_hitl_approval`
- `browser_navigate`
- `browser_extract`
- `structured_result_verification`
- `evidence_hash_verification`

## Outcome Ledger Schema

Output file: `output/phase73/learning_trace_from_phase72_20260606_032046/outcome_ledger.jsonl`

Each record uses `schema_version=phase73.outcome_ledger.v1` and includes:

| Field | Purpose |
|---|---|
| `task_id` | Locked task id. |
| `action_id` / `step_id` | Links outcome to action ledger. |
| `outcome_id` / `timestamp` | Stable outcome identity and timestamp. |
| `success` / `status` | Boolean success and normalized result status. |
| `result_summary` | Bounded human-readable result. |
| `measurable_metrics` | Dashboard/task metrics when relevant. |
| `error_type` / `retry_count` | Failure and retry metadata. |
| `evidence_refs` / `verifier_refs` | Supporting artifacts and verifier outputs. |
| `human_feedback` | HITL action/status where applicable. |
| `learning_signal` | `positive`, `negative`, `neutral`, or `unknown`. |

Generated outcome count: `10`

Verifier result: every action has an outcome, including blocked HITL wait states.

## Learning Candidate Schema

Output file: `output/phase73/learning_trace_from_phase72_20260606_032046/learning_candidates.json`

Each record uses `schema_version=phase73.learning_candidate.v1` and includes:

| Field | Purpose |
|---|---|
| `candidate_id` / `candidate_type` | Stable proposal identity and class. |
| `source_task_id` | Locked task id. |
| `source_action_ids` / `source_outcome_ids` | Ledger linkage. |
| `observed_pattern` | What was learned from artifacts. |
| `proposed_change` | Proposed future improvement. |
| `expected_benefit` | Why the proposal matters. |
| `risk_level` | Proposal risk classification. |
| `requires_human_review` | Always `true`. |
| `apply_mode` | Always `advisory_only`. |
| `claims_runtime_mutation` | Always `false`. |
| `enables_qlora` | Always `false`. |
| `enables_self_improvement` | Always `false`. |
| `evidence_refs` | Existing artifact references. |
| `rejection_reason` | Initially empty for reviewer disposition. |

Generated candidate count: `4`

| Candidate Type | Purpose |
|---|---|
| `memory_write_recommendation` | Recommend reviewed task-tied memory/embedding capture before future reuse. |
| `replay_requirement` | Require a deterministic replay fixture/hash before promotion. |
| `hitl_audit_strengthening` | Recommend stronger operator/request-id evidence in HITL approval artifacts. |
| `missing_evidence_warning` | Recommend linking UI proof screenshots or hashes to a task evidence manifest. |

## Generated Trace Artifacts

| Artifact | Path | Notes |
|---|---|---|
| Action ledger | `output/phase73/learning_trace_from_phase72_20260606_032046/action_ledger.jsonl` | 10 records. |
| Outcome ledger | `output/phase73/learning_trace_from_phase72_20260606_032046/outcome_ledger.jsonl` | 10 records. |
| Learning candidates | `output/phase73/learning_trace_from_phase72_20260606_032046/learning_candidates.json` | 4 advisory candidates. |
| Summary | `output/phase73/learning_trace_from_phase72_20260606_032046/summary.json` | Declares advisory-only, no runtime mutation, no QLoRA, no self-improvement. |
| Manifest | `output/phase73/learning_trace_from_phase72_20260606_032046/manifest.json` | Hashes generated Phase 73 files. |

## Verifier Coverage

Verifier: `scripts/demo/verify_learning_trace.py`

The verifier checks:

- action ledger exists;
- outcome ledger exists;
- learning candidates exist;
- task id matches locked Phase 72 task;
- generated manifest hashes match;
- every action has an outcome;
- every executed or approved action has an outcome;
- every candidate references valid source actions and outcomes;
- every candidate is `advisory_only`;
- every candidate requires human review;
- no candidate claims runtime mutation;
- no candidate enables QLoRA or self-improvement;
- evidence refs exist;
- summary verdict is advisory/honest.

Generated trace verification result:

```json
{
  "ok": true,
  "task_id": "eb9cd3c8-ab49-4dfb-acbd-4172664196a5",
  "errors": [],
  "warnings": []
}
```

## Tests and Commands

Commands executed from `D:\Projects\ARIA`:

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'; .\.venv\Scripts\python.exe -m py_compile scripts\demo\build_phase72_learning_trace.py scripts\demo\verify_learning_trace.py tests\unit\scripts\test_build_phase72_learning_trace.py tests\unit\scripts\test_verify_learning_trace.py
```

Result: passed.

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'; .\.venv\Scripts\python.exe -m pytest tests\unit\scripts\test_build_phase72_learning_trace.py tests\unit\scripts\test_verify_learning_trace.py -q
```

Result: passed, `10` tests.

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'; .\.venv\Scripts\python.exe scripts\demo\build_phase72_learning_trace.py output\phase72\restart_resume_regression_14050316_041020 --repo-root . --output-dir output\phase73\learning_trace_from_phase72_20260606_032046
```

Result: passed, regenerated `output\phase73\learning_trace_from_phase72_20260606_032046`.

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'; .\.venv\Scripts\python.exe scripts\demo\verify_learning_trace.py output\phase73\learning_trace_from_phase72_20260606_032046 --repo-root .
```

Result: passed, `ok=true`.

Additional validation:

- `ruff check` for touched Python files: passed.
- `git diff --check`: passed.

## What Is Now Proven

- The locked Phase 72 run can be converted offline into a first-class action ledger.
- Every generated action has a corresponding outcome record.
- Advisory learning candidates can be generated from action/outcome evidence without applying changes.
- Candidate safety properties are verifier-covered:
  - human review required;
  - `advisory_only`;
  - no runtime mutation;
  - no QLoRA;
  - no self-improvement.
- Generated Phase 73 files are hash-manifested and verifier-checked.

## What Is Still Not Proven

- No live runtime produced these ledgers during execution; this phase imports artifacts after the fact.
- No memory write/read or embedding creation was executed for the locked Phase 72 task.
- No deterministic `ExecutionTrace` replay hash exists for the locked Phase 72 run.
- No runtime policy was refined or promoted.
- No autonomous learning loop is enabled.

## Safety and Governance Boundaries

- Runtime policy mutation remains blocked.
- QLoRA remains disabled.
- Self-improvement remains disabled.
- Candidates are proposal artifacts only.
- Human review is required for every candidate.
- No live browser, HITL, task creation, `/resume`, or `/hitl` action was performed in Phase 73.1.

## Recommended Next Step

Phase 73.2 should integrate action/outcome ledger writing into the live task runtime in shadow/audit mode only, then prove parity between runtime-emitted ledgers and this offline importer on a controlled read-only run.
