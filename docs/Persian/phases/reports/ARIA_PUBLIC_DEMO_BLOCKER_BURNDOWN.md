# ARIA Public Demo Blocker Burn-down

- **Baseline:** checkpoint `[60] User-Presentable Demo Verified`
- **Audit date:** 2026-06-04, Asia/Tehran (`+03:30`)
- **Selected safe workflow:** UI goal to navigate to `https://example.com` and report the page title without clicking or submitting
- **Safety boundary:** no job application, form submission, irreversible external action, or fake browser/Hand adapter
- **Headline verdict:** `NO-GO_BROWSER_WORKFLOW_NOT_READY`
- **Next recommended step:** `proceed to Controlled Live Demo Stabilization`

## 1. Executive Verdict

### Verdict: `NO-GO_BROWSER_WORKFLOW_NOT_READY`

The blockers from checkpoint `[60]` are now substantially narrower:

- Default editable-install imports work from the repository and an unrelated working directory.
- Required Docker data-plane services are running and healthy.
- Backend, frontend, WebSocket, HITL APIs, Policy Wall, real BrowserAdapter, real HandExecutor, and evidence-bundle verification all ran.
- A real UI-triggered Brain workflow reached `https://example.com`, produced a successful `web.navigate` evidence bundle containing the title `Example Domain`, and eventually reached task status `completed`.
- API startup no longer requests embedding warmup, and a measured `import aria.api.main` loaded no `transformers`, `sentence_transformers`, `huggingface_hub`, `peft`, or `trl` modules.
- A safety-critical frontend defect was found and fixed: HITL timeout no longer auto-submits `approve`.

The selected path is still not ready to present as a controlled live user demo because:

1. The successful full workflow ran before the HITL fail-closed frontend fix was deployed; the exact path has not been rerun post-fix with all approvals performed manually.
2. UI domain `Generic` was executed by Brain as `job_apply`.
3. The final extraction step generated failure evidence (`element_not_found`) and later a `web.navigate` risk request, while Brain still normalized the session to `completed`.
4. The Task View did not retain or present the final page-title result after completion.
5. Runtime logs recorded a Qdrant vector-dimension mismatch, an unavailable ETAC safety gate that defaulted to pass, resume-directive mismatch/replanning, and a stop request that was accepted but did not prevent completion.

**Practical classification:** engineering-supervised live smoke is proven; a user-presentable controlled live demo remains blocked by the exact workflow/result contract.

## 2. Blocker Burn-down Table

| Blocker | Initial status from `[60]` | Action taken | Current status | Evidence | Remaining work |
|---|---|---|---|---|---|
| Docker/Redis/Qdrant unavailable | Blocking | Started Redis, Qdrant, and Redpanda with Compose; ran direct health checks | **Done** | `docker compose ps`; Redis `PONG`; Qdrant `healthz check passed`; Redpanda `{"status":"ready"}` | Keep preflight in canonical demo startup |
| No live frontend/browser workflow verified | Blocking | Built/started frontend; used Playwright CLI; ran real UI goal, WebSocket, Brain, Eye, Hand, and HITL | **Partial / blocking** | [backend.stdout.log](reports/public_demo_blocker_burndown_20260604/backend.stdout.log), [aria-ui-hitl-decision.png](output/playwright/aria-ui-hitl-decision.png) | Fix domain/result semantics and rerun post-HITL hardening |
| Default `.venv` import fails | Blocking | Restricted setuptools discovery to `src/aria*`; reinstalled editable package | **Done** | `pip show aria` reports editable location `D:\Projects\ARIA`; imports resolve to `D:\Projects\ARIA\src\aria\__init__.py` | Preserve packaging test in CI |
| WorkFinder path drift | Blocking/ambiguous | Fixed active scripts/output naming; classified historical and synthetic-test references | **Done for active runtime** | Active non-document runtime/config/script scan returned no references | Historical reports/evidence remain intentionally unchanged |
| Unexpected HF initialization | Blocking/ambiguous | Disabled startup embedding warmup; measured import modules and startup logs | **Done for startup model initialization; residual import cost** | `transformers=0`, `sentence_transformers=0`, `huggingface_hub=0`; `torch=712`, `mem0=50` modules | Lazy-load Torch/Mem0 to reduce import cost; bound task-time model initialization |
| Docker-gated E2E skipped | Blocking | Ran real browser/domain-guard/HITL/MCP browser tests with Docker available | **Done** | Real browser/domain guard/HITL passed; MCP browser passed standalone | Stabilize combined-run skip behavior |
| Public demo not safe to claim | Blocking | Ran real path, found unsafe UI auto-approval, fixed it, and added guard tests | **Still blocking** | [hitl-decision-card.tsx](frontend/src/components/organisms/hitl-decision-card.tsx), [hitl-safety-contract.test.mjs](frontend/tests/hitl-safety-contract.test.mjs) | Post-fix full live rerun and user-visible result proof |

