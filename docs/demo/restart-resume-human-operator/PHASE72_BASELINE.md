# Phase 72 Locked Baseline

Timestamp: `2026-06-06T04:19:37.9601542+03:30`

Baseline status: `PHASE72_LIVE_BASELINE_LOCKED`

## Baseline Identity

| Item | Value |
| --- | --- |
| Phase | `72.7` |
| Baseline name | `phase72_restart_resume_human_operator_live_baseline` |
| Task ID / Run ID | `eb9cd3c8-ab49-4dfb-acbd-4172664196a5` |
| Run root | [`output/phase72/restart_resume_regression_14050316_041020`](../../../output/phase72/restart_resume_regression_14050316_041020) |
| Evidence manifest | [`manifest.json`](../../../data/artifacts/evidence/2026-06-06/eb9cd3c8-ab49-4dfb-acbd-4172664196a5/step_2/evb_f149ae07c868624a/manifest.json) |
| Offline verifier output | [`offline_verification.json`](../../../output/phase72/restart_resume_regression_14050316_041020/offline_verification.json) |
| Closeout report | [`ARIA_RESTART_RESUME_LIVE_CLOSEOUT_72_7.md`](../../../ARIA_RESTART_RESUME_LIVE_CLOSEOUT_72_7.md) |

## Locked Contract

- Domain: `Generic`
- Target URL: `https://www.python.org/downloads/`
- Action type: read-only extraction only
- HITL: manual post-resume approval required
- External mutations: forbidden
- QLoRA/self-improvement: disabled and out of scope
- Accepted proof source: offline artifacts from the human-operated live run

## Verification Summary

| Check | Baseline Result |
| --- | --- |
| Offline verifier | `ok: true`, `errors: []`, `warnings: []` |
| Timeline completeness | Passed |
| Resume ordering | Passed |
| Post-resume HITL | Passed |
| Domain lock | Passed |
| Target URL lock | Passed |
| Task completion | Passed |
| Structured fields | Passed |
| Evidence hashes | Passed |
| Safety scan | Passed |

## Extracted Fields

- `page_title`: `Download Python | Python.org`
- `url`: `https://www.python.org/downloads/`
- `page_header`: `Download the latest version for Windows`
- `release_or_version_text`: `Python 3.14.5`
- `primary_download_text`: `Download Python install manager`
- `release_date`: `May 10, 2026`
- `standalone_installer_text`: `Or get the standalone installer for Python 3.14.5`
- `alternate_os_links_text`: `Looking for Python with a different OS? Python for Windows, Linux/Unix, macOS, Android, other`
- `testing_release_links_text`: `Want to help test development versions of Python 3.15? Pre-releases, Docker images`
- `release_notes_label`: `Release notes`

## Required Baseline Artifacts

- [`summary.json`](../../../output/phase72/restart_resume_regression_14050316_041020/summary.json)
- [`timeline.json`](../../../output/phase72/restart_resume_regression_14050316_041020/timeline.json)
- [`task_created.json`](../../../output/phase72/restart_resume_regression_14050316_041020/task_created.json)
- [`resume_response.json`](../../../output/phase72/restart_resume_regression_14050316_041020/resume_response.json)
- [`hitl_pending_before_restart.json`](../../../output/phase72/restart_resume_regression_14050316_041020/hitl_pending_before_restart.json)
- [`hitl_pending_after_resume.json`](../../../output/phase72/restart_resume_regression_14050316_041020/hitl_pending_after_resume.json)
- [`hitl_approval_after_resume.json`](../../../output/phase72/restart_resume_regression_14050316_041020/hitl_approval_after_resume.json)
- [`task_final_state.json`](../../../output/phase72/restart_resume_regression_14050316_041020/task_final_state.json)
- [`task_history.json`](../../../output/phase72/restart_resume_regression_14050316_041020/task_history.json)
- [`dashboard_metrics.json`](../../../output/phase72/restart_resume_regression_14050316_041020/dashboard_metrics.json)
- [`phase72_validation.json`](../../../output/phase72/restart_resume_regression_14050316_041020/phase72_validation.json)
- [`offline_verification.json`](../../../output/phase72/restart_resume_regression_14050316_041020/offline_verification.json)
- [`commands_run.txt`](../../../output/phase72/restart_resume_regression_14050316_041020/commands_run.txt)
- [`backend_stdout.log`](../../../output/phase72/restart_resume_regression_14050316_041020/backend_stdout.log)
- [`backend_stderr.log`](../../../output/phase72/restart_resume_regression_14050316_041020/backend_stderr.log)
- [`redis_ping_after_restart.log`](../../../output/phase72/restart_resume_regression_14050316_041020/redis_ping_after_restart.log)
- [`manifest.json`](../../../data/artifacts/evidence/2026-06-06/eb9cd3c8-ab49-4dfb-acbd-4172664196a5/step_2/evb_f149ae07c868624a/manifest.json)

## Limitations

- Frontend Task View after browser reload is not locked by this baseline because the supplied closeout context states the frontend was not reachable during preflight.
- Dashboard metrics are represented by the backend metrics artifact, not by verified browser screenshot proof.
- The baseline is scoped to the controlled Phase 72 contract only and does not claim broader autonomy or production readiness.

## Frontend Proof Follow-up

- Phase 72.8 created a frontend-only proof pack to capture Task View reload and dashboard screenshots without modifying this locked backend/evidence baseline.
- Report: [`ARIA_FRONTEND_TASK_VIEW_PROOF_72_8.md`](../../../ARIA_FRONTEND_TASK_VIEW_PROOF_72_8.md)
- Wrapper: [`capture_phase72_frontend_task_view_proof.ps1`](../../../scripts/demo/capture_phase72_frontend_task_view_proof.ps1)
- Verifier: [`verify_phase72_frontend_task_view_proof.py`](../../../scripts/demo/verify_phase72_frontend_task_view_proof.py)

## Reverification Command

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
D:\Projects\ARIA\.venv\Scripts\python.exe scripts\demo\verify_restart_resume_artifacts.py D:\Projects\ARIA\output\phase72\restart_resume_regression_14050316_041020
```

Expected result: `ok: true`, `errors: []`, `warnings: []`.
