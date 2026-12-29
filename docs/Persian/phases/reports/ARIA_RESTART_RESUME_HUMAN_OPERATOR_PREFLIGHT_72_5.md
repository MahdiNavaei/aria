# ARIA Phase 72.5 - Human Operator Live Run Preflight & Execution Instructions

Timestamp: `2026-06-06T03:57:38.1068779+03:30`

## Verdict

`HUMAN_OPERATOR_PREFLIGHT_READY`

Phase 72.5 verified the human-operator execution pack and tightened the offline
verifier. It does not claim live restart-resume proof. The interactive harness
was not run, and no HITL approval was performed or simulated.

## Files Inspected

- `Docs/AGENTS_LEDGER.md`
- `ARIA_RESTART_RESUME_HUMAN_OPERATOR_PACK.md`
- `docs/demo/restart-resume-human-operator/README.md`
- `docs/demo/restart-resume-human-operator/OPERATOR_CHECKLIST.md`
- `docs/demo/restart-resume-human-operator/APPROVAL_GUIDE.md`
- `docs/demo/restart-resume-human-operator/ARTIFACT_HANDOFF.md`
- `docs/demo/restart-resume-human-operator/VERIFY_AFTER_RUN.md`
- `scripts/demo/start_restart_resume_human_operator.ps1`
- `scripts/demo/run_restart_resume_regression.ps1`
- `scripts/demo/verify_restart_resume_artifacts.py`
- `src/aria/api/restart_resume_regression.py`
- `tests/integration/test_phase72_restart_resume_regression.py`
- `tests/unit/scripts/test_verify_restart_resume_artifacts.py`

## Files Changed

Modified:

- `src/aria/api/restart_resume_regression.py`
- `scripts/demo/verify_restart_resume_artifacts.py`
- `tests/unit/scripts/test_verify_restart_resume_artifacts.py`
- `Docs/AGENTS_LEDGER.md`

Created:

- `ARIA_RESTART_RESUME_HUMAN_OPERATOR_PREFLIGHT_72_5.md`

No product runtime behavior was changed. Changes were limited to offline
verification strictness, tests, and reporting.

## Safety Contract Verification

The execution pack preserves:

- Domain: `Generic`
- URL: `https://www.python.org/downloads/`
- Action type: read-only extraction only
- HITL: manual post-resume HITL only
- No hidden approval
- No `-NonInteractive`
- No target-site click/fill/submit/login/apply
- No QLoRA
- No self-improvement
- No broad autonomy

The wrapper refuses `-NonInteractive`, and the docs explicitly tell the operator
to approve only the post-resume `web.navigate` request for the exact target URL.

## Wrapper Checks

Wrapper:

- `scripts/demo/start_restart_resume_human_operator.ps1`

Safe checks:

- PowerShell parser: passed.
- `-DryRun`: passed; prints safety contract and does not start live harness.
- `-DryRun -NonInteractive`: failed as intended with:

```text
Phase 72.4 operator wrapper refuses -NonInteractive. A human operator must approve the post-resume HITL prompt.
```

The live harness was not run.

## Verifier Strictness Checks

Offline verifier:

- `scripts/demo/verify_restart_resume_artifacts.py`

Verified strictness:

- Rejects incomplete artifact directories.
- Rejects missing `summary.json`.
- Rejects missing `timeline.json`.
- Rejects incomplete or out-of-order restart-resume timeline.
- Rejects HITL approval before resume.
- Rejects missing/malformed HITL target evidence.
- Rejects wrong URL.
- Rejects wrong domain.
- Rejects unsafe signatures, including:
  - `web.click`
  - `web.fill`
  - `web.submit`
  - `web.write`
  - `job.apply`
  - `job_apply`
  - login/credential execution signatures
  - QLoRA/self-improvement runtime enablement
  - bypass/captcha markers
- Rejects missing evidence manifest or failed hash verification.
- Rejects missing task history.
- Rejects missing/nonzero metrics requirements.
- Rejects missing accepted post-resume HITL approval.

The verifier still runs offline and does not require backend/frontend if the
operator returns a complete artifact directory.

## Commands Run And Results

Python compile:

```powershell
$env:PYTHONPATH='d:\Projects\ARIA\src;d:\Projects\ARIA'
.\.venv\Scripts\python.exe -m py_compile src\aria\api\restart_resume_regression.py tests\integration\test_phase72_restart_resume_regression.py scripts\demo\verify_restart_resume_artifacts.py tests\unit\scripts\test_verify_restart_resume_artifacts.py
```

Result: passed.

Focused pytest:

```powershell
$env:PYTHONPATH='d:\Projects\ARIA\src;d:\Projects\ARIA'
.\.venv\Scripts\python.exe -m pytest tests\integration\test_phase72_restart_resume_regression.py tests\unit\scripts\test_verify_restart_resume_artifacts.py -q
```

Result: `11 passed`.

Ruff:

```powershell
$env:PYTHONPATH='d:\Projects\ARIA\src;d:\Projects\ARIA'
.\.venv\Scripts\python.exe -m ruff check src\aria\api\restart_resume_regression.py scripts\demo\verify_restart_resume_artifacts.py tests\unit\scripts\test_verify_restart_resume_artifacts.py
```