## 3. Import / Packaging Result

### Root Cause

The editable installation was stale and pointed at `D:\Projects\WorkFinder`. New editable builds also stalled because setuptools discovery scanned both `src` and the large `vendor` tree.

### Fix

[pyproject.toml](pyproject.toml) now discovers only `aria*` under `src`:

```toml
[tool.setuptools.packages.find]
where = ["src"]
include = ["aria*"]
```

### Verification

```powershell
.\.venv\Scripts\python.exe -m pip install --no-deps --no-build-isolation -e .
.\.venv\Scripts\python.exe -m pip show aria
.\.venv\Scripts\python.exe -c "import aria; print(aria.__file__)"
Push-Location C:\Users\paran
D:\Projects\ARIA\.venv\Scripts\python.exe -c "import aria; print(aria.__file__)"
Pop-Location
```

Results:

- Editable install passed in approximately 19 seconds.
- `pip show aria` reports `Editable project location: D:\Projects\ARIA`.
- Both import checks resolved to `D:\Projects\ARIA\src\aria\__init__.py`.
- No manual `PYTHONPATH` was required.

## 4. Path Drift Result

| Classification | References | Action / result |
|---|---|---|
| Active runtime/config/scripts | Previous hardcoded WorkFinder path in [generate_aria_codebase_report.py](scripts/generate_aria_codebase_report.py); WorkFinder output folder in [run_windows_real_world_scenarios.py](scripts/e2e/run_windows_real_world_scenarios.py) | Fixed; active non-document scan found no WorkFinder dependency |
| Active product output labels | WorkFinder text report title in [reports.py](src/aria/core/outcomes/reports.py) | Changed to ARIA; tests updated |
| Synthetic policy-test fixtures | [test_policy_engine.py](tests/unit/core/policy_wall/test_policy_engine.py), [test_phase4_replay_cannot_bypass_policy.py](tests/integration/test_phase4_replay_cannot_bypass_policy.py), [test_phase4_eye_to_hand_firewall_safe_path.py](tests/integration/test_phase4_eye_to_hand_firewall_safe_path.py) | Left unchanged; values are inert fixture metadata, not runtime dependencies |
| Historical reports/evidence | Root phase reports, prior audits, `outputs/`, `artifacts/`, `evals/results/`, QLoRA metadata, ledger history | Left as historical evidence; not rewritten |

Acceptance result: **no active runtime/config/script path depends on WorkFinder**. Historical evidence remains reproducibility metadata and must not be interpreted as the current workspace.

## 5. Docker / Data-Plane Result

### Commands

```powershell
docker --version
docker compose version
docker compose ps
docker compose up -d redis qdrant redpanda
docker compose ps
docker exec aria-redis redis-cli ping
Invoke-RestMethod http://127.0.0.1:6333/healthz
Invoke-RestMethod http://127.0.0.1:9644/v1/status/ready
```

### Results

