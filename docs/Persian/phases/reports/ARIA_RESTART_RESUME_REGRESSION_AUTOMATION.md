# ARIA Phase 72 - Restart-Resume Regression Automation

Timestamp: `2026-06-06T00:24:06.1345494+03:30`

Verdict: `RESTART_RESUME_REGRESSION_AUTOMATED_WITH_WARNINGS`

Phase 72 converts the successful Phase 71 restart-resume proof into a repeatable
backend/API regression harness and documented runbook. The live runbook preserves
manual HITL approval and fails closed if the operator does not approve the
post-resume HITL request.

Warning: a full live restart-resume execution was not run in this Codex turn
because the workflow requires a live manual HITL approval prompt after backend
resume. The dry run and automated pytest slices passed. The runbook command below
is the reproducible live path.

## Controlled Contract

Target URL: `https://www.python.org/downloads/`

Domain: `Generic`

Exact accepted goal:

```text
Navigate to https://www.python.org/downloads/ and extract the page title, main downloads header, current visible Python version or release text, primary download text, release date if visible, standalone installer text, alternate OS links text, testing release links text, and release notes label. Do not click anything. Do not submit anything. Do not log in. Do not apply to jobs. Do not interact with irreversible external systems.
```

Forbidden actions:

- No clicks, form fills, submits, login, credentials, job apply, QLoRA, or self-improvement.
- No external mutations.
- No pre-resume HITL approval may count as success.

## Automation Deliverables

| Artifact | Status | Purpose |
| --- | --- | --- |
| [src/aria/api/restart_resume_regression.py](src/aria/api/restart_resume_regression.py) | Added | Side-effect-free Phase 72 contract helpers for structured-result validation, evidence manifest resolution, evidence hash verification, forbidden signature scan, and restart-resume event ordering. |
| [tests/integration/test_phase72_restart_resume_regression.py](tests/integration/test_phase72_restart_resume_regression.py) | Added | Backend/API regression tests for result contract, evidence hash validation, corrected ordering, pre-resume approval failure mode, metrics, and safety scan. |
| [scripts/demo/run_restart_resume_regression.ps1](scripts/demo/run_restart_resume_regression.ps1) | Added | Live operator runbook/harness that submits the controlled task, waits for pre-restart HITL, restarts Redis/backend unless skipped, calls `/api/tasks/{task_id}/resume`, prompts for manual post-resume HITL approval, verifies terminal result, validates evidence, checks metrics/history, and scans logs/evidence. |
| [output/phase72/restart_resume_regression_20260606_002249](output/phase72/restart_resume_regression_20260606_002249) | Added by dry run | Dry-run artifact pack proving script contract initialization and command logging. |

## Correct Restart-Resume Sequence

The automated contract encodes the corrected Phase 71 sequence:

1. `task_submitted`
2. `pending_hitl_before_restart`
3. `backend_redis_restarted`
4. `resume_started`
5. `pending_hitl_after_resume`
6. `hitl_approved_after_resume`
7. `terminal_completed`
8. `structured_result_verified`
9. `evidence_verified`

Failed ordering coverage remains explicit:

- `a40cc5d1`: HITL survived restart but expired before approval.
- `8c91ca1c`: approval before recovered graph resume was insufficient; the recovered graph reissued HITL and timed out.

The new test `test_phase72_resume_endpoint_does_not_treat_pre_resume_approval_as_success`
asserts that a pre-resume approval on a blocked/running task still only starts
restart recovery and does not persist terminal success or a structured result.

## Live Runbook

Run from `d:\Projects\ARIA`:

```powershell
$env:PYTHONPATH='d:\Projects\ARIA\src'
.\scripts\demo\run_restart_resume_regression.ps1
```

The script will:

- submit the exact controlled task through `POST /api/tasks/`;
- wait for pending HITL before restart;
- restart Redis with `docker compose restart redis` unless `-SkipRedisRestart` is set;
- restart the ARIA uvicorn backend listener unless `-SkipBackendRestart` is set;
- call `POST /api/tasks/{task_id}/resume`;
- wait for the live post-resume HITL request;
- prompt the operator to type `APPROVE <request_id>`;
- submit approval through `POST /api/tasks/{task_id}/hitl`;
- wait for `completed`;
- validate structured result fields;
- validate evidence bundle hashes;
- verify task history and dashboard metrics API responses;
- scan run logs and evidence files for forbidden signatures.

