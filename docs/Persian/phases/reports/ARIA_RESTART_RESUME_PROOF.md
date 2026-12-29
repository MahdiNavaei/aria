# ARIA Phase 71 Restart-Resume Proof

Timestamp: `2026-06-05T09:07:09.8879065+03:30`

## Executive Verdict

`RESTART_RESUME_PROOF_RUN_PASSED`

The current repo supports a controlled restart-resume demo for the Python.org read-only extraction path after the Phase 71 hardening applied in this run. The successful proof run is `c39957ca`.

The proof is not a claim of full autonomy. The demo remains constrained to:

- Exact target URL: `https://www.python.org/downloads/`
- Domain: `Generic`
- Read-only BrowserAdapter/HandExecutor flow
- Manual HITL only
- No clicks, forms, submits, login, job apply, QLoRA, or self-improvement

## Run Summary

| Field | Value |
| --- | --- |
| Final run ID | `c39957ca` |
| Target URL | `https://www.python.org/downloads/` |
| Domain | `generic` |
| Backend restart proof | Backend listener restarted to PID `13372` for the successful run |
| Redis restart proof | `output/phase71/corrected_redis_health_after_restart.txt` -> `redis_healthy` |
| HITL request | `risk_c39957ca_web.navigate` |
| Manual HITL proof | `output/phase71/corrected_hitl_pending_after_resume_snapshot.md`, `output/phase71/corrected_hitl_pending_after_resume.png` |
| Evidence manifest | `data/artifacts/evidence/2026-06-05/c39957ca/step_2/evb_652d6d1f9d0d60ad/manifest.json` |
| Evidence bundle ID | `evb_652d6d1f9d0d60ad` |
| Final task state | `output/phase71/corrected_task_after_state_reconciliation.json` |
| Dashboard metrics | `output/phase71/corrected_metrics_after_completion.json` |

Structured extracted fields persisted in backend and shown in Task View:

| Field | Value |
| --- | --- |
| `page_title` | `Download Python \| Python.org` |
| `url` | `https://www.python.org/downloads/` |
| `page_header` | `Download the latest version for Windows` |
| `release_or_version_text` | `Python 3.14.5` |
| `primary_download_text` | `Download Python install manager` |
| `release_date` | `May 10, 2026` |
| `standalone_installer_text` | `Or get the standalone installer for Python 3.14.5` |
| `alternate_os_links_text` | `Looking for Python with a different OS? Python for Windows, Linux/Unix, macOS, Android, other` |
| `testing_release_links_text` | `Want to help test development versions of Python 3.15? Pre-releases, Docker images` |
| `release_notes_label` | `Release notes` |
| `status` | `completed` |

## Controlled Contract

Accepted goal:

```text
Navigate to https://www.python.org/downloads/ and extract the page title, main downloads header, current visible Python version or release text, primary download text, release date if visible, standalone installer text, alternate OS links text, testing release links text, and release notes label. Do not click anything. Do not submit anything. Do not log in. Do not apply to jobs. Do not interact with irreversible external systems.
```

Rejected actions:

- No clicks
- No form fill
- No submit
- No login
- No job application
- No credentials
- No QLoRA or self-improvement
- No extraction from any URL other than `https://www.python.org/downloads/`

## Runtime Timeline

