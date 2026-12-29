# ARIA Phase 72.4 - Human-Operator Restart-Resume Execution Pack

Timestamp: `2026-06-06T03:48:44.5456263+03:30`

## 1. Executive Verdict

`HUMAN_OPERATOR_PACK_READY`

Phase 72.4 does not claim a live restart-resume proof. It creates a safe,
repeatable human-operator execution pack and an offline verifier so a real
operator can run the existing Phase 72 harness interactively and hand artifacts
back for audit.

## 2. Why This Phase Exists

Phase 72.1 proved the live harness reaches post-resume HITL and fails closed
without approval. Phases 72.2 and 72.3 stopped because Codex shell sessions
cannot provide real interactive terminal approval.

This is an execution-environment problem, not a product-code problem. Phase 72.4
separates:

```text
human execution -> artifact handoff -> offline verification
```

This stops repeated no-operator Codex attempts while preserving HITL integrity.

## 3. Files Created / Modified

Created:

- `docs/demo/restart-resume-human-operator/README.md`
- `docs/demo/restart-resume-human-operator/OPERATOR_CHECKLIST.md`
- `docs/demo/restart-resume-human-operator/APPROVAL_GUIDE.md`
- `docs/demo/restart-resume-human-operator/ARTIFACT_HANDOFF.md`
- `docs/demo/restart-resume-human-operator/VERIFY_AFTER_RUN.md`
- `scripts/demo/start_restart_resume_human_operator.ps1`
- `scripts/demo/verify_restart_resume_artifacts.py`
- `scripts/__init__.py`
- `scripts/demo/__init__.py`
- `tests/unit/scripts/__init__.py`
- `tests/unit/scripts/test_verify_restart_resume_artifacts.py`
- `ARIA_RESTART_RESUME_HUMAN_OPERATOR_PACK.md`

Modified:

- `Docs/AGENTS_LEDGER.md`

Product runtime code:

- No product runtime code modified.

## 4. Operator Flow

```text
preflight -> run wrapper/script -> post-resume HITL prompt -> human approval -> completion -> artifact handoff
```

Preferred command:

```powershell
Remove-Item Env:NODE_TLS_REJECT_UNAUTHORIZED -ErrorAction SilentlyContinue
$env:PYTHONPATH='d:\Projects\ARIA\src'
.\scripts\demo\start_restart_resume_human_operator.ps1
```

The wrapper:

- refuses `-NonInteractive`;
- prints the exact safety contract;
- runs `run_controlled_live_demo_preflight.ps1`;
- delegates to `run_restart_resume_regression.ps1`;
- never auto-approves HITL;
- never calls the approval API itself.

## 5. Safety Boundaries

Allowed:

- exact `Generic` domain;
- exact URL `https://www.python.org/downloads/`;
- read-only navigation/extraction;
- Redis-backed restart-resume;
- `/api/tasks/{task_id}/resume`;
- human manual HITL approval after resume;
- real HandExecutor/BrowserAdapter;
- evidence verification;
- task history/metrics verification.

Forbidden:

- fake approval;
- hidden HITL approval;
- pre-resume approval counted as success;
- target-site click/fill/submit/login/apply;
- QLoRA;
- self-improvement;
- broad autonomy;
- fake BrowserAdapter/HandExecutor;
- fake evidence.

## 6. Verification Strategy

After the operator returns an artifact directory, run:

```powershell
$env:PYTHONPATH='d:\Projects\ARIA\src'
.\.venv\Scripts\python.exe .\scripts\demo\verify_restart_resume_artifacts.py `
  output\phase72\restart_resume_regression_<timestamp> `
  --repo-root d:\Projects\ARIA `
  --json-out output\phase72\restart_resume_regression_<timestamp>\offline_verification.json
```

The verifier checks:

- `summary.json` and `timeline.json` exist;
- run ID exists;
- restart-resume event sequence is complete;
- post-resume HITL approval is accepted;
- structured fields exist;
- evidence manifest exists and hashes verify;
- task history includes completed run;
- metrics include task and HITL intervention;
- forbidden signature scan is clean.

## 7. Tests / Checks Run

| Check | Command | Result |
| --- | --- | --- |
| Python compile | `$env:PYTHONPATH='d:\Projects\ARIA\src;d:\Projects\ARIA'; .\.venv\Scripts\python.exe -m py_compile src\aria\api\restart_resume_regression.py tests\integration\test_phase72_restart_resume_regression.py scripts\demo\verify_restart_resume_artifacts.py tests\unit\scripts\test_verify_restart_resume_artifacts.py` | Passed |
| Focused pytest | `$env:PYTHONPATH='d:\Projects\ARIA\src;d:\Projects\ARIA'; .\.venv\Scripts\python.exe -m pytest tests\integration\test_phase72_restart_resume_regression.py tests\unit\scripts\test_verify_restart_resume_artifacts.py -q` | `7 passed` |
| Ruff | `$env:PYTHONPATH='d:\Projects\ARIA\src;d:\Projects\ARIA'; .\.venv\Scripts\python.exe -m ruff check scripts\demo\verify_restart_resume_artifacts.py tests\unit\scripts\test_verify_restart_resume_artifacts.py` | Passed |
| Wrapper dry-run | `powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\demo\start_restart_resume_human_operator.ps1 -DryRun` | Passed; live harness not started |
| Wrapper non-interactive guard | `powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\demo\start_restart_resume_human_operator.ps1 -DryRun -NonInteractive` | Failed as intended; wrapper refuses `-NonInteractive` |
| PowerShell parser | Parser check for `start_restart_resume_human_operator.ps1` and `run_restart_resume_regression.ps1` | Passed |

No live interactive harness was run in Phase 72.4.

## 8. Remaining Risks

### Acceptable For Operator Pack

- The pack does not prove the live run.
- Optional UI screenshots are left to the operator if frontend is healthy.
- The wrapper delegates to the existing harness rather than replacing it.

### Must Fix Before Private Demo Release Tag

- A human operator must run the wrapper from an interactive PowerShell terminal.
- Returned artifacts must pass `verify_restart_resume_artifacts.py`.

### Must Fix Before Public Beta

- Manual HITL approval provenance should be stored as first-class backend state,
  including approval channel and timestamp.
- Operator-run evidence should be standardized into a release checklist.

### Must Fix Before Broad ARIA Vision

- Replace terminal-only approval with an auditable approval mechanism that works
  in controlled release environments without becoming auto-approval.

## 9. Next Recommended Step

`Human Runs Restart-Resume Harness`

After the human run completes, proceed to artifact verification only after the
operator returns the full `output/phase72/restart_resume_regression_<timestamp>/`
directory.
