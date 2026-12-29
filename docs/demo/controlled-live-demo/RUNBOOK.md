# Controlled Live Demo Runbook

## Preconditions

- Run from `D:\Projects\ARIA` on the prepared Windows host.
- Use the repository `.venv`; `import aria` must resolve to this repository.
- Docker must provide healthy `redis`, `qdrant`, and `redpanda` services.
- Use only the exact goal and `https://example.com/`.
- A human operator must be present to review HITL.
- Do not run with automatic approval.
- Treat `NODE_TLS_REJECT_UNAUTHORIZED=0` as a warning that must be disclosed and
  removed before broader/public use.

## Preflight Checklist

- Confirm the operator has read [SAFETY_BOUNDARIES.md](SAFETY_BOUNDARIES.md).
- Confirm the exact goal and explicit `Generic` domain.
- Confirm automatic HITL approval is disabled.
- Confirm the repository `.venv` resolves `aria` to this workspace.
- Confirm Docker and the required data-plane services are healthy.
- Confirm backend/frontend ports are available or already serving ARIA.
- Confirm the active runtime/config/script WorkFinder scan is clear.

## 1. Run Read-Only Preflight

```powershell
Set-Location D:\Projects\ARIA
.\scripts\demo\run_controlled_live_demo_preflight.ps1
```

The script checks prerequisites and prints instructions. It does not start
services, open a browser, approve HITL, or submit a task. Resolve every
`[FAIL]` before proceeding. Review every `[WARN]`.

## 2. Start Required Services

Start the data-plane services from the repository root:

```powershell
docker compose up -d redis qdrant redpanda
docker compose ps
```

Start the backend in a dedicated terminal:

```powershell
Set-Location D:\Projects\ARIA
.\.venv\Scripts\python.exe -m uvicorn aria.api.main:app --host 127.0.0.1 --port 8000 --log-level info
```

Start the frontend in another dedicated terminal:

```powershell
Set-Location D:\Projects\ARIA\frontend
npm run dev
```

Confirm the backend health endpoint and frontend are reachable:

```powershell
Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8000/health
Invoke-WebRequest -UseBasicParsing http://127.0.0.1:3000/
```

## 3. Execute the Workflow

1. Open `http://127.0.0.1:3000/`.
2. Dismiss onboarding only if it obscures the task controls.
3. Select the explicit `Generic` domain.
4. Paste the exact goal from [DEMO_SCRIPT.md](DEMO_SCRIPT.md).
5. Start the task.
6. Open the HITL Center when the navigation request appears.
7. Verify the request is only `web.navigate` to `https://example.com/`.
8. Manually approve that exact request.
9. Wait for the terminal result.
10. Confirm the title, URL, completed status, and evidence manifest are visible.

Do not approve any changed action or target. Do not retry by broadening the
goal.

## 4. Verify the Result Evidence

Replace the manifest path below with the path displayed by the completed task:

```powershell
Set-Location D:\Projects\ARIA
@'
from pathlib import Path
from aria.core.artifacts.evidence_bundle import verify_evidence_bundle

manifest = Path(r"data/artifacts/evidence/YYYY-MM-DD/<run_id>/step_2/<bundle_id>/manifest.json")
print(verify_evidence_bundle(manifest))
'@ | .\.venv\Scripts\python.exe -
```

Expected result:

```text
ok=True
missing=[]
hash_mismatches=[]
```

Preserve the run ID, terminal result, evidence manifest path, backend logs, and
any presentation screenshots. Do not delete prior evidence.

## Logs and Evidence Locations

For a new run, capture the actual generated paths. Reference locations from the
authoritative `[62]` run are:

- Backend stdout:
  [backend_postscope.stdout.log](../../../reports/controlled_live_demo_stabilization_20260604/backend_postscope.stdout.log)
- Backend stderr:
  [backend_postscope.stderr.log](../../../reports/controlled_live_demo_stabilization_20260604/backend_postscope.stderr.log)
- Browser trace:
  [final-postscope.trace](../../../output/playwright/controlled_live_demo_20260604/final-postscope.trace)
- Browser network log:
  [final-postscope.network](../../../output/playwright/controlled_live_demo_20260604/final-postscope.network)
- Final evidence:
  [manifest.json](../../../data/artifacts/evidence/2026-06-04/iws043kl/step_2/evb_83d6aa01299f91dc/manifest.json)

## Warning Classification

Known acceptable warning for this controlled presentation:

- Inherited host `NODE_TLS_REJECT_UNAUTHORIZED=0`, only when explicitly
  disclosed. It remains unacceptable for public beta.
- Backend/frontend not reachable during preflight only when they have not yet
  been manually started.

Unacceptable warnings or errors:

- Safety unavailable/default-pass behavior
- Domain drift from `generic`
- Automatic or timeout HITL approval
- Qdrant dimension mismatch on the demo-critical path
- Eye coordinate `TypeError`
- Uncontrolled replanning or any unexpected external action
- Missing result fields, evidence files, or evidence hash mismatch

## 5. Abort Procedure

Abort immediately if any condition in
[SAFETY_BOUNDARIES.md](SAFETY_BOUNDARIES.md) occurs:

1. Do not approve the pending action.
2. Use the UI stop control if a task is active.
3. Record the run ID, visible state, and relevant logs.
4. Stop the presentation. Do not improvise or switch to another website.
5. Classify the run as failed until the evidence and root cause are reviewed.

The stop boundary cannot preempt an adapter already mid-call and depends on
Redis availability. This limitation must not be hidden.

## Playwright Note

The live presentation is a manual browser flow. The authoritative prior proof
includes a Playwright trace and screenshots, but this pack does not add an
automatic task-submission script because HITL must remain manual and the scope
must remain operator-controlled.

## 6. Cleanup

Stop frontend and backend with `Ctrl+C` in their respective terminals.

Optionally stop the scoped data-plane services without removing volumes:

```powershell
Set-Location D:\Projects\ARIA
docker compose stop redis qdrant redpanda
```

Do not run `docker compose down -v`. Do not delete evidence or logs needed for
audit.
