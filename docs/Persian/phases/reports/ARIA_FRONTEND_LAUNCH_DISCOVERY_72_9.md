# ARIA Phase 72.9 Frontend Launch Discovery

Timestamp: `2026-06-06T04:57:49.6086834+03:30`

Verdict: `PHASE72_FRONTEND_LAUNCH_DISCOVERED`

## Purpose

Phase 72.9 reduces operator burden for the Phase 72 frontend proof path. It discovers the actual frontend serving model and updates the proof tooling so the operator does not need to search package files, scripts, ports, or docs manually.

This phase does not run the restart-resume harness, create tasks, approve HITL, call `/resume`, call `/hitl`, mutate the locked Phase 72 run root, or alter the locked evidence manifest.

## Discovery Summary

| Check | Result |
| --- | --- |
| Root `package.json` | Exists, but has no `scripts`; `npm run dev` from repo root is invalid |
| Frontend project | Separate Next.js app under [`frontend`](frontend) |
| Frontend scripts | `dev: next dev`, `build: next build`, `start: next start`, `lint`, `test` |
| Frontend README | Documents `npm run dev` from `frontend/` and default `http://localhost:3000` |
| Next config | [`frontend/next.config.ts`](frontend/next.config.ts) proxies `/api`, `/health`, and `/ws` to backend port `8000` |
| Backend static serving | No FastAPI static mount for frontend was found |
| Windows dev launcher | [`scripts/windows/run-dev.ps1`](scripts/windows/run-dev.ps1) starts backend and frontend, defaulting UI to port `3000` unless `ARIA_UI_PORT` is set |
| Controlled demo runbook | Documents starting frontend from `D:\Projects\ARIA\frontend`, not repo root |
| Current port listeners | `8000` listening on Python; no local TCP listener observed on `5173` or `3000` during discovery |
| Proxy caveat | `HTTP_PROXY` and `HTTPS_PROXY` were set to `http://127.0.0.1:10808`, so raw `Invoke-WebRequest` to localhost can report proxy-originated `503` even when no local UI listener exists |

## Frontend Serving Model

The frontend is a separate Next.js application in `frontend/`. It is not served by the FastAPI backend and is not a discovered Docker Compose service for this proof path.

For Phase 72 proof capture, keep the existing Phase 72.8 Task View URL on port `5173` by launching the Next dev server from `frontend/` with an explicit port override.

## Exact Launch Command

Run this in a new terminal:

```powershell
Set-Location "D:\Projects\ARIA\frontend"; $env:NEXT_PUBLIC_API_URL='http://127.0.0.1:8000'; $env:NEXT_PUBLIC_WS_URL='ws://127.0.0.1:8000/ws'; npm run dev -- --hostname 127.0.0.1 --port 5173
```

Then rerun:

```powershell
Set-Location "D:\Projects\ARIA"
.\scripts\demo\capture_phase72_frontend_task_view_proof.ps1
```

## Tooling Updates

| File | Update |
| --- | --- |
| [`diagnose_phase72_frontend_launch.ps1`](scripts/demo/diagnose_phase72_frontend_launch.ps1) | Added read-only discovery script with package/script discovery, port listener checks, backend/frontend no-proxy HTTP checks, and explicit launch command |
| [`capture_phase72_frontend_task_view_proof.ps1`](scripts/demo/capture_phase72_frontend_task_view_proof.ps1) | Uses no-proxy localhost checks and prints the exact frontend launch command when frontend is unreachable |
| [`ARIA_FRONTEND_TASK_VIEW_PROOF_72_8.md`](ARIA_FRONTEND_TASK_VIEW_PROOF_72_8.md) | Updated to remove repo-root `npm run dev` assumptions and document launch discovery |

## Safety Contract

- No task creation.
- No HITL approval.
- No `/resume`.
- No `/hitl`.
- No restart-resume harness.
- No mutation of locked Phase 72 run root.
- No mutation of locked evidence manifest.
- No click/fill/submit/login/apply/payment.
- No QLoRA.
- No self-improvement.

## Remaining Human Step

After launching the frontend with the exact command above and rerunning the proof wrapper, the only remaining human action is manual screenshot capture:

- `task_view_after_reload.png`
- `dashboard_metrics.png`

## Limitations

- Phase 72.9 did not start the frontend during validation.
- Phase 72.9 did not capture UI screenshots.
- The diagnostic has an explicit `-StartFrontend` flag, but it was not used during validation.
- If port `5173` is occupied later, the operator must stop the conflicting local UI process or run the diagnostic before capture.

## Verdict

`PHASE72_FRONTEND_LAUNCH_DISCOVERED`