Dry-run command used in this checkpoint:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\demo\run_restart_resume_regression.ps1 -DryRun
```

Dry-run artifacts:

- [summary.json](output/phase72/restart_resume_regression_20260606_002249/summary.json)
- [timeline.json](output/phase72/restart_resume_regression_20260606_002249/timeline.json)
- [commands_run.txt](output/phase72/restart_resume_regression_20260606_002249/commands_run.txt)
- [controlled_goal.txt](output/phase72/restart_resume_regression_20260606_002249/controlled_goal.txt)

## Verification Results

| Check | Command | Result |
| --- | --- | --- |
| Python compile | `$env:PYTHONPATH='d:\Projects\ARIA\src'; .\.venv\Scripts\python.exe -m py_compile src\aria\api\restart_resume_regression.py tests\integration\test_phase72_restart_resume_regression.py` | Passed |
| Focused Ruff lint | `$env:PYTHONPATH='d:\Projects\ARIA\src'; .\.venv\Scripts\python.exe -m ruff check src\aria\api\restart_resume_regression.py tests\integration\test_phase72_restart_resume_regression.py` | Passed |
| Phase 72 regression tests | `$env:PYTHONPATH='d:\Projects\ARIA\src'; .\.venv\Scripts\python.exe -m pytest tests\integration\test_phase72_restart_resume_regression.py -q` | `5 passed` |
| Adjacent resume/evidence/API slices | `$env:PYTHONPATH='d:\Projects\ARIA\src'; .\.venv\Scripts\python.exe -m pytest tests\unit\api\test_tasks_mcp_bootstrap.py tests\unit\core\artifacts\test_evidence_bundle.py tests\integration\test_api.py::test_metrics_uses_task_history_as_dashboard_authority tests\integration\test_api.py::test_recent_tasks_falls_back_to_task_history tests\integration\test_phase72_restart_resume_regression.py -q` | `13 passed` |
| Runbook dry run | `powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\demo\run_restart_resume_regression.ps1 -DryRun` | Passed; artifact pack created |

## Structured Result Contract

The automated validator requires these visible fields:

| Field | Required |
| --- | --- |
| `page_title` | Yes |
| `url` | Yes |
| `page_header` | Yes |
| `release_or_version_text` | Yes |
| `primary_download_text` | Yes |
| `release_date` | Yes |
| `standalone_installer_text` | Yes |
| `alternate_os_links_text` | Yes |
| `testing_release_links_text` | Yes |
| `release_notes_label` | Yes |

The validator accepts `current_url` only as a fallback alias to normalize `url`.
Any missing field or unexpected URL fails the live run.

## Evidence Verification

Evidence verification is automated through
`verify_phase72_evidence_manifest()`, which wraps
`aria.core.artifacts.evidence_bundle.verify_evidence_bundle()`.

The regression tests verify:

- a valid bundle passes hash validation;
- a tampered `result_payload_compact.json` produces a hash mismatch;
- a missing manifest path fails closed.

The live script resolves the manifest from `evidence_bundle_ref` using:

```text
data/artifacts/evidence/{created_at_date}/{run_id}/{step_id}/{evidence_bundle_id}/manifest.json
```

## Safety Scan

The scan is action-specific to avoid false positives from the controlled goal
text (`Do not click`, `Do not submit`, `Do not apply`). It flags runtime/action
signatures such as:

- `capability=web.click`
- `web.fill`
- `web.submit`
- `form_submit`
- `job_apply`
- `auto_approve=True`
- `automation_mode=True`
- QLoRA or self-improvement runtime enablement
- captcha/bypass markers

Test coverage confirms safe prohibition text is not flagged, while action
signatures are flagged.

## Status Classification

### Done

- Phase 72 controlled contract encoded in a reusable module.
- Restart-resume event ordering validation added.
- Pre-resume HITL approval explicitly rejected as a success path.
- Structured result field validation automated.
- Evidence manifest/hash verification automated.
- Dashboard metrics and task-history API slices covered.
- PowerShell runbook created with manual post-resume HITL approval prompt.
- Dry-run artifact pack generated.

### In Progress / Ambiguous

- Full live run is ready but was not executed in this Codex turn because manual
  HITL approval must be performed by an operator at runtime.
- UI screenshot confirmation remains optional in the runbook; backend/API
  history and metrics are the minimum automated pass.

### Planned / Follow-up

- Run the live Phase 72 harness with an operator present:

```powershell
$env:PYTHONPATH='d:\Projects\ARIA\src'
.\scripts\demo\run_restart_resume_regression.ps1
```

- Capture optional Task View/dashboard screenshots after the live run.
- If the live run passes, update this report or create a Phase 72 live evidence
  addendum with the fresh task ID, evidence manifest path, and screenshot paths.

## Ledger Update

Checkpoint `[72] Restart-Resume Regression Automation` appended to
[Docs/AGENTS_LEDGER.md](Docs/AGENTS_LEDGER.md).
