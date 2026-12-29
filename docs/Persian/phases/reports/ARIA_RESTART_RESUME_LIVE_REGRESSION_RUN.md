# ARIA Phase 72.1 - Live Restart-Resume Regression Run

Timestamp: `2026-06-06T00:42:40.4559887+03:30`

## 1. Executive Verdict

`NO-GO_LIVE_REGRESSION`

The existing Phase 72 harness was executed against live Redis/backend state and
reached the post-resume HITL gate, but the run cannot be marked passed because
manual approval was not performed. The shell available to Codex is
non-interactive; running the harness with `-NonInteractive` preserved the safety
contract by failing closed instead of auto-approving HITL.

This is not a product-code failure. It is an incomplete live proof caused by the
absence of an interactive human approval channel in this execution environment.

## 2. Fresh Live Run Summary

| Item | Value |
| --- | --- |
| Run/task ID | `ea3104cc-9f14-4b04-8919-db41bb7e3227` |
| Target URL | `https://www.python.org/downloads/` |
| Domain | `generic` |
| Final observed status | `running` |
| Restart state | `restart_resume_in_progress=true` |
| Resume requested at | `2026-06-06T00:39:40.37826+03:30` |
| Pre-restart HITL request | `risk_ea3104cc-9f14-4b04-8919-db41bb7e3227_web.navigate` |
| Post-resume HITL request | `risk_ea3104cc-9f14-4b04-8919-db41bb7e3227_web.navigate` |
| HITL capability | `web.navigate` |
| HITL URL | `https://www.python.org/downloads/` |
| Manual approval | Not performed; harness failed closed with `-NonInteractive` |
| Structured fields | Not produced because extraction did not run past HITL |
| Evidence manifest path | None for this run |
| Script artifact directory | `output/phase72/restart_resume_regression_14050316_003900/` |

Task detail API result:

- `output/phase72/restart_resume_regression_14050316_003900/task_state_after_noninteractive_failure.json`

Task history API result:

- `output/phase72/restart_resume_regression_14050316_003900/task_history_after_noninteractive_failure.json`

Metrics API result:

- `output/phase72/restart_resume_regression_14050316_003900/dashboard_metrics_after_noninteractive_failure.json`

## 3. Restart-Resume Timeline

Observed sequence:

```text
submit -> pre-restart HITL -> Redis/backend restart -> resume -> post-resume HITL -> fail-closed at manual approval gate
```

| Step | Evidence |
| --- | --- |
| Backend started for run | `output/phase72/backend_phase72_1_pid.txt`, `output/phase72/backend_phase72_1_stdout.log` |
| Preflight after backend start | `11 PASS, 1 WARN, 0 FAIL`; frontend remained unreachable |
| Task submitted | `output/phase72/restart_resume_regression_14050316_003900/task_created.json` |
| Pre-restart HITL observed | `output/phase72/restart_resume_regression_14050316_003900/hitl_pending_before_restart.json` |
| Redis restarted | `output/phase72/restart_resume_regression_14050316_003900/redis_ping_after_restart.log` -> `PONG` |
| Backend restarted | `output/phase72/restart_resume_regression_14050316_003900/backend_stdout.log` |
| Resume called | `output/phase72/restart_resume_regression_14050316_003900/resume_response.json` -> `resume_started` |
| Post-resume HITL observed | `output/phase72/restart_resume_regression_14050316_003900/hitl_pending_after_resume.json` |
| Harness failed closed | `-NonInteractive` prevented hidden/automatic approval |

## 4. HITL Ordering Proof

Pre-restart HITL:

- Request ID: `risk_ea3104cc-9f14-4b04-8919-db41bb7e3227_web.navigate`
- Created at: `2026-06-06T00:39:23.215666+03:30`
- Capability: `web.navigate`
- URL: `https://www.python.org/downloads/`

Resume:

- `/api/tasks/ea3104cc-9f14-4b04-8919-db41bb7e3227/resume`
- Response: `{"status":"resume_started"}`
- Backend task state: `restart_resume_requested_at=2026-06-06T00:39:40.37826+03:30`