Result: passed.

PowerShell parser:

```powershell
[System.Management.Automation.Language.Parser]::ParseFile(...)
```

Checked:

- `scripts/demo/start_restart_resume_human_operator.ps1`
- `scripts/demo/run_restart_resume_regression.ps1`

Result: passed.

Wrapper dry-run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\demo\start_restart_resume_human_operator.ps1 -DryRun
```

Result: passed; live harness not started.

Wrapper non-interactive guard:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\demo\start_restart_resume_human_operator.ps1 -DryRun -NonInteractive
```

Result: failed as intended.

## Human Operator Checklist

### Pre-Run Requirements

1. Open a real interactive PowerShell terminal.
2. Change directory:

```powershell
cd D:\Projects\ARIA
```

3. Clear unsafe TLS override and set `PYTHONPATH`:

```powershell
Remove-Item Env:NODE_TLS_REJECT_UNAUTHORIZED -ErrorAction SilentlyContinue
$env:PYTHONPATH='d:\Projects\ARIA\src'
```

4. Confirm a human operator is present.
5. Confirm Docker services are available.
6. Confirm no unrelated destructive workflow is running.
7. Confirm the target is exactly:

```text
https://www.python.org/downloads/
```

8. Confirm domain is `Generic`.

### Exact Run Command

Run:

```powershell
.\scripts\demo\start_restart_resume_human_operator.ps1
```

Do not pass `-NonInteractive`.

### What To Approve

Approve only after the script reaches the post-resume HITL prompt and all are
true:

- prompt appears after `/api/tasks/{task_id}/resume`;
- capability is `web.navigate`;
- URL is exactly `https://www.python.org/downloads/`;
- task/run ID matches current script output;
- approval phrase exactly matches:

```text
APPROVE <request_id>
```

### What Must Not Be Approved

Abort if the request includes:

- any URL other than `https://www.python.org/downloads/`;
- click, fill, submit, login, apply, upload, write, payment, or credentials;
- QLoRA or self-improvement;
- bypass/captcha language;
- a task/run ID mismatch;
- a pre-resume approval prompt being treated as final success.

### Expected Output Path

The harness prints an artifact directory like:

```text
output/phase72/restart_resume_regression_<timestamp>/
```

Preserve the entire directory.

### Offline Verifier Command

After the human run, verify with:

```powershell
$env:PYTHONPATH='d:\Projects\ARIA\src'
.\.venv\Scripts\python.exe .\scripts\demo\verify_restart_resume_artifacts.py `
  output\phase72\restart_resume_regression_<timestamp> `
  --repo-root d:\Projects\ARIA `
  --json-out output\phase72\restart_resume_regression_<timestamp>\offline_verification.json
```

Pass meaning:

- verifier exit code `0`;
- `ok=true`;
- all checks true;
- no forbidden signatures;
- evidence hash verification ok.

Fail meaning:

- do not claim live proof;
- preserve artifacts;
- report the exact verifier errors.

### Required Artifact Files

The operator must send back:

- artifact directory path;
- final run/task ID;
- evidence manifest path;
- `summary.json`;
- `timeline.json`;
- `task_created.json`;
- `hitl_pending_before_restart.json`;
- `resume_response.json`;
- `hitl_pending_after_resume.json`;
- `hitl_approval_after_resume.json`;
- `task_final_state.json`;
- `task_history.json`;
- `dashboard_metrics.json`;
- `phase72_validation.json`;
- `offline_verification.json` if generated;
- backend stdout/stderr logs;
- `redis_ping_after_restart.log`;
- optional Task View screenshot;
- optional dashboard screenshot.

### Failure Triage

- Preflight fails: stop and fix environment.
- Wrapper rejects `-NonInteractive`: rerun without it.
- HITL prompt is wrong URL/capability: abort.
- HITL times out: preserve artifacts and rerun.
- Task does not complete: preserve artifacts and report final task JSON.
- Evidence verification fails: preserve manifest and verifier output.
- Forbidden signature found: no-go; preserve scan/verifier output.

## Risks / Rollback

Risks:

- Human operator can still approve the wrong request if they ignore the checklist.
- The live harness remains terminal-prompt based.
- Frontend screenshots are optional and depend on frontend health.

Mitigations:

- Wrapper refuses `-NonInteractive`.
- Docs state exact approval/abort rules.
- Offline verifier rejects wrong domain, wrong URL, bad ordering, unsafe signatures,
  missing evidence, missing history, and missing metrics.

Rollback:

- Revert changes to `src/aria/api/restart_resume_regression.py`,
  `scripts/demo/verify_restart_resume_artifacts.py`,
  `tests/unit/scripts/test_verify_restart_resume_artifacts.py`,
  `Docs/AGENTS_LEDGER.md`, and remove this report.

## Next Step

`Human Runs Restart-Resume Harness`

Do not proceed to live proof claims until a human returns a complete artifact
directory that passes the offline verifier.