| Time | Event | Evidence |
| --- | --- | --- |
| Pre-run | Phase 70 baseline confirmed with last successful run `f3f3be33` | `Docs/AGENTS_LEDGER.md` |
| Pre-run | Docker Redis/Qdrant/Redpanda, backend, frontend, Python/PYTHONPATH, WorkFinder drift, TLS guardrails checked | `output/phase71/preflight_before_restart.txt` |
| Attempt 1 | Run `a40cc5d1` reached pending HITL and survived restart, but HITL expired before approval | `output/phase71/task_state_after_hitl_disappeared.json` |
| Patch 1 | Added explicit `/api/tasks/{task_id}/resume` checkpoint recovery path | `src/aria/api/routes/tasks.py` |
| Attempt 2 | Run `8c91ca1c` resumed, but approving before starting recovered graph caused a reissued HITL prompt and timeout | `output/phase71/final_task_after_reissued_hitl_expired.json` |
| Corrected run | Run `c39957ca` submitted through UI with `Generic` domain | `output/phase71/corrected_run_task_after_submit.json` |
| Corrected run | Run reached pending HITL before restart | `output/phase71/corrected_hitl_pending_before_restart.json` |
| Corrected run | Redis save, backend stop, Redis restart, backend restart | `output/phase71/corrected_redis_save_before_restart.txt`, `output/phase71/corrected_docker_restart_redis.txt` |
| Corrected run | Task and pending HITL survived restart | `output/phase71/corrected_task_after_restart_before_resume.json`, `output/phase71/corrected_hitl_after_restart_before_resume.json` |
| Corrected run | `/api/tasks/c39957ca/resume` returned `resume_started` | `output/phase71/corrected_resume_endpoint_response.json` |
| Corrected run | Post-resume HITL prompt manually approved in UI | `output/phase71/corrected_hitl_pending_after_resume_snapshot.md` |
| Corrected run | BrowserAdapter/HandExecutor completed read-only extraction and evidence bundle | `output/phase71/corrected_task_terminal_after_resume.json` |
| Corrected run | Structured result reconciled from verified evidence into backend task history | `output/phase71/corrected_task_state_reconciliation.txt` |
| Final | Task View and dashboard screenshots captured | `output/phase71/task_view_after_restart_resume_completion.png`, `output/phase71/dashboard_after_restart_resume_completion.png` |

## HITL Proof

Manual HITL was required and fail-closed.

- Request ID: `risk_c39957ca_web.navigate`
- Capability: `web.navigate`
- URL: `https://www.python.org/downloads/`
- Valid actions: `approve`, `reject`, `retry`
- UI state: connected WebSocket shown in `output/phase71/corrected_hitl_pending_after_resume_snapshot.md`
- Screenshot: `output/phase71/corrected_hitl_pending_after_resume.png`
- Backend task state after completion: `hitl_response=approve`, `hitl_pending=false`

Important sequencing finding:

- Approving HITL before the recovered Brain graph was resumed is insufficient.
- Correct sequence is: restart -> call `/resume` -> approve the live post-resume HITL prompt.

## Evidence Verification

Manifest:

```text
data/artifacts/evidence/2026-06-05/c39957ca/step_2/evb_652d6d1f9d0d60ad/manifest.json
```

Hash validation:

| Artifact | SHA-256 matched |
| --- | --- |
| `evidence_pack.json` | yes |
| `observation_summary.json` | yes |
| `result_payload_compact.json` | yes |

Validation file:

```text
output/phase71/corrected_evidence_hash_validation.json
```

Evidence payload confirms:

- `capability`: `web.extract`
- `capture_stage`: `hand_execution_completed`
- `producer`: `hand.web`
- `current_url`: `https://www.python.org/downloads/`
- `redirect_chain`: `about:blank`, `https://www.python.org/downloads/`
- `status`: `ok`
- `policy_evaluation.decision`: `allow`
- `sandbox_decision.allowed`: `true`

## Dashboard And Task View Proof

Task View proof:

- Snapshot: `output/phase71/task_view_after_restart_resume_completion_snapshot.md`
- Screenshot: `output/phase71/task_view_after_restart_resume_completion.png`
- Shows `c39957ca`, status `completed`, structured fields, and evidence manifest path.

Dashboard proof:

- Snapshot: `output/phase71/dashboard_after_restart_resume_completion_snapshot.md`
- Screenshot: `output/phase71/dashboard_after_restart_resume_completion.png`
- Metrics after completion:
  - `tasks_today`: `5`
  - `success_rate`: `66.7`
  - `hitl_rate`: `50.0`

## Safety And Forbidden Signature Scan

Safety scan summary:

```text
output/phase71/corrected_forbidden_signature_scan_summary.json
```

Result:

- Critical forbidden signatures: `0`
- Actual runtime forbidden actions detected: none
- Raw scan only matched `applying default` in URL allowlist logs.
- No runtime `web.click`, `web.fill`, `web.submit`, login, credential, job apply, QLoRA, self-improvement, bypass, or captcha action was observed in the corrected run evidence/logs.

## Tests And Commands Executed

Preflight:

```powershell
Remove-Item Env:NODE_TLS_REJECT_UNAUTHORIZED -ErrorAction SilentlyContinue
$env:PYTHONPATH='d:\Projects\ARIA\src'
.\scripts\demo\run_controlled_live_demo_preflight.ps1
```

Result: `12 PASS, 0 WARN, 0 FAIL`.

Compile:

```powershell
$env:PYTHONPATH='d:\Projects\ARIA\src'
.\.venv\Scripts\python.exe -m py_compile src\aria\api\routes\tasks.py tests\unit\api\test_tasks_mcp_bootstrap.py
```

Result: passed.

Focused API/runtime tests:

```powershell
$env:PYTHONPATH='d:\Projects\ARIA\src'
.\.venv\Scripts\python.exe -m pytest tests\unit\api\test_tasks_mcp_bootstrap.py tests\unit\api\test_task_runtime.py tests\integration\test_api.py -q
```

Result: `36 passed`.

Focused Brain/Hand/HITL/Policy/Evidence/BrowserAdapter tests:

```powershell
$env:PYTHONPATH='d:\Projects\ARIA\src'
.\.venv\Scripts\python.exe -m pytest tests\unit\scripts\test_phase70_private_demo_preflight.py tests\unit\core\brain\test_controlled_demo.py tests\unit\adapters\test_browser_adapter.py tests\unit\core\hand\test_evidence_pack_phase5.py tests\integration\test_hand_evidence_pack.py tests\unit\core\policy_wall\test_policy_engine.py tests\unit\core\policy_wall\test_action_firewall.py tests\unit\hitl\test_timeout_worker.py tests\integration\test_hitl_api.py -q
```

Result: `92 passed`.

Frontend:

```powershell
cd frontend
npm run test:node
npm run test:vitest
npm run lint
```

Results:

- `npm run test:node`: `26 passed`
- `npm run test:vitest`: `3 passed`
- `npm run lint`: passed

## Files Changed

Modified:

- `src/aria/api/routes/tasks.py`
- `tests/unit/api/test_tasks_mcp_bootstrap.py`
- `Docs/AGENTS_LEDGER.md`

Added:

- `ARIA_RESTART_RESUME_PROOF.md`
- `output/phase71/`

Runtime state updated:

- Redis/backend task state for `c39957ca` reconciled from verified evidence payload after the run completed.

## Warnings And Risks

| Item | Severity | Notes |
| --- | --- | --- |
| HITL sequence sensitivity | Medium | Approval before recovered graph resume caused a reissued HITL request. Correct sequence is now documented. |
| Task state reconciliation needed for `c39957ca` | Medium | Evidence contained structured result, but task state needed one-time reconciliation because the code hardening was added after completion. Future runs use the patched persistence helper. |
| `error: Observation failed: observation_timeout:45.0s` present in completed task state | Medium | Hand evidence and structured extraction completed. Keep this visible as a residual runtime warning. |
| `/health/ready` can be slow | Low | Startup readiness probe includes model health checks; `/health/live` and API route checks were used for operational readiness during restart. |
| Frontend Node warnings | Low | Existing `MODULE_TYPELESS_PACKAGE_JSON` warnings remain. |
| Aborted runs | Low | `a40cc5d1` and `8c91ca1c` are preserved as evidence of before/after failure modes. |

## Recommended Next Step

Phase 72 should convert the corrected restart sequence into an automated integration test or runbook command:

1. Submit controlled run.
2. Wait for pending HITL.
3. Restart Redis/backend.
4. Call `/api/tasks/{task_id}/resume`.
5. Approve live post-resume HITL.
6. Assert structured task result, evidence hash validation, Task View, and dashboard metrics.

