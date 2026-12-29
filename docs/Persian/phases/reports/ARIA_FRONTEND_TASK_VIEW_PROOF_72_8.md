# ARIA Phase 72.8 Frontend Task View Proof Pack

Timestamp: `2026-06-06T04:29:15.0418557+03:30`

Verdict: `PHASE72_FRONTEND_PROOF_PACK_READY`

## Purpose

Phase 72.8 prepares a frontend-only evidence pack for the locked Phase 72 task. It does not run the restart-resume harness, create a task, approve HITL, call `/resume`, or mutate the locked Phase 72 evidence bundle.

The missing proof from Phase 72.7 is browser/UI visibility: Task View after reload and dashboard/metrics display. This pack provides safe operator instructions, a GET-only capture wrapper, and an offline verifier for the eventual UI proof directory.

## Locked Baseline

| Item | Value |
| --- | --- |
| Locked verdict | `PHASE72_LIVE_BASELINE_LOCKED` |
| Locked task id | `eb9cd3c8-ab49-4dfb-acbd-4172664196a5` |
| Locked run root | [`output/phase72/restart_resume_regression_14050316_041020`](output/phase72/restart_resume_regression_14050316_041020) |
| Evidence manifest | [`manifest.json`](data/artifacts/evidence/2026-06-06/eb9cd3c8-ab49-4dfb-acbd-4172664196a5/step_2/evb_f149ae07c868624a/manifest.json) |
| Offline verification | [`offline_verification.json`](output/phase72/restart_resume_regression_14050316_041020/offline_verification.json) |
| Closeout report | [`ARIA_RESTART_RESUME_LIVE_CLOSEOUT_72_7.md`](ARIA_RESTART_RESUME_LIVE_CLOSEOUT_72_7.md) |
| Baseline registry | [`PHASE72_BASELINE.md`](docs/demo/restart-resume-human-operator/PHASE72_BASELINE.md) |

## URLs

| Surface | URL |
| --- | --- |
| Backend base | `http://127.0.0.1:8000` |
| Frontend base | `http://127.0.0.1:5173` |
| Task View | `http://127.0.0.1:5173/tasks/eb9cd3c8-ab49-4dfb-acbd-4172664196a5` |

## What This Pack Proves

When the operator runs the wrapper and adds screenshots, the resulting proof directory can prove:

- the locked task still exists in the backend;
- the backend reports the locked task as `completed`;
- backend metrics can be read without mutation;
- frontend base URL is reachable;
- the exact Task View URL is known and opened manually;
- screenshots can be attached without changing the locked run root or evidence manifest.

## What This Pack Does Not Prove

- It does not prove a new restart-resume execution.
- It does not prove new HITL approval.
- It does not prove a new BrowserAdapter/HandExecutor extraction.
- It does not modify or revalidate the locked evidence manifest.
- Until manual screenshots are added, it does not prove browser-visible UI rendering.

## Operator Steps

1. Ensure the backend is running at `http://127.0.0.1:8000`.
2. Start the frontend from the separate `frontend/` Next.js project, not from the repo root:

```powershell
Set-Location "D:\Projects\ARIA\frontend"; $env:NEXT_PUBLIC_API_URL='http://127.0.0.1:8000'; $env:NEXT_PUBLIC_WS_URL='ws://127.0.0.1:8000/ws'; npm run dev -- --hostname 127.0.0.1 --port 5173
```

3. Do not run `run_restart_resume_regression.ps1`.
4. Do not create a task, approve HITL, or call resume.
5. From the repo root, run:

```powershell
.\scripts\demo\capture_phase72_frontend_task_view_proof.ps1
```

6. The wrapper will create:

```text
output/phase72/frontend_task_view_proof_<timestamp>/
```

7. Open:

```text
http://127.0.0.1:5173/tasks/eb9cd3c8-ab49-4dfb-acbd-4172664196a5
```