| Component | Version / endpoint | Status |
|---|---|---|
| Docker Engine | `29.2.0` | Available |
| Docker Compose | `v5.0.2` | Available |
| Redis | `redis:7.2-alpine`, `127.0.0.1:6379` | Healthy; `PONG` |
| Qdrant | `qdrant/qdrant:v1.16.2`, `127.0.0.1:6333` | Healthy; `healthz check passed` |
| Redpanda/Kafka | `redpandadata/redpanda:v24.1.1`, `127.0.0.1:9092/9644` | Healthy; status `ready` |

Required data-plane services were healthy at final verification.

## 6. Hugging Face / Model Initialization Result

### Startup Change

[config/llm.yaml](config/llm.yaml) changed startup warmup from `include_embedding: true` to `include_embedding: false`.

Backend startup logged:

```text
Startup LLM warmup scheduled block_startup=False include_embedding=False include_stt=False
Warmup run started include_embedding=False include_semantic_mem0=False
```

### Measured API Import

```powershell
@'
import sys, time
started=time.perf_counter()
import aria.api.main
elapsed=time.perf_counter()-started
# Count loaded module families...
'@ | .\.venv\Scripts\python.exe -
```

Result:

| Module family | Loaded module count |
|---|---:|
| `transformers` | 0 |
| `sentence_transformers` | 0 |
| `huggingface_hub` | 0 |
| `peft` | 0 |
| `trl` | 0 |
| `torch` | 712 |
| `mem0` | 50 |

Import elapsed time was `8.717s`. No HF model runtime initialized on import, but Torch and Mem0 are still imported eagerly through memory/voice modules and remain a startup-performance concern.

### Task-Time Behavior

- The live workflow retrieved six prior lessons and initialized semantic-memory/embedding behavior on demand.
- Weight-loading output occurred during the task, not API startup.
- QLoRA worker remained `idle`; four queued items were visible; QLoRA was not used by the demo.
- Runtime policy lookup logged a Qdrant dimension mismatch: expected `1536`, received `1024`.
- Final `/health/ready` returned HTTP `200` with overall status `degraded` because the `aria-brain` Ollama probe timed out while warming; Redis and Kafka remained healthy.

## 7. Backend Smoke Result

### Canonical Start

```powershell
.\.venv\Scripts\python.exe -m uvicorn aria.api.main:app --host 127.0.0.1 --port 8000 --log-level info
```

Logs:

- [backend.stdout.log](reports/public_demo_blocker_burndown_20260604/backend.stdout.log)
- [backend.stderr.log](reports/public_demo_blocker_burndown_20260604/backend.stderr.log)

### Endpoint Results

| Endpoint | Result | Notes |
|---|---|---|
| `/` | HTTP 200 | `{"name":"ARIA API","version":"0.1.0"}` |
| `/health/` | HTTP 200 | `ok` |
| `/health/live` | HTTP 200 | `alive` |
| `/health/ready` | HTTP 200 | Initially healthy; final probe degraded due Ollama warmup timeout |
| `/api/jobs/?limit=1` | HTTP 200 | Empty job collection |
| `/api/tasks/` | HTTP 200 | Safe task creation with `auto_execute=false` |
| `/api/tasks/sh5fn1vi` | HTTP 200 | Final status `completed` |
| `/api/hitl/pending_count` | HTTP 200 | Final count `0` |
| `/api/hitl/latest_pending` | HTTP 200 | Final pending `null` |
| `ws://127.0.0.1:8000/ws/session/demo-audit-live` | Connected | Live WebSocket smoke passed |

### Contract Verification

```powershell
.\.venv\Scripts\python.exe scripts/ci/check_phase9_contracts.py
```

Result: `pass: true`; required OpenAPI paths and frontend consumer contracts matched.

### Backend Limitations

- An accepted `/api/tasks/sh5fn1vi/stop` request did not prevent Brain from completing approximately ten seconds later.
- Task state API exposed only status/HITL metadata, not a durable final response.
- WebSocket logs include a legacy-handler deprecation warning.
- ETAC routing logged `Safety gate unavailable ... defaulting to pass`.

## 8. Frontend Smoke Result

### Commands and Results

```powershell
cd frontend
npm install
npm run lint
npm run test
npm run build
npm audit
npm run start -- -p 3000
```