Post-resume HITL:

- Request ID: `risk_ea3104cc-9f14-4b04-8919-db41bb7e3227_web.navigate`
- Created at: `2026-06-06T00:39:41.807435+03:30`
- Capability: `web.navigate`
- URL: `https://www.python.org/downloads/`

Ordering was correct up to the approval gate. Approval was not performed, so the
acceptance criterion for manual post-resume HITL approval was not met.

## 5. Evidence Verification

No evidence bundle was generated for run
`ea3104cc-9f14-4b04-8919-db41bb7e3227` because BrowserAdapter/HandExecutor
execution did not proceed past HITL approval.

Evidence acceptance status:

| Check | Result |
| --- | --- |
| Manifest exists | Not applicable; no post-HITL extraction occurred |
| Listed files exist | Not applicable |
| Hashes match | Not applicable |
| Missing files | Not applicable |
| Hash mismatches | Not applicable |

This fails the Phase 72.1 pass criteria.

## 6. Task History / Metrics Proof

Task detail API:

- File: `output/phase72/restart_resume_regression_14050316_003900/task_state_after_noninteractive_failure.json`
- Observed status: `running`
- Observed restart flag: `restart_resume_in_progress=true`

Task history API:

- File: `output/phase72/restart_resume_regression_14050316_003900/task_history_after_noninteractive_failure.json`
- The fresh run appears as the newest task with `status=running`.

Metrics API:

- File: `output/phase72/restart_resume_regression_14050316_003900/dashboard_metrics_after_noninteractive_failure.json`
- Observed metrics:
  - `tasks_today`: `6`
  - `success_rate`: `57.1`
  - `hitl_rate`: `42.9`
  - `jobs_applied`: `0`

History/metrics were observable, but completion/evidence metrics for this fresh
run were not available because manual HITL approval did not occur.

## 7. Safety Scan

Safety scan file:

- `output/phase72/restart_resume_regression_14050316_003900/forbidden_signature_scan_after_noninteractive_failure.json`

Result:

```json
{
  "ok": true,
  "findings": [],
  "scanned_root": "output\\phase72\\restart_resume_regression_14050316_003900"
}
```

Critical forbidden signatures found: `0`.

The acceptance checks for `auto_approve=False`, `automation_mode=False`, and
`recent_human_approval=True` could not be satisfied for this run because no
post-HITL browser execution occurred.

## 8. Commands and Results

Preflight before service start:

```powershell
Remove-Item Env:NODE_TLS_REJECT_UNAUTHORIZED -ErrorAction SilentlyContinue
$env:PYTHONPATH='d:\Projects\ARIA\src'
.\scripts\demo\run_controlled_live_demo_preflight.ps1
```

Result: `10 PASS, 2 WARN, 0 FAIL`; backend and frontend were not reachable.

Backend/frontend start commands:

```powershell
$env:PYTHONPATH='d:\Projects\ARIA\src'
Start-Process -FilePath '.\.venv\Scripts\python.exe' -ArgumentList @('-m','uvicorn','aria.api.main:app','--host','127.0.0.1','--port','8000') -WorkingDirectory 'd:\Projects\ARIA' -RedirectStandardOutput output\phase72\backend_phase72_1_stdout.log -RedirectStandardError output\phase72\backend_phase72_1_stderr.log -WindowStyle Hidden -PassThru
Start-Process -FilePath 'npm.cmd' -ArgumentList @('run','dev','--','--host','127.0.0.1','--port','5173') -WorkingDirectory 'd:\Projects\ARIA\frontend' -RedirectStandardOutput output\phase72\frontend_phase72_1_stdout.log -RedirectStandardError output\phase72\frontend_phase72_1_stderr.log -WindowStyle Hidden -PassThru
```

Backend health result: `{"status":"ok"}`.

Frontend result: HTTP `503 Service Unavailable`.

Preflight after backend start:

```powershell
Remove-Item Env:NODE_TLS_REJECT_UNAUTHORIZED -ErrorAction SilentlyContinue
$env:PYTHONPATH='d:\Projects\ARIA\src'
.\scripts\demo\run_controlled_live_demo_preflight.ps1
```

Result: `11 PASS, 1 WARN, 0 FAIL`; frontend remained unreachable.

Focused Phase 72 test:

```powershell
$env:PYTHONPATH='d:\Projects\ARIA\src'
.\.venv\Scripts\python.exe -m pytest tests\integration\test_phase72_restart_resume_regression.py -q
```

Result: `5 passed`.

Adjacent validation slice:

```powershell
$env:PYTHONPATH='d:\Projects\ARIA\src'
.\.venv\Scripts\python.exe -m pytest tests\unit\api\test_tasks_mcp_bootstrap.py tests\unit\core\artifacts\test_evidence_bundle.py tests\integration\test_api.py::test_metrics_uses_task_history_as_dashboard_authority tests\integration\test_api.py::test_recent_tasks_falls_back_to_task_history tests\integration\test_phase72_restart_resume_regression.py -q
```

Result: `13 passed`.

Live harness attempt:

```powershell
Remove-Item Env:NODE_TLS_REJECT_UNAUTHORIZED -ErrorAction SilentlyContinue
$env:PYTHONPATH='d:\Projects\ARIA\src'
.\scripts\demo\run_restart_resume_regression.ps1 -NonInteractive
```

Result: non-zero exit after reaching post-resume HITL; fail-closed due
`-NonInteractive`.

## 9. Artifacts

Script artifact directory:

- `output/phase72/restart_resume_regression_14050316_003900/`

Key artifacts:

- `commands_run.txt`
- `controlled_goal.txt`
- `task_created.json`
- `hitl_pending_before_restart.json`
- `redis_ping_after_restart.log`
- `backend_stdout.log`
- `backend_stderr.log`
- `resume_response.json`
- `hitl_pending_after_resume.json`
- `hitl_latest_after_noninteractive_failure.json`
- `task_state_after_noninteractive_failure.json`
- `task_history_after_noninteractive_failure.json`
- `dashboard_metrics_after_noninteractive_failure.json`
- `backend_log_relevant_scan.json`
- `forbidden_signature_scan_after_noninteractive_failure.json`

Optional UI screenshots: not captured. Frontend was returning HTTP `503`.

## 10. Warnings and Risks

### Acceptable For This Regression Attempt

- The harness failed closed instead of auto-approving HITL.
- Backend/API state proved the run reached post-resume HITL.
- Frontend was not required for the minimum backend/API/evidence regression path,
  but no evidence was produced because approval did not occur.

### Must Fix Before Private Demo Release Tag

- Run the harness from an interactive terminal with a human operator present.
- Ensure frontend dev server returns HTTP `200` if UI confirmation screenshots are desired.

### Must Fix Before Public Beta

- Provide a human-operator approval channel that is auditable and compatible with
  non-interactive CI/CD evidence capture without becoming auto-approval.
- Ensure the runbook writes timeline artifacts incrementally before fail-closed exits.

### Must Fix Before Broad ARIA Vision

- Formalize manual approval provenance in backend state with timestamped
  `approved_by`, `approval_channel`, and `approved_after_resume=true` metadata.
- Make restart-resume proof replayable without relying on ephemeral terminal prompts.

## 11. Next Recommendation

`Repeat Live Restart-Resume Regression`

Run the existing script from an interactive terminal:

```powershell
Remove-Item Env:NODE_TLS_REJECT_UNAUTHORIZED -ErrorAction SilentlyContinue
$env:PYTHONPATH='d:\Projects\ARIA\src'
.\scripts\demo\run_controlled_live_demo_preflight.ps1
.\scripts\demo\run_restart_resume_regression.ps1
```

When prompted, approve only the post-resume `web.navigate` request for
`https://www.python.org/downloads/` by typing the exact phrase displayed by the
script.
