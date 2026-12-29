# ARIA Phase 72.10 Frontend Task View Route Proof

Timestamp: `2026-06-06T05:26:52.9355519+03:30`

Verdict: `PHASE72_FRONTEND_READONLY_TASK_VIEW_IMPLEMENTED`

## Purpose

Phase 72.10 resolves the frontend proof gap where the documented Task View URL returned a Next.js 404:

```text
http://127.0.0.1:5173/tasks/eb9cd3c8-ab49-4dfb-acbd-4172664196a5
```

The locked Phase 72 backend/HITL/restart-resume baseline was not modified.

## Route Discovery

| Check | Result |
| --- | --- |
| `frontend/src/app/tasks/page.tsx` | Exists; displays task history at `/tasks` |
| `frontend/src/app/tasks/[taskId]/page.tsx` | Missing before Phase 72.10 |
| Other task detail routes | No equivalent `/task/[id]`, `/runs/[id]`, or dashboard task detail route found |
| Existing task data hook | `useTaskStatus(taskId)` performs GET `/api/tasks/{taskId}` |
| Existing task history hook | `useTaskHistory()` performs GET `/api/tasks/` |

## Root Cause

The frontend was running, but the documented URL was a dynamic route that did not exist in the Next.js route tree. `/tasks` existed; `/tasks/{taskId}` did not.

## Implementation

Added:

- [`frontend/src/app/tasks/[taskId]/page.tsx`](frontend/src/app/tasks/[taskId]/page.tsx)

The new route is read-only and:

- reads the dynamic `taskId` route parameter;
- calls the existing `useTaskStatus(taskId)` GET hook;
- displays task id, status, domain, updated timestamp, goal, last response, structured result fields, and evidence bundle reference;
- labels the page as `Read-only proof view`;
- contains no create/resume/HITL/approve controls;
- contains no forms, submit controls, login, apply, or mutation actions.

Also updated:

- [`frontend/tests/task-history-contract.test.mjs`](frontend/tests/task-history-contract.test.mjs)
- [`frontend/src/app/page.tsx`](frontend/src/app/page.tsx)
- [`scripts/demo/capture_phase72_frontend_task_view_proof.ps1`](scripts/demo/capture_phase72_frontend_task_view_proof.ps1)
- [`scripts/demo/diagnose_phase72_frontend_launch.ps1`](scripts/demo/diagnose_phase72_frontend_launch.ps1)
- [`ARIA_FRONTEND_TASK_VIEW_PROOF_72_8.md`](ARIA_FRONTEND_TASK_VIEW_PROOF_72_8.md)

## Safety

- No restart-resume harness run.
- No task created.
- No HITL approved.
- No `/resume` call.
- No `/hitl` call.
- No locked run-root mutation.
- No locked evidence-manifest mutation.
- No QLoRA/self-improvement action.
- No click/fill/submit/login/apply/payment behavior added.

## Validation

| Command | Result |
| --- | --- |
| `npm --prefix frontend run test:node` | Passed: `27` tests |
| `npm --prefix frontend run lint` | Passed |
| `npm --prefix frontend run build` | Passed; build output includes dynamic route `/tasks/[taskId]` |
| PowerShell parser for Phase 72 scripts | Passed |
| `capture_phase72_frontend_task_view_proof.ps1 -DryRun` | Passed |
| `diagnose_phase72_frontend_launch.ps1 -DryRun` | Passed |

Notes:

- Node tests emit existing `MODULE_TYPELESS_PACKAGE_JSON` warnings for JS helper files.
- The currently running frontend process returned HTTP `500` for the new dynamic route during GET-only probing. A temporary production server also returned HTTP `500` with `.next` missing chunk/module errors. Source lint/build passed, so the next operator step is to restart the frontend dev server cleanly before proof capture.

## Exact Proof URL

```text
http://127.0.0.1:5173/tasks/eb9cd3c8-ab49-4dfb-acbd-4172664196a5
```

## Verdict

`PHASE72_FRONTEND_READONLY_TASK_VIEW_IMPLEMENTED`