8. Reload the page.
9. Capture a screenshot named `task_view_after_reload.png` in the proof directory.
10. Open the dashboard/metrics UI at `http://127.0.0.1:5173`.
11. Capture a screenshot named `dashboard_metrics.png` in the proof directory.
12. Run the offline verifier:

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
D:\Projects\ARIA\.venv\Scripts\python.exe scripts\demo\verify_phase72_frontend_task_view_proof.py output\phase72\frontend_task_view_proof_<timestamp>
```

## Expected Proof Files

| File | Purpose |
| --- | --- |
| `proof_metadata.json` | Locked task id, URLs, proof type, and no-new-execution claim flags |
| `task_state_snapshot.json` | GET-only backend snapshot of the locked task |
| `dashboard_metrics_snapshot.json` | GET-only backend metrics snapshot |
| `artifact_manifest.json` | Proof-directory manifest |
| `manual_screenshot_checklist.md` | Manual capture checklist |
| `task_view_after_reload.png` | Human-captured Task View screenshot after reload |
| `dashboard_metrics.png` | Human-captured dashboard/metrics screenshot |

## Frontend Discovery Notes

- The root [`package.json`](package.json) has no `scripts`, so `npm run dev` from `D:\Projects\ARIA` is not a valid frontend launch command.
- The UI is a separate Next.js app in [`frontend`](frontend), with `dev: next dev`.
- The default Next port is `3000`, but this Phase 72 proof keeps the expected Task View URL on `5173` by passing `--port 5173`.
- `HTTP_PROXY` / `HTTPS_PROXY` can make raw PowerShell localhost checks return proxy-originated `503`; the Phase 72.9 scripts use no-proxy HTTP checks for localhost.
- Phase 72.10 added the missing read-only dynamic Task View route at [`frontend/src/app/tasks/[taskId]/page.tsx`](frontend/src/app/tasks/[taskId]/page.tsx).
- The proof wrapper now checks the exact Task View URL before creating a proof directory.
- Diagnostic command:

```powershell
.\scripts\demo\diagnose_phase72_frontend_launch.ps1 -DryRun
```

## Validation Checklist

- `proof_metadata.json` references locked task id `eb9cd3c8-ab49-4dfb-acbd-4172664196a5`.
- `proof_metadata.json` references the locked run root.
- `task_view_url` equals the expected Task View URL.
- `task_state_snapshot.json` has `status: completed`.
- `claims_new_task_execution`, `claims_hitl_approval`, and `claims_restart_resume_execution` are all false.
- `manual_screenshot_checklist.md` exists.
- Optional screenshots exist before claiming UI capture complete.
- Offline verifier returns `ok: true`.

## Limitations

- This phase intentionally produces a proof pack, not an automated screenshot run.
- If screenshots are not added, the verifier may still accept the manual-placeholder pack but will warn that screenshots are missing.
- Dashboard metrics proof is limited to the frontend/UI visibility captured by the operator plus the backend metrics snapshot.
- The locked Phase 72 backend/evidence baseline remains unchanged.

## Files Added

- [`capture_phase72_frontend_task_view_proof.ps1`](scripts/demo/capture_phase72_frontend_task_view_proof.ps1)
- [`verify_phase72_frontend_task_view_proof.py`](scripts/demo/verify_phase72_frontend_task_view_proof.py)
- [`test_verify_phase72_frontend_task_view_proof.py`](tests/unit/scripts/test_verify_phase72_frontend_task_view_proof.py)

## Safe Validation

The proof pack was validated without running browser automation, creating a task, approving HITL, calling `/resume`, or calling `/hitl`.

| Check | Result |
| --- | --- |
| PowerShell parser for wrapper | Passed |
| Wrapper `-DryRun` | Passed; no HTTP calls and no proof directory |
| Frontend launch discovery | Added in Phase 72.9 |
| Read-only dynamic Task View route | Added in Phase 72.10 |
| Python compile for verifier/tests | Passed |
| Focused pytest for verifier tests | Passed |
| Ruff for touched Python files | Passed |
| `git diff --check` | Passed with pre-existing line-ending warnings only |

## Exit Status

`PHASE72_FRONTEND_PROOF_PACK_READY`
