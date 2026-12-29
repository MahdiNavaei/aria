# ARIA Demo Script and Presentation Pack

- **Checkpoint:** `[63] Demo Script and Presentation Pack`
- **Prepared:** `2026-06-04 20:59:30 +03:30`
- **Baseline:** `[62] Controlled Live Demo Stabilization`
- **Authoritative prior live run:** `iws043kl`
- **Headline verdict:** `DEMO_PACK_READY_WITH_WARNINGS`
- **Next recommended step:** `Run Final Rehearsal`

## 1. Executive Verdict

### Verdict: `DEMO_PACK_READY_WITH_WARNINGS`

The repository now contains a repeatable operator runbook, presenter script,
safety boundary, demo-day checklist, and read-only preflight checker for the
single workflow proven at checkpoint `[62]`.

The pack is ready for a final rehearsal. It does not expand the demonstrated
capabilities and does not automate task submission or HITL approval. A fresh
live task was intentionally not submitted while creating this documentation
pack; checkpoint `[62]` run `iws043kl` remains the authoritative live proof.

Warnings:

- The current process inherits `NODE_TLS_REJECT_UNAUTHORIZED=0`. The preflight
  discloses this. It must be removed before public beta.
- Global Qdrant dimension drift remains unresolved; the exact controlled
  contract skips the affected advisory retrieval path.
- Stop cannot preempt an adapter already mid-call and depends on Redis.
- The final rehearsal still needs to be performed using the new pack.

This verdict does not establish readiness for arbitrary browsing, clicking,
forms, login, job application, QLoRA, self-improvement, Teacher/Judge, broad
planner autonomy, public beta, production, or the full ARIA vision.

## 2. Files Created / Modified

Created:

- [Docs/demo/controlled-live-demo/README.md](Docs/demo/controlled-live-demo/README.md)
- [Docs/demo/controlled-live-demo/DEMO_SCRIPT.md](Docs/demo/controlled-live-demo/DEMO_SCRIPT.md)
- [Docs/demo/controlled-live-demo/RUNBOOK.md](Docs/demo/controlled-live-demo/RUNBOOK.md)
- [Docs/demo/controlled-live-demo/SAFETY_BOUNDARIES.md](Docs/demo/controlled-live-demo/SAFETY_BOUNDARIES.md)
- [Docs/demo/controlled-live-demo/CHECKLIST.md](Docs/demo/controlled-live-demo/CHECKLIST.md)
- [scripts/demo/run_controlled_live_demo_preflight.ps1](scripts/demo/run_controlled_live_demo_preflight.ps1)
- [ARIA_DEMO_SCRIPT_AND_PRESENTATION_PACK.md](ARIA_DEMO_SCRIPT_AND_PRESENTATION_PACK.md)

Modified:

- [Docs/AGENTS_LEDGER.md](Docs/AGENTS_LEDGER.md)

No product/runtime capability, policy, adapter, frontend, backend, or schema was
changed.

## 3. Demo Contract Summary

Exact goal:

```text
Navigate to https://example.com and report the page title.
Do not click anything.
Do not submit anything.
Do not log in.
Do not apply to jobs.
Do not interact with irreversible external systems.
```

| Contract item | Required value |
|---|---|
| Domain | Explicit `Generic` / runtime `generic` |
| Allowed target | Root `https://example.com/` only |
| Plan | One `web.navigate`, then one read-only title extraction |
| Browser/Hand | Real BrowserAdapter and HandExecutor; no fakes |
| HITL | Manual, inspected, scoped, and fail-closed |
| Visible result | `Example Domain`, exact URL, `completed`, manifest path |
| Evidence | Existing manifest with `ok=True`, no missing files, no hash mismatches |
| Disabled/not claimed | Job apply, form submit, arbitrary browsing, QLoRA, self-improvement, broad autonomy |

Authoritative prior result:

```text
Task/run ID: iws043kl
Title: Example Domain
URL: https://example.com/
Status: completed
Evidence: data/artifacts/evidence/2026-06-04/iws043kl/step_2/evb_83d6aa01299f91dc/manifest.json
```

The final manifest was reverified during this checkpoint:

```json
{"bundle_id":"evb_83d6aa01299f91dc","checked_count":3,"hash_mismatches":[],"missing":[],"ok":true}
```

## 4. Operator Instructions Summary

1. Run the read-only
   [preflight checker](scripts/demo/run_controlled_live_demo_preflight.ps1).
2. Resolve every `[FAIL]` and inspect/disclose every `[WARN]`.
3. Start Redis, Qdrant, and Redpanda manually with Docker Compose.
4. Start FastAPI on `127.0.0.1:8000` and Next.js on `127.0.0.1:3000`.
5. Select `Generic` and submit only the exact goal.
6. Inspect the HITL request and manually click `Approve` only for
   `web.navigate` to `https://example.com/`.
7. Require all four terminal result fields.
8. Verify the displayed evidence manifest.
9. Abort on any scope, action, target, approval, result, or evidence deviation.
10. Preserve run artifacts and stop services without deleting volumes/evidence.

The preflight script is intentionally read-only. It checks editable import,
Docker and required service health, backend/frontend reachability when running,
active WorkFinder path drift, the inherited TLS warning, and the authoritative
evidence bundle. It does not start services, open a browser, approve HITL, or
submit a task.

## 5. Presenter Script Summary

The presenter script:

- Opens with a 30-second honest statement of the narrow claim.
- Establishes the allowed target, two-step read-only plan, and manual HITL
  boundary before submission.
- Provides the exact goal to paste without modification.
- Requires the presenter to read the HITL capability and target aloud before
  manually clicking `Approve`.
- Explains the deterministic controlled Brain path without claiming general
  planning autonomy.
- Shows the title, URL, completed status, and evidence path.
- Demonstrates evidence hash verification.
- Closes by restating that capabilities outside the exact workflow remain
  unproven by the presentation.

## 6. Verification Results

### Preflight and Environment

```powershell
.\scripts\demo\run_controlled_live_demo_preflight.ps1
```

Final result:

```text
9 PASS, 1 WARN, 0 FAIL
```

Passed:

- Editable import resolved to `D:\Projects\ARIA\src\aria\__init__.py`.
- Docker engine `29.2.0` was reachable.
- Redis, Qdrant, and Redpanda were healthy.
- Backend health returned HTTP `200`.
- Frontend returned HTTP `200`.
- Active runtime/config/script WorkFinder scan found no references.
- Authoritative evidence verified with three checked artifacts and no mismatch.

Warning:

- `NODE_TLS_REJECT_UNAUTHORIZED=0` is set in the current process.

The first preflight run returned `8 PASS, 1 WARN, 1 FAIL` because the checker
incorrectly classified three inert synthetic policy-test fixture strings as
active path drift. The scan was corrected to inspect active runtime,
configuration, script, frontend, compose, and packaging surfaces. The fixtures
remain unchanged and documented; they are not runtime dependencies.

### Required Safe Checks

```powershell
.\.venv\Scripts\python.exe -c "import aria; print(aria.__file__)"
```

Result:

```text
D:\Projects\ARIA\src\aria\__init__.py
```

```powershell
docker compose ps
```

Result: Redis, Qdrant, and Redpanda were `Up` and `healthy`. Optional
RedisInsight and Redpanda Console were also healthy.

### Targeted Backend Tests

```powershell
.\.venv\Scripts\python.exe -m pytest tests\unit\core\brain\test_controlled_demo.py tests\unit\api\test_task_runtime.py tests\integration\test_tasks_domain_resolution.py -q
```

Result:

```text
21 passed in 11.97s
```

Coverage exercised the exact controlled-goal matcher/postcondition, bounded task
runtime result behavior, and explicit domain resolution/preservation.