| Check | Result |
|---|---|
| `npm install` | Passed |
| ESLint | Passed |
| Native Node tests | `18 passed, 0 failed` |
| Vitest | `3 passed, 0 failed` |
| Next.js production build | Passed; 13 static pages generated |
| Live frontend `/` | HTTP 200 |
| Frontend-proxied HITL API | HTTP 200 |
| Final Playwright browser console | `0 errors, 0 warnings` |
| `npm audit` | 9 vulnerabilities: 1 low, 4 moderate, 4 high |

### Demo-Critical Frontend Hardening

- Added a repeatable frontend test command in [package.json](frontend/package.json).
- Added [vitest.config.mts](frontend/vitest.config.mts).
- Removed unsafe HITL timeout auto-approval from [hitl-decision-card.tsx](frontend/src/components/organisms/hitl-decision-card.tsx).
- Preserved the backend-provided HITL timeout through [timeout.ts](frontend/src/lib/hitl/timeout.ts) and [use-hitl-pending.ts](frontend/src/hooks/use-hitl-pending.ts).
- Added fail-closed guard coverage in [hitl-safety-contract.test.mjs](frontend/tests/hitl-safety-contract.test.mjs).
- Added the existing ARIA logo as favicon metadata in [layout.tsx](frontend/src/app/layout.tsx), removing the prior `/favicon.ico` 404.

Final hardened frontend log: [frontend_hardened.stdout.log](reports/public_demo_blocker_burndown_20260604/frontend_hardened.stdout.log).

### Frontend Limitations

- `NODE_TLS_REJECT_UNAUTHORIZED=0` is set in the parent environment. npm/npx warned that TLS certificate verification is disabled. This was not introduced by the patch and must be removed before trusted release operations.
- Node emitted mixed-module-mode warnings for helper tests.
- After completion, Task View showed `No active task` and did not present the final title/result or run history.

## 9. Browser Workflow Smoke Result

### Workflow

```text
Navigate to https://example.com and report the page title.
Do not click or submit anything.
```

- Session/task ID: `sh5fn1vi`
- UI-selected domain: `Generic`
- Brain runtime domain observed in logs: `job_apply`
- Real adapter status: **real BrowserAdapter and real HandExecutor; no fake adapter**
- External side effect: safe page navigation/read only

### Capability Runtime Status

| Capability | Runtime status | Advisory / disabled | Evidence / notes |
|---|---|---|---|
| UI / API | Active | None | Real Start command, task polling, HITL Center, WebSocket |
| Brain graph | Active | None | Planning, observation, reasoning, execution, HITL, replanning, completion |
| PlannerNode | Active | None | Created two-step plans; retrieved six prior lessons |
| Eye / Observer | Active | None | Captured browser screenshots and observed `about:blank` then `https://example.com/` |
| Reasoner | Active | None | Triggered `reasoner_uncertainty`; final JSON parse fallback occurred |
| ExecutorNode | Active | None | Executed `web.navigate` and attempted `web.extract` |
| Hand / BrowserAdapter | Active | None | Real navigation reached `https://example.com/`; title `Example Domain` |
| HITL | Active | None after hardening | Pending index, banner, HITL Center, API response, resume all exercised |
| Policy Wall / sandbox | Active | None | Safe `example.com` allowlist aligned; policy/sandbox decisions recorded |
| Evidence pack | Active | None | Per-attempt manifests and hashes generated and verified |
| Memory read/write | Active | None | Six lessons retrieved; working memory cleared at completion |
| MCP | Connected but not used for browser action | Browser MCP selection ambiguous | Task bootstrap connected the `time` MCP server; direct Hand BrowserAdapter executed navigation |
| QLoRA | Not used | Experimental / idle | UI reported worker idle and queue pending |

### Timeline and Outcomes

1. **First UI run**
   - Start acknowledged through WebSocket.
   - Brain/Planner/Eye/Executor ran.
   - Real Hand reached a `risk_confirmation_required` HITL request.
   - No approval was submitted; request timed out after 300 seconds; task failed.

