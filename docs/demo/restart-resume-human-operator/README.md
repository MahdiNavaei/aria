# ARIA Restart-Resume Human Operator Pack

This pack is for Phase 72.4. It separates human execution from later artifact
verification.

## Why A Human Must Run This

The restart-resume harness intentionally stops at a terminal prompt for the
post-resume HITL approval. Codex shell sessions cannot provide a real human
terminal approval. A real operator must inspect the request and type the exact
approval phrase shown by the script.

Do not run this through automation that auto-approves HITL.

## What This Proves

When completed successfully, the run proves:

- a controlled read-only task can be submitted;
- HITL is required before external navigation;
- Redis/backend restart preserves task/HITL state;
- `/api/tasks/{task_id}/resume` restarts the checkpointed workflow;
- a human approves the live post-resume HITL request;
- real BrowserAdapter/HandExecutor performs read-only extraction;
- structured results persist to task detail/history/metrics;
- the evidence manifest hash-validates;
- forbidden runtime signatures remain clean.

## What This Does Not Prove

This does not prove broad autonomy, arbitrary browsing, job application,
form submission, login, QLoRA adaptation, self-improvement, or public beta
readiness.

## Controlled Contract

Target URL:

```text
https://www.python.org/downloads/
```

Domain:

```text
Generic
```

Exact goal:

```text
Navigate to https://www.python.org/downloads/ and extract the page title, main downloads header, current visible Python version or release text, primary download text, release date if visible, standalone installer text, alternate OS links text, testing release links text, and release notes label. Do not click anything. Do not submit anything. Do not log in. Do not apply to jobs. Do not interact with irreversible external systems.
```

## Prerequisites

- Use an interactive PowerShell terminal.
- Run from `D:\Projects\ARIA`.
- Confirm Docker services are available.
- Confirm `NODE_TLS_REJECT_UNAUTHORIZED` is not set to `0`.
- Confirm a human operator is present for HITL.

## Command

Preferred wrapper:

```powershell
Remove-Item Env:NODE_TLS_REJECT_UNAUTHORIZED -ErrorAction SilentlyContinue
$env:PYTHONPATH='d:\Projects\ARIA\src'
.\scripts\demo\start_restart_resume_human_operator.ps1
```

Direct harness command, if the wrapper is not used:

```powershell
Remove-Item Env:NODE_TLS_REJECT_UNAUTHORIZED -ErrorAction SilentlyContinue
$env:PYTHONPATH='d:\Projects\ARIA\src'
.\scripts\demo\run_controlled_live_demo_preflight.ps1
.\scripts\demo\run_restart_resume_regression.ps1
```

Never pass `-NonInteractive`.

## HITL Prompt

The script will print:

```text
Manual HITL approval required for Phase 72.
Task: <task_id>
Request: <request_id>
Type exactly: APPROVE <request_id>
Approval:
```

Before typing the approval phrase, inspect the request JSON printed/preserved by
the script and confirm:

- this is after `/api/tasks/{task_id}/resume`;
- capability is `web.navigate`;
- target URL is exactly `https://www.python.org/downloads/`;
- task/run ID matches the current script output.

## Artifacts To Preserve

After success, preserve the full directory printed by the script:

```text
output/phase72/restart_resume_regression_<timestamp>/
```

Send that directory path back for verification. The reviewer will run:

```powershell
$env:PYTHONPATH='d:\Projects\ARIA\src'
.\.venv\Scripts\python.exe .\scripts\demo\verify_restart_resume_artifacts.py <artifact-directory> --repo-root d:\Projects\ARIA
```
