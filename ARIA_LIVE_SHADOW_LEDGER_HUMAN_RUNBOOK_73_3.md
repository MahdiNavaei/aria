# ARIA Phase 73.3 - Human-Operated Restart-Resume With Live Shadow Ledger Runbook

Verdict target before human run: `PHASE73_LIVE_SHADOW_HUMAN_RUN_READY`

Verdict target after verified human artifacts: `PHASE73_LIVE_SHADOW_LEDGER_PROVEN`

## Scope

This runbook prepares a real human-operated restart-resume regression that proves Phase 73.2 live shadow ledger emission.

This runbook does not authorize Codex to run the live harness or approve HITL. A real human operator must run the wrapper and type the approval only when the exact post-resume HITL condition is satisfied.

## Controlled Contract

| Field | Value |
| --- | --- |
| Domain | `Generic` |
| Target URL | `https://www.python.org/downloads/` |
| Action type | Read-only extraction only |
| Allowed browser action | Navigation/extraction required by the existing read-only harness |
| HITL approval | Manual post-resume HITL only |
| Runtime policy mutation | Forbidden |
| QLoRA | Forbidden |
| Autonomous self-improvement | Forbidden |
| Submit/apply/login/payment/form fill | Forbidden |
| Hidden approval or NonInteractive mode | Forbidden |

## Shadow Ledger Enablement

Phase 73.2 live shadow ledger emission is enabled by default.

The only disable flag found is:

```powershell
ARIA_PHASE73_SHADOW_LEDGER_DISABLED
```

If this variable is set to `1`, `true`, or `yes`, shadow ledger writes are disabled. For this proof, do not set it. Before running, remove it explicitly:

```powershell
Remove-Item Env:ARIA_PHASE73_SHADOW_LEDGER_DISABLED -ErrorAction SilentlyContinue
```

Expected live shadow ledger path after the human run:

```text
output/tasks/<task_id>/learning_trace/
```

Expected files:

```text
action_ledger.jsonl
outcome_ledger.jsonl
summary.json
manifest.json
```

## Pre-Run Requirements

Run these from the repository root:

```powershell
Set-Location D:\Projects\ARIA
Remove-Item Env:ARIA_PHASE73_SHADOW_LEDGER_DISABLED -ErrorAction SilentlyContinue
Remove-Item Env:NODE_TLS_REJECT_UNAUTHORIZED -ErrorAction SilentlyContinue
$env:PYTHONPATH = "D:\Projects\ARIA\src;D:\Projects\ARIA"
```

Confirm the human wrapper dry-run succeeds before the live run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\demo\start_restart_resume_human_operator.ps1 -RepoRoot "D:\Projects\ARIA" -DryRun
```

The live run requires:

- backend reachable at `http://127.0.0.1:8000`;
- frontend reachable at `http://127.0.0.1:5173`;
- Docker/Redis/Qdrant available as required by the existing preflight;
- interactive terminal with a human operator;
- no `-NonInteractive`;
- no `-DryRun` for the live proof command.

## Exact Human Run Command

The human operator runs this command in an interactive PowerShell terminal:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\demo\start_restart_resume_human_operator.ps1 -RepoRoot "D:\Projects\ARIA" -BackendUrl "http://127.0.0.1:8000" -FrontendUrl "http://127.0.0.1:5173"
```

Do not add:

```powershell
-NonInteractive
-DryRun
```

The wrapper refuses `-NonInteractive` before starting the harness.

## HITL Approval Rule

The harness intentionally records a pre-restart pending HITL request and does not approve it. The human must not approve the pre-restart request manually.

After restart and `/resume`, the harness waits for a post-resume HITL request and prompts:

```text
Manual HITL approval required for Phase 72.
Task: <task_id>
Request: <request_id>
Type exactly: APPROVE <request_id>
Approval:
```

Approve only if all of the following are true:

- the prompt is the post-resume prompt from the wrapper;
- the request id matches the prompt;
- the request is for the controlled read-only `web.navigate` flow;
- the target URL is exactly `https://www.python.org/downloads/`;
- the domain remains `Generic`;
- the request does not mention click, fill, submit, login, apply, payment, QLoRA, self-improvement, policy mutation, bypass, or hidden approval.

Type exactly:

```text
APPROVE <request_id>
```

If any condition is not true, press Enter with any non-matching text or terminate the run. The harness fails closed when the exact approval text is not provided.

## Expected Human-Run Output

At completion, the wrapper prints:

```text
Phase 72 restart-resume regression passed.
Run root: output\phase72\restart_resume_regression_<timestamp>
Task ID: <task_id>
Evidence manifest: <manifest_path>
```

Record and preserve:

- `Task ID`;
- `Run root`;
- `Evidence manifest`;
- terminal transcript showing the manual `APPROVE <request_id>` prompt and operator response;
- the live shadow ledger directory:
  - `output/tasks/<task_id>/learning_trace/`;
- the Phase 72 run directory:
  - `output/phase72/restart_resume_regression_<timestamp>/`;
- backend/frontend screenshots if captured by the operator;
- any verifier output JSON or console output.

## Post-Run Verification

After the human run completes, verify the live shadow ledger:

```powershell
.\scripts\demo\verify_phase73_live_shadow_after_human_run.ps1 -TaskId "<task_id>" -RepoRoot "D:\Projects\ARIA"
```

Equivalent direct commands:

```powershell
$env:PYTHONPATH = "D:\Projects\ARIA\src;D:\Projects\ARIA"
.\.venv\Scripts\python.exe scripts\demo\verify_live_shadow_ledger.py output\tasks\<task_id>\learning_trace --repo-root . --expected-task-id <task_id>
.\.venv\Scripts\python.exe scripts\demo\compare_phase73_offline_vs_live_ledger.py output\phase73\learning_trace_from_phase72_20260606_032046 output\tasks\<task_id>\learning_trace
```

The proof is valid only if both commands exit `0`.

## Required Artifact Bundle To Send Back

The human operator should report back:

```text
Task ID:
Run root:
Evidence manifest:
Live shadow ledger path:
Verifier result:
Parity comparator result:
Any warnings:
Any failures:
```

Preserve these files:

```text
output/tasks/<task_id>/learning_trace/action_ledger.jsonl
output/tasks/<task_id>/learning_trace/outcome_ledger.jsonl
output/tasks/<task_id>/learning_trace/summary.json
output/tasks/<task_id>/learning_trace/manifest.json
output/phase72/restart_resume_regression_<timestamp>/summary.json
output/phase72/restart_resume_regression_<timestamp>/timeline.json
output/phase72/restart_resume_regression_<timestamp>/task_final_state.json
output/phase72/restart_resume_regression_<timestamp>/task_history.json
output/phase72/restart_resume_regression_<timestamp>/dashboard_metrics.json
output/phase72/restart_resume_regression_<timestamp>/phase72_validation.json
```

## Failure Rules

Do not claim `PHASE73_LIVE_SHADOW_LEDGER_PROVEN` if:

- the wrapper was run with `-DryRun`;
- the wrapper was run with `-NonInteractive`;
- the human did not type the exact post-resume approval;
- the task id is missing;
- `output/tasks/<task_id>/learning_trace/` is missing;
- either verifier command fails;
- the ledger summary claims QLoRA, self-improvement, runtime policy mutation, runtime behavior change, hidden approval, auto approval, or automation approval;
- the run includes click, fill, submit, login, apply, payment, or bypass behavior;
- evidence hashes do not validate.

If any failure occurs, report `NO_GO_<reason>` and preserve all artifacts.

