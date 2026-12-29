# Operator Checklist

Use this checklist before, during, and after the Phase 72 restart-resume run.

## Before Running

- [ ] PowerShell terminal is interactive.
- [ ] Current directory is `D:\Projects\ARIA`.
- [ ] `PYTHONPATH` is set:

```powershell
$env:PYTHONPATH='d:\Projects\ARIA\src'
```

- [ ] `NODE_TLS_REJECT_UNAUTHORIZED` is not set to `0`:

```powershell
Remove-Item Env:NODE_TLS_REJECT_UNAUTHORIZED -ErrorAction SilentlyContinue
```

- [ ] Docker engine is running.
- [ ] Redis, Qdrant, and Redpanda are healthy or expected to be started/restarted by the run.
- [ ] Backend/frontend are either stopped or expected to be managed by the script.
- [ ] No unrelated destructive workflow is running.
- [ ] A human operator is present for HITL approval.
- [ ] The target URL is exactly `https://www.python.org/downloads/`.
- [ ] The domain is `Generic`.

## During HITL Approval

Before typing approval, verify:

- [ ] The prompt appeared after `/api/tasks/{task_id}/resume`.
- [ ] The task/run ID matches the current script output.
- [ ] Request capability is `web.navigate`.
- [ ] Target URL is exactly `https://www.python.org/downloads/`.
- [ ] The approval phrase exactly matches the script prompt:

```text
APPROVE <request_id>
```

- [ ] No approval is performed for clicks, fills, submits, login, job apply, or any other URL.

## After Running

- [ ] Copy the artifact directory path printed by the script.
- [ ] Confirm `summary.json` exists in the artifact directory.
- [ ] Confirm final status is `completed`.
- [ ] Confirm evidence manifest path exists.
- [ ] Confirm `phase72_validation.json` reports evidence and safety checks passed.
- [ ] Confirm no critical forbidden signatures.
- [ ] Preserve logs and JSON files.
- [ ] Send the artifact directory path, final run ID, and evidence manifest path back for verification.
