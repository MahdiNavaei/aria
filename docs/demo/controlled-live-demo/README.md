# ARIA Controlled Live Demo Pack

This pack presents the single live workflow proven at checkpoint `[62]`:

```text
Navigate to https://example.com and report the page title.
Do not click anything.
Do not submit anything.
Do not log in.
Do not apply to jobs.
Do not interact with irreversible external systems.
```

The supported target is only `https://example.com/`. The presentation must use
the explicit `Generic` domain and manual HITL approval. It must not be described
as proof of broad ARIA autonomy or public-production readiness.

## What This Demo Proves

- A user can start the exact task from the Next.js UI.
- The FastAPI/WebSocket runtime can carry it through the Brain graph.
- A deterministic controlled PlannerNode/ReasonerNode path can invoke real Eye,
  HandExecutor, and BrowserAdapter behavior.
- Policy/Safety checks pause the navigation for explicit human approval.
- The terminal title, URL, status, and evidence path remain visible.
- The final evidence bundle can be hash-verified.

It does not prove arbitrary browsing, clicking, forms, login, job application,
desktop automation, QLoRA runtime use, self-improvement, Teacher/Judge, broad
planner autonomy, or public-production readiness.

## Pack Index

| Document | Purpose |
|---|---|
| [DEMO_SCRIPT.md](DEMO_SCRIPT.md) | Presenter narration and live interaction sequence |
| [RUNBOOK.md](RUNBOOK.md) | Operator setup, execution, evidence verification, and cleanup |
| [SAFETY_BOUNDARIES.md](SAFETY_BOUNDARIES.md) | Allowed scope, forbidden actions, and abort conditions |
| [CHECKLIST.md](CHECKLIST.md) | Rehearsal and presentation checklist |
| [Preflight script](../../../scripts/demo/run_controlled_live_demo_preflight.ps1) | Read-only prerequisite and environment checker |

## Authoritative Prior Proof

- Run ID: `iws043kl`
- Result: `Example Domain`, `https://example.com/`, `completed`
- Primary report:
  [ARIA_CONTROLLED_LIVE_DEMO_STABILIZATION.md](../../../ARIA_CONTROLLED_LIVE_DEMO_STABILIZATION.md)
- Final result evidence:
  [manifest.json](../../../data/artifacts/evidence/2026-06-04/iws043kl/step_2/evb_83d6aa01299f91dc/manifest.json)
- UI proof:
  [Task View](../../../output/playwright/controlled_live_demo_20260604/final-postscope-task-view.png) and
  [Dashboard](../../../output/playwright/controlled_live_demo_20260604/final-postscope-dashboard.png)
- Browser trace:
  [final-postscope.trace](../../../output/playwright/controlled_live_demo_20260604/final-postscope.trace)

## Supported Claims

| Capability | Honest presentation claim |
|---|---|
| UI/API/WebSocket | The UI can start the exact task, show HITL, and retain a bounded terminal result. |
| Brain | The Brain graph runs, but the exact demo uses a deterministic two-step controlled plan. |
| Eye | Eye observes the real browser state after navigation. |
| Hand | Real HandExecutor and BrowserAdapter perform one navigation and one title read. |
| Policy Wall / SafetyGate | Safety checks remain active and the navigation requires manual approval. |
| HITL | A human must explicitly approve the scoped navigation; timeout remains fail-closed. |
| Evidence | The final Hand evidence bundle can be hash-verified. |
| Memory / QLoRA / Teacher-Judge | Not used or claimed in this demo. |
| MCP | May be connected, but is not required or selected for the browser workflow. |

## Quick Run

Prerequisites: repository `.venv`, Docker, healthy Redis/Qdrant/Redpanda,
backend and frontend dependencies, and a human HITL operator.

```powershell
Set-Location D:\Projects\ARIA
.\scripts\demo\run_controlled_live_demo_preflight.ps1
docker compose up -d redis qdrant redpanda
.\.venv\Scripts\python.exe -m uvicorn aria.api.main:app --host 127.0.0.1 --port 8000 --log-level info
```

In a second terminal:

```powershell
Set-Location D:\Projects\ARIA\frontend
npm run dev
```

Then open `http://127.0.0.1:3000/`, select `Generic`, submit only the exact goal,
inspect the HITL request, and manually click `Approve` only when it is
`web.navigate` to `https://example.com/`.

Expected UI result:

```text
Title: Example Domain
URL: https://example.com/
Status: completed
Evidence: data/artifacts/evidence/YYYY-MM-DD/<run_id>/step_2/<bundle_id>/manifest.json
```

Use [RUNBOOK.md](RUNBOOK.md) for evidence verification, detailed startup,
troubleshooting, and cleanup. The minimum cleanup is `Ctrl+C` for backend and
frontend; optionally use `docker compose stop redis qdrant redpanda`. Never
remove evidence or Docker volumes as part of demo cleanup.

## Troubleshooting

| Symptom | Required response |
|---|---|
| Preflight reports `[FAIL]` | Stop and resolve it before starting. |
| Backend/frontend reports `[WARN]` because it is not running | Start it manually, then rerun preflight. |
| TLS environment warning | Disclose it for the controlled demo; remove it before public use. |
| HITL action/target differs | Do not approve; abort the run. |
| Result fields or evidence are missing | Classify the run as failed. |
| Evidence hash verification fails | Stop; do not claim completion. |

## Presentation Rule

If the exact task, explicit `Generic` domain, target URL, manual approval, result
fields, or evidence verification differs from this contract, stop the
presentation and record the run as failed. Do not improvise a broader task.