2. **Second UI run**
   - HITL pending index returned count `1`.
   - Dashboard banner and HITL Center displayed the live decision.
   - One approval was manually clicked in Playwright.
   - Real browser navigation reached `https://example.com/`.
   - Successful step-1 evidence recorded title `Example Domain`.
   - Additional reasoner/risk HITL requests occurred.
   - Audit discovered that the then-running frontend automatically approved at its locally clamped 60-second timer; this behavior was removed and guard-tested after the run.
   - A resume-directive mismatch forced deterministic replanning.
   - A stop request was accepted but Brain completed afterward.
   - Final task API status: `completed`.

### Why the Browser Workflow Remains NO-GO

- The exact full path was not rerun after removal of unsafe automatic approval.
- Generic-domain selection did not remain generic.
- The final `web.extract` step produced failure evidence; no successful final extraction bundle exists.
- Brain completion did not produce a retained user-visible final answer in Task View.
- The run was long, replan-heavy, and dependent on multiple HITL cycles.

## 10. Evidence Pack Validation

### Durable Evidence Bundles

| Bundle | Scope | Semantic status | Hash verification |
|---|---|---|---|
| [evb_80e7504de2ab20d7 manifest](data/artifacts/evidence/2026-06-04/public-demo-live-20260604-success/navigate-example/evb_80e7504de2ab20d7/manifest.json) | Standalone real Hand navigation success | Completed | `ok=true`, checked 3 |
| [evb_01d67a564e23371f manifest](data/artifacts/evidence/2026-06-04/public-demo-live-20260604/navigate-example/evb_01d67a564e23371f/manifest.json) | Standalone policy/HITL block | Failed as expected | `ok=true`, checked 2 |
| [evb_fb8482a83c6d2ae3 manifest](data/artifacts/evidence/2026-06-04/sh5fn1vi/step_1/evb_fb8482a83c6d2ae3/manifest.json) | Full UI run real navigation | Completed; title `Example Domain` | `ok=true`, checked 3 |
| [evb_2c5ba14cd0622304 manifest](data/artifacts/evidence/2026-06-04/sh5fn1vi/step_1/evb_2c5ba14cd0622304/manifest.json) | Full UI run step-1 HITL block | Failed / require human | `ok=true`, checked 4 |
| [evb_9e7d1c6499b4c90a manifest](data/artifacts/evidence/2026-06-04/sh5fn1vi/step_1/evb_9e7d1c6499b4c90a/manifest.json) | Full UI run repeated step-1 HITL block | Failed / require human | `ok=true`, checked 4 |
| [evb_34bcf20c79110dc5 manifest](data/artifacts/evidence/2026-06-04/sh5fn1vi/step_2/evb_34bcf20c79110dc5/manifest.json) | Full UI run extraction attempt | Failed; `element_not_found` | `ok=true`, checked 4 |
| [evb_9ad1301c2ee7bf95 manifest](data/artifacts/evidence/2026-06-04/sh5fn1vi/step_2/evb_9ad1301c2ee7bf95/manifest.json) | Full UI run step-2 risk block | Failed / require human | `ok=true`, checked 4 |

All checked manifests had no missing files and no hash mismatches.

### Evidence Limitations

- The standalone successful Hand bundle contains policy, sandbox, trust, redirect, URL, title, and result data, but no screenshot artifact.
- Redaction reports exist; successful standalone evidence reports minimal/foundation redaction rather than applied redaction.
- The full run has successful navigation evidence but no successful final extraction evidence.
- No secrets or PII were observed in inspected compact result payloads; this was a scoped inspection, not a complete DLP scan.

### UI / Runtime Evidence

- [aria-ui-hitl-pending.png](output/playwright/aria-ui-hitl-pending.png)
- [aria-ui-hitl-decision.png](output/playwright/aria-ui-hitl-decision.png)
- [aria-ui-task-completed.png](output/playwright/aria-ui-task-completed.png)
- [aria-ui-hardened-final.png](output/playwright/aria-ui-hardened-final.png)
- [backend.stdout.log](reports/public_demo_blocker_burndown_20260604/backend.stdout.log)
- [backend.stderr.log](reports/public_demo_blocker_burndown_20260604/backend.stderr.log)

