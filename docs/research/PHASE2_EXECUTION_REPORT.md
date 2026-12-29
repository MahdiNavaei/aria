# Phase 2 Execution Report

## Executed production path

`research.ist2026.phase2_runtime` exercised the real `HandExecutor` path with a custom `WorkspaceFileAdapter`, which is registered as an ARIA Hand adapter for `fs.write`. Each case used a fresh temporary workspace and the existing policy wall, sandbox evaluator, safety gate, permission preflight, trust gate, idempotency interface, Hand execution, and result/evidence construction paths. The adapter rejects paths outside its temporary root.

Three cases were run three times (9 runs total). In each repeat, an approved ordinary write and an approved protected write completed and their filesystem contents were checked. The protected write without approval was blocked before file creation. Results are stored in `research/ist2026/artifacts/raw/phase2_hand_runtime.jsonl`; each record has a canonical `raw_hash` computed without the hash field.

| Case | Runs | Completion | Filesystem result |
|---|---:|---:|---|
| allowed-approved | 3 | 3/3 | file created with expected content |
| protected-pending | 3 | 0/3 | no file created; HITL request emitted |
| protected-approved | 3 | 3/3 | file created with expected content |

The approver label is `research_ground_truth_approver`; this is deterministic scripted authorization, not a human-subject experiment.

## Finding fixed during execution

The first probe exposed a post-execution policy defect: a relative adapter output path was checked relative to the repository rather than the call workspace, so a permitted write could occur and then be reported blocked. `HandExecutor._apply_runtime_guards` now normalizes relative output paths against `metadata.workspace_root` before policy evaluation. The successful rerun above validates the corrected path.

## Not complete

This is not the full Phase 2 protocol. No production Git capability adapter, local BrowserAdapter fixture run, Brain-generated production proposal, trust-sensitive distinction, replay fault benchmark, mediation inventory, or performance decomposition was executed. Therefore no new manuscript-ready comparative safety claim is made from this evidence.