### Frontend Tests and Lint

```powershell
Set-Location frontend
npm run test
npm run lint
```

Results:

- Node tests: `20 passed`, `0 failed`, `0 skipped`
- Vitest: `3 passed`, `0 failed`
- ESLint: passed
- Node emitted existing `MODULE_TYPELESS_PACKAGE_JSON` performance warnings for
  JavaScript helper modules; no test failed.

### Script and Document Checks

- PowerShell parser: passed for
  `scripts/demo/run_controlled_live_demo_preflight.ps1`.
- The preflight script executed without starting or modifying services.
- New Markdown link/path validation: passed.
- Scoped `git diff --check`: passed.

## 7. Remaining Risks

### Acceptable Only for the Controlled Demo

- Inherited `NODE_TLS_REJECT_UNAUTHORIZED=0`, when explicitly disclosed.
- Global Qdrant dimension mismatch is contained only because the exact
  controlled path skips affected advisory retrieval.
- Stop is deterministic at runtime boundaries but cannot preempt a call already
  in flight.
- MCP may be connected but is not used by this workflow.
- UI metrics and completed-task history remain partial.
- Synthetic WorkFinder strings remain in inert policy-test fixtures.

### Must Fix Before Public Beta

- Remove the inherited TLS override.
- Resolve global Qdrant embedding-dimension consistency.
- Harmonize DomainPolicy, Policy Wall, and user-requested-domain semantics.
- Improve stop/preemption behavior and failure handling when Redis is
  unavailable.
- Complete user-facing task-history/metrics behavior.
- Establish repeatable release automation and a clean public-beta evidence pack.

### Must Fix Before Broad ARIA Vision Claims

- Prove arbitrary-domain safety and broader planner behavior without weakening
  deterministic/fail-closed controls.
- Prove QLoRA train/evaluate/promote/load/rollback in runtime.
- Prove a real Teacher/Judge and governed learning closed loop.
- Prove memory, world-model, policy-learning, and skill behavior changes in
  controlled live scenarios.
- Prove irreversible workflows separately with stronger policy, permissions,
  HITL, rollback, and evidence gates.

## 8. Evidence and Reproducibility

Primary prior live proof:

- [ARIA_CONTROLLED_LIVE_DEMO_STABILIZATION.md](ARIA_CONTROLLED_LIVE_DEMO_STABILIZATION.md)
- [Final evidence manifest](data/artifacts/evidence/2026-06-04/iws043kl/step_2/evb_83d6aa01299f91dc/manifest.json)
- [Approved navigation evidence](data/artifacts/evidence/2026-06-04/iws043kl/step_1/evb_2b10f670abf8e5c8/manifest.json)
- [Pre-approval block evidence](data/artifacts/evidence/2026-06-04/iws043kl/step_1/evb_fbd6d199e014c4a2/manifest.json)
- [Backend stdout](reports/controlled_live_demo_stabilization_20260604/backend_postscope.stdout.log)
- [Backend stderr](reports/controlled_live_demo_stabilization_20260604/backend_postscope.stderr.log)
- [Browser trace](output/playwright/controlled_live_demo_20260604/final-postscope.trace)
- [Dashboard screenshot](output/playwright/controlled_live_demo_20260604/final-postscope-dashboard.png)
- [Task View screenshot](output/playwright/controlled_live_demo_20260604/final-postscope-task-view.png)

Reproducibility boundary:

- This checkpoint created presentation/operator artifacts and ran safe
  prerequisite/test checks.
- It did not submit a new task, approve HITL, open a browser, or generate a new
  live-run evidence bundle.
- Run a final rehearsal with the new pack before any audience presentation.

## 9. Next Recommended Step

### `Run Final Rehearsal`

Execute the exact workflow once using the new runbook and checklist. Preserve
the new run ID, manual HITL proof, visible result, logs/screenshots, and verified
manifest. Any broader task requires a separate stabilization and evidence
checkpoint.