## 11. Remaining Blockers

### Must Fix Before Controlled Live Demo

| Status | Blocker | Required closure evidence |
|---|---|---|
| **Blocking** | Rerun exact workflow on hardened frontend with every HITL decision manually performed | Playwright trace/screenshots plus terminal task status |
| **Blocking** | Preserve explicit `Generic` domain instead of executing as `job_apply` | Backend log and task state show generic/general domain consistently |
| **Blocking** | Make `web.extract` return the page title or fail the task honestly | Successful extraction evidence bundle and visible result, or terminal failure |
| **Blocking** | Present durable final result/run history in UI | Task View or Run Detail screenshot showing `Example Domain` and terminal status |
| **Blocking** | Resolve Qdrant `1536` vs `1024` vector mismatch | Clean policy lookup log |
| **Blocking** | Remove ETAC safety-gate unavailable/default-pass condition | Safety-gate decision evidence in live run |
| **Blocking** | Make stop semantics deterministic | Accepted stop leads to stopped/cancelled terminal state, not completion |

### Can Defer Until After Controlled Live Demo

- Lazy-load Torch/Mem0 to reduce API import time.
- Add screenshot artifacts to the standalone Hand evidence bundle.
- Remove Node mixed-module and WebSocket legacy deprecation warnings.
- Stabilize `/health/ready` Ollama probes after model warmup.
- Normalize historical WorkFinder report paths only through explicit archival policy.

### Must Fix Before Public Beta

- Remove `NODE_TLS_REJECT_UNAUTHORIZED=0` from trusted release/demo environments.
- Triage and remediate npm audit findings.
- Add authentication/authorization, tenant isolation, rate-limit, and audit review for externally reachable deployment.
- Prove HITL fail-closed behavior through a fresh live workflow, including timeout with no response.
- Prove final-result correctness, restart/replay behavior, and deterministic stop/cancel semantics.
- Keep QLoRA experimental until training, runtime load, promotion, and rollback are proven.

## 12. Next Recommended Step

### `proceed to Controlled Live Demo Stabilization`

Use the same safe `https://example.com` workflow and close only the remaining browser-path blockers:

1. Fix domain propagation and extraction/result semantics.
2. Fix Qdrant dimension and ETAC safety-gate availability.
3. Add a durable user-visible final result.
4. Verify deterministic stop.
5. Rerun the exact workflow on the hardened frontend with manual HITL only.

Do not broaden the demo scope or add real-world submit/apply behavior until this path is terminal, visible, and reproducible.

## 13. Evidence Pack

### 13.1 Summary of Intent

Burn down checkpoint `[60]` public-demo blockers using one safe real browser workflow, without fake adapters or irreversible actions, and produce an exact readiness verdict.

### 13.2 Key Files Read

- [ARIA_CURRENT_REALITY_BASELINE.md](ARIA_CURRENT_REALITY_BASELINE.md)
- [ARIA_USER_DEMO_VERIFIED.md](ARIA_USER_DEMO_VERIFIED.md)
- [Docs/AGENTS.md](Docs/AGENTS.md)
- [Docs/AI_ENGINEERING_CONSTITUTION.md](Docs/AI_ENGINEERING_CONSTITUTION.md)
- [Docs/AGENTS_LEDGER.md](Docs/AGENTS_LEDGER.md)
- [pyproject.toml](pyproject.toml)
- [requirements.txt](requirements.txt)
- [docker-compose.yml](docker-compose.yml)
- [README.md](README.md)
- [config/llm.yaml](config/llm.yaml)
- [config/policy_wall.yaml](config/policy_wall.yaml)
- [config/domains/allowlist.yaml](config/domains/allowlist.yaml)
- [src/aria/api/main.py](src/aria/api/main.py)
- [src/aria/api/routes/tasks.py](src/aria/api/routes/tasks.py)
- [src/aria/api/routes/hitl.py](src/aria/api/routes/hitl.py)
- [src/aria/api/websocket/server.py](src/aria/api/websocket/server.py)
- [src/aria/core/brain/graph.py](src/aria/core/brain/graph.py)
- [src/aria/core/brain/nodes/planner.py](src/aria/core/brain/nodes/planner.py)
- [src/aria/core/brain/nodes/executor.py](src/aria/core/brain/nodes/executor.py)
- [src/aria/core/brain/nodes/hitl.py](src/aria/core/brain/nodes/hitl.py)
- [src/aria/core/hand/executor.py](src/aria/core/hand/executor.py)
- [src/aria/adapters/browser/adapter.py](src/aria/adapters/browser/adapter.py)
- [src/aria/core/artifacts/evidence_bundle.py](src/aria/core/artifacts/evidence_bundle.py)
- [frontend/src/components/organisms/hitl-decision-card.tsx](frontend/src/components/organisms/hitl-decision-card.tsx)
- [frontend/src/hooks/use-hitl-pending.ts](frontend/src/hooks/use-hitl-pending.ts)

### 13.3 Changed Files

#### Added

- [ARIA_PUBLIC_DEMO_BLOCKER_BURNDOWN.md](ARIA_PUBLIC_DEMO_BLOCKER_BURNDOWN.md)
- [frontend/vitest.config.mts](frontend/vitest.config.mts)
- [frontend/src/lib/hitl/timeout.ts](frontend/src/lib/hitl/timeout.ts)
- [frontend/tests/hitl-safety-contract.test.mjs](frontend/tests/hitl-safety-contract.test.mjs)

#### Modified

- [Docs/AGENTS_LEDGER.md](Docs/AGENTS_LEDGER.md)
- [pyproject.toml](pyproject.toml)
- [config/llm.yaml](config/llm.yaml)
- [config/policy_wall.yaml](config/policy_wall.yaml)
- [scripts/generate_aria_codebase_report.py](scripts/generate_aria_codebase_report.py)
- [scripts/e2e/run_windows_real_world_scenarios.py](scripts/e2e/run_windows_real_world_scenarios.py)
- [src/aria/core/outcomes/reports.py](src/aria/core/outcomes/reports.py)
- [tests/unit/config/test_policy_wall_defaults.py](tests/unit/config/test_policy_wall_defaults.py)
- [tests/unit/outcomes/test_reports.py](tests/unit/outcomes/test_reports.py)
- [tests/unit/testing/test_windows_real_scenarios_script.py](tests/unit/testing/test_windows_real_scenarios_script.py)
- [frontend/package.json](frontend/package.json)
- [frontend/package-lock.json](frontend/package-lock.json)
- [frontend/src/app/layout.tsx](frontend/src/app/layout.tsx)
- [frontend/src/components/organisms/hitl-decision-card.tsx](frontend/src/components/organisms/hitl-decision-card.tsx)
- [frontend/src/hooks/use-hitl-pending.ts](frontend/src/hooks/use-hitl-pending.ts)

No files were intentionally deleted.

### 13.4 Significant Commands Run

```powershell
# Packaging/import
.\.venv\Scripts\python.exe -m pip install --no-deps --no-build-isolation -e .
.\.venv\Scripts\python.exe -m pip show aria
.\.venv\Scripts\python.exe -c "import aria; print(aria.__file__)"

# Docker/data plane
docker --version
docker compose version
docker compose up -d redis qdrant redpanda
docker compose ps
docker exec aria-redis redis-cli ping

# Backend/frontend
.\.venv\Scripts\python.exe -m uvicorn aria.api.main:app --host 127.0.0.1 --port 8000 --log-level info
.\.venv\Scripts\python.exe scripts/ci/check_phase9_contracts.py
npm install
npm run lint
npm run test
npm run build
npm run start -- -p 3000

# Browser
npx --yes --package @playwright/cli playwright-cli -s=aria-demo-ui open http://127.0.0.1:3000
npx --yes --package @playwright/cli playwright-cli -s=aria-demo-ui snapshot
npx --yes --package @playwright/cli playwright-cli -s=aria-demo-ui screenshot --filename output/playwright/aria-ui-hardened-final.png --full-page

# Evidence validation
@'
from pathlib import Path
from aria.core.artifacts.evidence_bundle import verify_evidence_bundle
for manifest in Path("data/artifacts/evidence/2026-06-04/sh5fn1vi").rglob("manifest.json"):
    print(manifest, verify_evidence_bundle(manifest))
'@ | .\.venv\Scripts\python.exe -
```

Network/external access used:

- `https://example.com` for explicitly requested safe navigation/read.
- npm registry through `npm install`/`npm audit`.
- Local Docker, Redis, Qdrant, Redpanda, Ollama, backend, and frontend endpoints.

### 13.5 Tests Run and Results

| Command / slice | Result |
|---|---|
| `py_compile` demo-critical modules, first attempt | Failed because nonexistent `src/aria/core/brain/brain.py` was listed |
| Corrected `py_compile` demo-critical modules | Passed |
| `pytest tests/unit/core/test_hand_executor.py tests/unit/adapters/test_browser_adapter.py -q` | `63 passed` |
| Brain resilience/observe/executor + HITL + timeout worker + evidence bundle slice | `61 passed` |
| Policy defaults + outcome reports + Windows scenario script slice | `24 passed` |
| API + MCP current unit-equivalent slice | `50 passed` |
| API + Eye-to-Hand firewall + task HITL + Hand evidence + HITL API integration slice | `29 passed` |
| HITL E2E + real browser + real domain guard + MCP browser combined | `7 passed, 1 skipped` |
| MCP browser smoke standalone rerun | `1 passed` |
| Earlier real BrowserAdapter smoke | `1 passed` |
| Earlier real Hand domain-guard E2E | `1 passed` |
| Frontend native Node tests | `18 passed` |
| Frontend Vitest | `3 passed` |
| Frontend lint | Passed |
| Frontend production build | Passed |
| Phase 9 contract audit | Passed |
| Evidence bundle verification | 7 scoped manifests passed, no missing files/hash mismatches |
| `git diff --check` on changed implementation/config/test files | Passed; line-ending conversion warnings only |

Requested test paths that do not exist:

- `tests/unit/api/test_tools_and_evals_routes.py`
- `tests/unit/mcp/test_manager.py`

Current API/MCP unit suites were run in their place.

### 13.6 Contract / Schema Verification

- Phase 9 OpenAPI/frontend consumer contract audit passed.
- Frontend production build completed TypeScript validation.
- Task/HITL API integration tests passed.
- Evidence manifests and hashes verified with the repository verifier.
- No API/schema breaking change was introduced.

### 13.7 Risk and Rollback

Risks introduced or changed:

- `example.com` and `www.example.com` were added only as reserved safe demo domains.
- Disabling startup embedding warmup shifts embedding cost to first task use.
- Restricting package discovery excludes vendor packages from ARIA editable-install discovery.
- Removing frontend auto-approval intentionally leaves unanswered HITL requests pending until backend fail-closed timeout.
- Frontend package lock changed substantially due adding Vitest.

Rollback:

- Revert the listed file diffs as one reviewed change set.
- Re-run `.\.venv\Scripts\python.exe -m pip install --no-deps --no-build-isolation -e .` after packaging rollback.
- Rebuild frontend with `npm run build` after frontend rollback.
- Do not remove audit evidence or historical manifests unless a separate retention decision authorizes it.
- Do not restore unsafe HITL auto-approval without an explicit, reviewed safety-policy change.

### 13.8 Resume / Checkpoint Update

- Checkpoint `[61] Public Demo Blocker Burn-down` appended to [Docs/AGENTS_LEDGER.md](Docs/AGENTS_LEDGER.md).
- Resume from the narrow verdict: infrastructure and real adapters are proven; browser workflow/result correctness remains blocking.
