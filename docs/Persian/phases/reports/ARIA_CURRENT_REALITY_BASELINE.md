# ARIA Current Reality Baseline

Generated: `1405-03-14 03:31:16 +03:30`  
Workspace: `D:\Projects\ARIA`  
Scope: audit/report/checkpoint only; no product code changes.

This report establishes the current truth of the ARIA repository and the shortest safe path toward a user-presentable release. Historical reports are treated as historical unless a current command in this audit reran the relevant check.

## 1. Executive Verdict

Current classifications:

- `ARCHITECTURE_HEAVY`
- `RUNTIME_PARTIALLY_WORKING`
- `SAFETY_RELIABILITY_HARDENED`
- `FRONTEND_BACKEND_CONNECTED`
- `COGNITIVE_LAYER_IMPLEMENTED`
- `SELF_IMPROVEMENT_PARTIAL`
- `PLANNER_POLICY_LEARNING_IMPLEMENTED`
- `SKILL_EXTRACTION_IMPLEMENTED`
- `QLORA_PIPELINE_IMPLEMENTED_NOT_PROVEN`
- `CONTROLLED_ROLLOUT_CANDIDATE`
- `NOT_USER_PRESENTABLE_YET`

ARIA is a large, architecture-heavy agentic automation system with real Brain, Eye, Hand, Memory, HITL, Policy Wall, Reliability, MCP, API, WebSocket, and UI components. Current targeted reruns passed for core planner/executor/hand slices, policy wall/safety, memory, teacher/judge, learning artifacts, QLoRA metadata pipeline, adaptive routing, MCP, API integration, and phases 43-52 cognitive layers. That makes the repo materially stronger than a documentation-only project.

It is still not honestly user-presentable as a broad general-purpose AI agent. The default `.venv` import command fails unless `PYTHONPATH=D:\Projects\ARIA\src` is set. The worktree is dirty. Historical evidence still contains `D:\Projects\WorkFinder` paths. QLoRA has pipeline code, dataset builder code, worker code, and run metadata, but existing QLoRA runs are planned/failed, one failed because `trl` is missing, and no promoted adapter is proven to load into runtime inference. The cognitive stack is implemented and current unit-tested, but much of it is advisory, additive, or guarded rather than an always-active autonomous improvement loop.

The shortest safe release path is not "ship the full vision." It is a narrow demo/beta candidate: one or two guarded workflows, explicit HITL, QLoRA disabled or labeled experimental, world-model/policy-learning/skill layers kept advisory unless specifically proven, and a fresh release evidence pack generated from the current `D:\Projects\ARIA` workspace.

## 2. Current Repository Truth

| Item | Current finding | Evidence |
|---|---|---|
| Current working directory | `D:\Projects\ARIA` | Shell working directory for this audit |
| Current branch | `owner/2026-02-28-checkpoint-pre-owner` | `git status --short --branch` |
| Latest commit | `dc49127a chore: snapshot current workspace before owner continuation` | `git log -1 --oneline` |
| Git status | Dirty; many pre-existing `.pytest-tmp` deletions, generated artifacts, `Docs/AGENTS_LEDGER.md`, and modified product files such as planner/executor are present before this report. | `git status --short --branch` |
| System Python | `Python 3.10.11` | `python --version` |
| Virtualenv Python | `Python 3.13.10` | `.\.venv\Scripts\python.exe --version` |
| Project Python requirement | `>=3.11` | [pyproject.toml](pyproject.toml) |
| Default import | Fails: `ModuleNotFoundError: No module named 'aria'` | `.\.venv\Scripts\python.exe -c "import aria; print(aria.__file__)"` |
| Import with PYTHONPATH | Works: `D:\Projects\ARIA\src\aria\__init__.py` | `$env:PYTHONPATH='D:\Projects\ARIA\src'; .\.venv\Scripts\python.exe -c "import aria; print(aria.__file__)"` |
| Virtualenv path | `D:\Projects\ARIA\.venv\Scripts\python.exe` | Command path |
| Path drift | Historical reports and QLoRA run metadata reference `D:\Projects\WorkFinder`; current repo is `D:\Projects\ARIA`. | [ARIA_MASTER_PIPELINE_REPORT.md](ARIA_MASTER_PIPELINE_REPORT.md), [data/qlora/runs.json](data/qlora/runs.json), UI audit report |
| Governance path drift | Repo instructions mention `docs/AGENTS.md` and `AI_ENGINEERING_CONSTITUTION.md`; tracked files are `Docs/AGENTS.md`, `Docs/AGENTS_LEDGER.md`, `Docs/AI_ENGINEERING_CONSTITUTION.md`. On Windows, `docs` resolves, but root `AI_ENGINEERING_CONSTITUTION.md` is missing. | `git ls-files`, `Test-Path` |
| Ledger checkpoint | Latest tail checkpoint before this audit was `[58] Self-Improvement Reality Audit`; ledger header can be stale and should not be used alone. | [Docs/AGENTS_LEDGER.md](Docs/AGENTS_LEDGER.md) |
| QLoRA dataset builder | `src/aria/core/models/qlora_dataset.py` exists on disk and compiles, but is ignored by `.gitignore` via `models/` and is not tracked by `git ls-files`. | `git check-ignore -v src/aria/core/models/qlora_dataset.py` |
| QLoRA training scripts | `scripts\llm\train_unsloth_sft.py` and `scripts\llm\train_axolotl_recipe.py` are missing. | `Test-Path` |

Commands and exact results captured:

```powershell
git status --short --branch
# branch: owner/2026-02-28-checkpoint-pre-owner
# result: dirty, very large output including .pytest-tmp deletions, generated artifacts, Docs/AGENTS_LEDGER.md, and product-code modifications.

git log -1 --oneline
# dc49127a chore: snapshot current workspace before owner continuation

python --version
# Python 3.10.11

.\.venv\Scripts\python.exe --version
# Python 3.13.10

.\.venv\Scripts\python.exe -c "import aria; print(aria.__file__)"
# ModuleNotFoundError: No module named 'aria'

$env:PYTHONPATH='D:\Projects\ARIA\src'; .\.venv\Scripts\python.exe -c "import aria; print(aria.__file__)"
# D:\Projects\ARIA\src\aria\__init__.py
```

## 3. Phase Reality Matrix

Verdicts are current-audit verdicts. "Current tests rerun" means this audit reran relevant tests now.

| Phase/report | Intended purpose | Code modules claimed | Current code exists? | Current tests exist? | Current tests rerun? | Status verdict | Blocker/gap | Next action |
|---|---|---|---|---|---|---|---|---|
| Phase0 | Governance, system contract, release gates | Governance scripts/docs/contracts | Yes | Yes | No | `IMPLEMENTED_NEEDS_RERUN` | Historical only | Rerun governance gates |
| Phase1 | Redis state, HITL correctness, event basics | Redis state store, HITL routes/workers | Yes | Yes | Partial via HITL/API slices | `IMPLEMENTED_NEEDS_RERUN` | Full phase gate not rerun | Rerun state/HITL integration gate |
| Phase2 | Reliability semantics, run/step/action | Event bus, retry/DLQ/replay | Yes | Yes | Partial via reliability/capability smoke | `IMPLEMENTED_NEEDS_RERUN` | No full replay suite rerun | Rerun replay/reliability suite |
| Phase2.5 | Reliability hardening addon | DLQ, retries, chaos artifacts | Yes | Yes | No | `IMPLEMENTED_NEEDS_RERUN` | Historical only | Rerun chaos/replay subset |
| Phase3 | Teacher/Judge loop and retry ordering | Brain, teacher/judge, retry | Yes | Yes | Partial teacher/judge unit | `IMPLEMENTED_NEEDS_RERUN` | Full integration not rerun | Rerun phase3 integration tests |
| Phase4 | Security and safety wall | Policy wall, safety, replay guard | Yes | Yes | Partial policy/safety unit | `IMPLEMENTED_NEEDS_RERUN` | No full security gate rerun | Rerun phase4 security gates |
| Phase5 | Tooling, sandbox, evidence | Hand executor, evidence pack, sandbox | Yes | Yes | Partial hand unit | `IMPLEMENTED_NEEDS_RERUN` | Sandbox host proof not rerun | Rerun sandbox/evidence tests |
| Phase6 | Learning artifacts | Artifact schema/registry/promotion | Yes | Yes | Yes, targeted | `CURRENTLY_VERIFIED` | Full E2E not rerun | Keep as controlled slice |
| Phase6.1 | Learning prod hardening | Remote runner allowlist, sandbox probe, break-glass | Yes | Yes | Partial via promotion tests | `IMPLEMENTED_NEEDS_RERUN` | Full hardening gate not rerun | Rerun Phase6.1 suite |
| Phase7 | Evaluation harness for agentic flows | Eval harness and gates | Yes | Yes | No | `IMPLEMENTED_NEEDS_RERUN` | Historical only | Rerun eval harness |
| Phase8 | Observability ops readiness | Metrics, dashboards, alerts | Yes | Yes | No | `IMPLEMENTED_NEEDS_RERUN` | Live Prometheus/Grafana not verified | Rerun ops gates |
| Phase9 | V1 golden path, permissions, load/canary | UI/API contracts, kill switches, soak docs | Yes | Yes | UI contract script only | `IMPLEMENTED_NEEDS_RERUN` | Real soak/RUM/Lighthouse not rerun | Regenerate Phase9 evidence |
| Phase10 | Load/soak/canary/kill-switch launch readiness | Phase10 gates, evidence, drills | Yes | Yes | No | `IMPLEMENTED_NEEDS_RERUN` | Current launch gates not rerun | Rerun Phase10 gate script |
| Phase11 | Vendor integrations | Vendor inventory/adapters | Partial | Partial | No | `PARTIAL` | Many vendor tools not reachable | Keep only proven adapters |
| Phase12 | Core completion/event abstraction | Event bus abstractions | Yes | Yes | Partial | `IMPLEMENTED_NEEDS_RERUN` | No full bus rerun | Rerun event contract tests |
| Phase13 | Observability latency and Windows signals | Metrics/latency/windows signals | Yes | Yes | No | `IMPLEMENTED_NEEDS_RERUN` | Historical only | Rerun latency/metrics |
| Phase14 | Artifacts/replay/failure schemas | Artifacts, replay, failure schemas | Yes | Yes | Partial | `IMPLEMENTED_NEEDS_RERUN` | Full replay not rerun | Rerun replay/evidence tests |
| Phase15 | Trust envelope/RBAC | Trust, permissions, RBAC configs | Yes | Yes | No | `IMPLEMENTED_NEEDS_RERUN` | No current RBAC route proof | Rerun trust/RBAC tests |
| Phase16 | ETAC tool routing | Tool activation contracts | Yes | Yes | Partial via MCP/capability tests | `IMPLEMENTED_NEEDS_RERUN` | Full ETAC not rerun | Rerun ETAC gates |
| Phase17 | Why-NOT inspector | Inspector API/UI artifacts | Yes | Partial | No | `IMPLEMENTED_NEEDS_RERUN` | UI live path historical | Rerun inspector/API smoke |
| Phase18 | Deterministic replay | Replay and golden traces | Yes | Yes | No | `IMPLEMENTED_NEEDS_RERUN` | No current replay proof | Rerun replay suite |
| Phase19 | Failure taxonomy | Failure schemas/classifier | Yes | Yes | Partial via Phase44 | `IMPLEMENTED_NEEDS_RERUN` | Full taxonomy tests not isolated | Rerun failure tests |
| Phase20 | Teacher feedback | Teacher/Judge feedback | Yes | Yes | Partial | `IMPLEMENTED_NEEDS_RERUN` | Full feedback loop not rerun | Rerun teacher/judge suite |
| Phase21 | Failure ownership model | Ownership and triage docs/configs | Partial | Partial | No | `IMPLEMENTED_NEEDS_RERUN` | Report-heavy | Rerun ownership checks |
| Phase22 | Knowledge decay controls | Knowledge decay config/modules | Partial | Partial | No | `IMPLEMENTED_NEEDS_RERUN` | Runtime effect not proven | Inspect and test decay |
| Phase23 | Data governance/compliance | Data governance config/API/contracts | Yes | Yes | API smoke included | `IMPLEMENTED_NEEDS_RERUN` | Full compliance not rerun | Rerun governance checks |
| Phase24 | UI spec / architecture RFC | UI architecture docs | Partial | Partial | No | `DOC_ONLY` | Design spec, not runtime | Use as reference only |
| Phase25 | UI integration/interaction contract | Frontend/API endpoints | Yes | Yes | UI contract check passed | `CURRENTLY_VERIFIED` | No live browser run | Rerun Playwright demo |
| Phase26 | Outcome tracking | Outcomes API/config | Yes | Yes | Partial API smoke | `IMPLEMENTED_NEEDS_RERUN` | Full flow not rerun | Rerun outcome tests |
| Phase27 | User context/profile | User context API/profile builder | Yes | Yes | API smoke partial | `IMPLEMENTED_NEEDS_RERUN` | Profile workflow not rerun | Rerun user-context suite |
| Phase28 | Matching enhancement | Matching config/plugin | Partial | Partial | No | `IMPLEMENTED_NEEDS_RERUN` | Job matching demo not rerun | Rerun matching tests |
| Phase29 | MCP/plugins/learning guardrails | MCP, registry, guardrails | Yes | Yes | Yes, unit MCP slices | `CURRENTLY_VERIFIED` | External MCP smoke not rerun | Rerun external MCP smoke when services available |
| Phase30 | CLI/deployment/feature flags | CLI, feature flags, deployment scripts | Yes | Yes | Capability smoke only | `IMPLEMENTED_NEEDS_RERUN` | Deployment not rerun | Rerun CLI/deploy smoke |
| Phase31 | Brain-Hand contract and Windows reliability | Contracts, Windows guards, Hand | Yes | Yes | Partial hand/contract | `IMPLEMENTED_NEEDS_RERUN` | Desktop live not rerun | Rerun Windows tests |
| Phase32 | Observability completion | Prometheus/Grafana/metrics | Yes | Yes | No | `IMPLEMENTED_NEEDS_RERUN` | Live observability not verified | Rerun ops gates |
| Phase33 | CI/governance enforcement | CI scripts, static checks | Yes | Yes | Selector/UI/capability checks partial | `IMPLEMENTED_NEEDS_RERUN` | Full CI not rerun | Rerun CI checklist |
| Phase34 | Golden traces/regression | Golden trace packages | Yes | Yes | No | `IMPLEMENTED_NEEDS_RERUN` | Replay not rerun | Rerun golden traces |
| Phase35 | E2E and PRR | E2E framework/PRR | Yes | Yes | No live E2E | `IMPLEMENTED_NEEDS_RERUN` | No current E2E | Rerun scoped E2E |
| Phase36 | Hybrid runtime/model selection | LLM router/model roles | Yes | Yes | Partial router tests | `CURRENTLY_VERIFIED` | Live model service not tested | Keep fallback labels |
| Phase37 | Adaptive routing + continual QLoRA | LLM adaptive selector/router | Yes | Yes | Yes, selector/router tests | `CURRENTLY_VERIFIED` | Runtime model service not live tested | Add current live model route proof |
| Phase38 | QLoRA pipeline + release gate | QLoRA pipeline, registry/deployer | Yes | Yes | Yes, QLoRA tests | `CURRENTLY_VERIFIED` | No real trained adapter | Prove train/eval/promote |
| Phase39 | Background QLoRA orchestrator | Worker, background policy | Yes | Yes | Yes, QLoRA background tests | `CURRENTLY_VERIFIED` | Existing run failed due missing `trl`; missing backend scripts | Fix dependencies/scripts before proof |
| Phase39 six-step audit | Docs/front/back/UI, desktop, STT, MCP, logs | Reports and UI/API/MCP artifacts | Yes | Partial | Partial | `IMPLEMENTED_NEEDS_RERUN` | Historical WorkFinder paths | Regenerate from ARIA workspace |
| Phase40 | Front/back/UI audit step 1 | API/WS/UI fixes | Yes | Partial | UI contract check only | `IMPLEMENTED_NEEDS_RERUN` | Historical audit only | Rerun endpoint audit |
| Phase41 | Docs/front/back/UI audit continuation | UI i18n, endpoint audit, Docker/log fixes | Yes | Partial | UI contract check only | `IMPLEMENTED_NEEDS_RERUN` | Historical WorkFinder evidence | Regenerate UI audit |
| Phase42 | Integration validation/matrix | Repo matrix/vendor/backend selection | Yes | Yes | No full matrix | `IMPLEMENTED_NEEDS_RERUN` | Current matrix test not rerun | Rerun phase42 matrix |
| Phase43 | Semantic success semantics | `semantic_outcome.py`, execution schemas, executor | Yes | Yes | Yes | `CURRENTLY_VERIFIED` | Unit-level only | Keep additive |
| Phase44 | Unified failure semantics | `unified_failure_classifier.py`, schemas | Yes | Yes | Yes | `CURRENTLY_VERIFIED` | Unit-level only | Keep additive |
| Phase45 | Structural intelligence | `structural_intelligence.py`, executor contracts | Yes | Yes | Yes | `CURRENTLY_VERIFIED` | Mostly diagnostic | Keep advisory unless demo proves effect |
| Phase46 | Observable state diff | `state_diff.py`, execution result fields | Yes | Yes | Yes | `CURRENTLY_VERIFIED` | Unit-level only | Add runtime demo proof |
| Phase47 | World model integration | `world_model.py`, planner/executor hooks | Yes | Yes | Yes | `CURRENTLY_VERIFIED` | Advisory by design | Do not claim autonomous control |
| Phase48 | Adaptive/model-based planning | adaptive decision policy/planner config | Yes | Yes | Yes | `CURRENTLY_VERIFIED` | Active only under config/guard | Document default mode |
| Phase49 | Hierarchical long-horizon planning | hierarchical planner/divergence recovery | Yes | Yes | Yes | `CURRENTLY_VERIFIED` | Runtime E2E not rerun | Add scenario proof |
| Phase50 | Multi-view world model | `src/aria/world_model/*`, planner/executor hooks | Yes | Yes | Yes | `CURRENTLY_VERIFIED` | Unit-level only | Add cross-view runtime demo |
| Phase51 | Planner policy learning | policy learning engine/config | Yes | Yes | Yes | `CURRENTLY_VERIFIED` | Default advisory/guarded | Prove controlled behavior change |
| Phase51.2 | Policy learning hardening | rollout safety, diagnostics | Yes | Yes | Yes | `CURRENTLY_VERIFIED` | Does not prove prod rollout | Keep guarded |
| Phase52 | Skill extraction/API synthesis | skill schema/registry/engine, planner/executor hooks | Yes | Yes | Yes | `CURRENTLY_VERIFIED` | API synthesis not user-facing demo yet | Prove skill reuse scenario |
| Extra UI phase | UI/dashboard layer and audits | Frontend, UI audit artifacts | Yes | Partial | UI contract only | `IMPLEMENTED_NEEDS_RERUN` | No current browser run | Rerun Playwright UI demo |
| Brain hardening | Brain V2 stability | Brain graph/nodes | Yes | Yes | Partial planner/core tests | `IMPLEMENTED_NEEDS_RERUN` | Full hardening suite not rerun | Rerun Brain V2 suite |
| Hand hardening | Hand V2 safety/idempotency | Hand executor/adapters | Yes | Yes | Partial hand tests | `IMPLEMENTED_NEEDS_RERUN` | Full hardening suite not rerun | Rerun Hand V2 suite |
| HITL hardening | HITL worker/routes/race handling | HITL worker/API/routes | Yes | Yes | Partial API/HITL route tests | `IMPLEMENTED_NEEDS_RERUN` | Full timeout chaos not rerun | Rerun HITL V2 suite |
| Self-improvement audit | Reality baseline for learning/QLoRA | Report artifact | Yes | Yes | Prior targeted 28 passed | `CURRENTLY_VERIFIED` | Audit only | Use this report plus current baseline |

## 4. Product Capability Matrix

| # | Capability | Why it matters | Implementation files | Runtime entry point | Required services/config | Evidence/tests | Current verdict | Missing before user presentation |
|---:|---|---|---|---|---|---|---|---|
| 1 | Start a task from API/UI | Basic user workflow | [src/aria/api/routes/tasks.py](src/aria/api/routes/tasks.py), frontend task panel | REST/UI | FastAPI, Redis-like state | API integration passed | `WORKING_BUT_NEEDS_RERUN` | Live UI run |
| 2 | Brain planning | Core agent planning | planner node, Brain graph | Brain graph | LLM config | Planner unit passed | `WORKING_BUT_NEEDS_RERUN` | Demo with model/service |
| 3 | Brain reasoner | Mid-run reasoning | reasoner node | Brain graph | LLM router | Static/code evidence | `PARTIAL_RUNTIME` | Targeted reasoner rerun |
| 4 | Eye screenshot/observation | UI perception | Eye modules/adapters | Observer/Eye | Browser/desktop | Historical | `PARTIAL_RUNTIME` | Current screenshot test |
| 5 | VLM/OCR path | Visual understanding | Eye/VLM configs/adapters | Eye | Models/Ollama/VLM | Historical only | `PARTIAL_RUNTIME` | Live VLM/OCR proof |
| 6 | Hand web navigation | Web automation | Hand executor/browser adapter | Capability call | Playwright/browser | Hand unit passed | `WORKING_BUT_NEEDS_RERUN` | Browser smoke current |
| 7 | Hand web interaction | Clicking/forms | Hand executor/browser adapter | Capability call | Playwright | Hand unit passed | `WORKING_BUT_NEEDS_RERUN` | Real website proof |
| 8 | Hand desktop interaction | Desktop scope | desktop adapter/plugin | Capability call | Windows desktop libs | Historical | `PARTIAL_RUNTIME` | Current desktop smoke |
| 9 | File operations | Outputs and local tasks | Hand/file/security modules | Capability call | Permissions | Hand/security tests partial | `WORKING_BUT_NEEDS_RERUN` | Demo file operation |
| 10 | Excel/report generation | User-visible deliverables | Brain executor, report scripts | Brain/Hand | filesystem, Excel libs | Digikala historical | `WORKING_BUT_NEEDS_RERUN` | Current report demo |
| 11 | HITL approval | Safety and trust | HITL routes/worker/node | API/UI/Brain | Redis/state | API/HITL route passed | `WORKING_BUT_NEEDS_RERUN` | Live UI approval flow |
| 12 | Policy wall/safety gate | Prevent unsafe action | policy wall, safety gate | Hand/Brain | policy configs | Safety/policy unit passed | `WORKING_BUT_NEEDS_RERUN` | Full gate rerun |
| 13 | Sandbox/evidence pack | Auditability | evidence pack/sandbox modules | Hand | config/tooling | Partial unit/historical | `WORKING_BUT_NEEDS_RERUN` | Current sandbox proof |
| 14 | MCP tool bootstrap | Tool integration | MCP registry/client/bootstrap | API/task bootstrap | MCP config | MCP tests passed | `WORKING_BUT_NEEDS_RERUN` | External server smoke |
| 15 | UI dashboard | Presentation layer | frontend | Next app | frontend deps/API | UI contract passed, historical screenshots | `WORKING_BUT_NEEDS_RERUN` | Current Playwright run |
| 16 | WebSocket updates | Live feedback | [src/aria/api/websocket/server.py](src/aria/api/websocket/server.py) | `/ws` | API/frontend | WS unit passed | `WORKING_BUT_NEEDS_RERUN` | Live reconnect proof |
| 17 | Front/back endpoint alignment | UI/API reliability | UI contract, routes | API/frontend | config | UI contract script passed | `READY_FOR_USER_DEMO` | Browser smoke |
| 18 | Replay/eval | Regression safety | replay/eval modules | CLI/scripts | artifacts | Historical | `WORKING_BUT_NEEDS_RERUN` | Current replay rerun |
| 19 | Failure taxonomy | Debug and learning | failures/unified classifier | Executor/Brain | schemas | Phase44 passed | `WORKING_BUT_NEEDS_RERUN` | Runtime scenario proof |
| 20 | Why NOT inspector | Explain blocked actions | inspector API/UI | API/UI | config | Historical | `BACKEND_ONLY` | UI demo |
| 21 | Trust envelope | Capability constraints | trust modules/config | Brain/Hand | trust config | Historical | `WORKING_BUT_NEEDS_RERUN` | Full trust suite |
| 22 | ETAC tool routing | Explicit tool activation | contracts/router | Brain/Hand/MCP | contracts | Partial | `WORKING_BUT_NEEDS_RERUN` | ETAC gate rerun |
| 23 | Memory write | Learning context | MemoryManager | Brain/plugins | Redis/Mem0/Qdrant | Memory tests passed | `WORKING_BUT_NEEDS_RERUN` | Live persistence proof |
| 24 | Memory retrieval during planning | Better plans | planner + MemoryManager | Planner | Mem0/Qdrant | Planner/memory tests passed | `WORKING_BUT_NEEDS_RERUN` | Real memory before/after |
| 25 | Teacher/Judge feedback | Critique and gates | teacher_judge modules | Pipeline/API | configs | Teacher/judge unit passed | `WORKING_BUT_NEEDS_RERUN` | Live teacher/judge flow |
| 26 | Semantic success annotation | Better success truth | semantic_outcome | Executor | none | Phase43 passed | `WORKING_BUT_NEEDS_RERUN` | Live action annotation |
| 27 | Unified failure classification | Consistent failures | unified_failure_classifier | Executor | none | Phase44 passed | `WORKING_BUT_NEEDS_RERUN` | Live failed action |
| 28 | Structural intelligence | Structured observation diagnostics | structural_intelligence | Executor/Planner | none | Phase45 passed | `ADVISORY_ONLY` | User-visible value proof |
| 29 | Observable state diff | Detect state changes | state_diff | Executor | none | Phase46 passed | `WORKING_BUT_NEEDS_RERUN` | Runtime diff proof |
| 30 | World model advisory | Predictive guidance | world_model | Planner/Executor | config/state | Phase47 passed | `ADVISORY_ONLY` | Do not claim active autonomy |
| 31 | Adaptive model-based planning | Better plan ranking | adaptive_decision_policy | Planner | config | Phase48 passed | `PARTIAL_RUNTIME` | Prove active mode |
| 32 | Hierarchical planning | Long-horizon planning | hierarchical planner | Planner | config | Phase49 passed | `PARTIAL_RUNTIME` | Scenario proof |
| 33 | Multi-view world model | Cross-view planning | world_model multi_view | Planner/Executor | config | Phase50 passed | `ADVISORY_ONLY` | Live multi-view scenario |
| 34 | Planner policy learning | Learns planner weights | policy_learning_engine | Planner/Executor | config | Phase51/51.2 passed | `ADVISORY_ONLY` | Prove guarded behavior change |
| 35 | Skill extraction/library | Reusable skills | skill library engine | Planner/Executor | config | Phase52 passed | `PARTIAL_RUNTIME` | Skill reuse demo |
| 36 | API synthesis | Generate API-like skill surfaces | skill library engine | Planner/Executor | config | Phase52 passed | `BACKEND_ONLY` | User-facing route/use case |
| 37 | Learning event capture | Inputs for improvement | learning engine/events | Event bus | Kafka/Redis | Integration learning passed | `WORKING_BUT_NEEDS_RERUN` | Live event stream proof |
| 38 | Learning artifact proposal | Governed changes | learning_artifacts | Service/CLI | configs | Promotion test passed | `WORKING_BUT_NEEDS_RERUN` | Real artifact from run |
| 39 | Artifact promotion/canary/rollback | Safe improvement | promotion service | Service/scripts | configs | Promotion test passed | `WORKING_BUT_NEEDS_RERUN` | Real canary/rollback proof |
| 40 | Adaptive model routing | Choose model dynamically | llm router/selector | Planner/reasoner | LLM config | Router/selector tests passed | `WORKING_BUT_NEEDS_RERUN` | Live model service proof |
| 41 | QLoRA dataset generation | Fine-tuning data | `qlora_dataset.py` on disk | Not clearly wired/tracked | Data paths, Redis/Kafka optional | Compiles only; file ignored | `SCAFFOLD_ONLY` | Track file, add tests, wire CLI |
| 42 | QLoRA training run | Train adapter | qlora_pipeline, worker | Worker/CLI | `trl`/PEFT/bitsandbytes | QLoRA unit passed; run failed | `PARTIAL_RUNTIME` | Install deps, prove training |
| 43 | QLoRA eval gate | Safe promotion | qlora_pipeline | CLI/service | benchmark JSON | Unit passed | `BACKEND_ONLY` | Real pre/post inference eval |
| 44 | QLoRA registry/deploy | Register adapter | registry/deployer/hot_swap | pipeline promote | model lifecycle config | Unit passed | `BACKEND_ONLY` | Runtime serving/load proof |
| 45 | QLoRA runtime loading | Use promoted adapter | Not found as proven runtime path | None proven | model server | No proof | `MISSING` | Implement/verify adapter loading |
| 46 | Background QLoRA worker | Invisible training | worker script/background policy | scheduled/script | resource policy, deps | QLoRA background tests passed | `WORKING_BUT_NEEDS_RERUN` | Fix missing deps/scripts/path drift |
| 47 | Outcome tracking | Product analytics | outcomes API/config | API | state | API partial | `WORKING_BUT_NEEDS_RERUN` | Demo workflow |
| 48 | User context/profile | Personalization | user context/profile | API/plugin | state | API partial | `WORKING_BUT_NEEDS_RERUN` | Profile flow demo |
| 49 | Job matching | Plugin value | matching/job_apply | plugin/API | configs | Historical | `PARTIAL_RUNTIME` | Current job demo |
| 50 | Job apply plugin | First product workflow | job_apply plugin | plugin/API/UI | browser, HITL | Historical | `PARTIAL_RUNTIME` | Current controlled demo |
| 51 | Real E2E scenario | Proof to users | e2e scripts/reports | scripts/UI | Docker/services/browser | Historical Digikala/UI | `WORKING_BUT_NEEDS_RERUN` | Current scoped E2E |
| 52 | Controlled rollout/kill-switch | Safe beta | phase9/10 configs/scripts | CI/scripts | configs | Historical | `WORKING_BUT_NEEDS_RERUN` | Current launch gate rerun |

## 5. Cognitive / Self-Improvement Reality

| Loop arrow | Code files | Data schema/artifact | Tests rerun now | Runtime wiring | Future behavior change? | Active/advisory/default | Verdict |
|---|---|---|---|---|---|---|---|
| task execution -> trace/result/effect | Brain graph, executor, Hand executor | ExecutionResult, events, evidence packs | Core/runtime batch passed | Yes | Indirect | Active | `WORKING_BUT_NEEDS_RERUN` |
| trace/result/effect -> semantic success annotation | `semantic_outcome.py`, executor | `semantic_success`, outcome metadata | Phase43 passed | Yes | Improves classification | Active annotation | `CURRENTLY_VERIFIED` |
| semantic success -> unified failure classification | `unified_failure_classifier.py` | `unified_failure_type` | Phase44 passed | Yes | Improves failure semantics | Active annotation | `CURRENTLY_VERIFIED` |
| unified failure -> structural intelligence | `structural_intelligence.py` | structural summaries | Phase45 passed | Yes | Diagnostic signal | Advisory | `CURRENTLY_VERIFIED` |
| structural intelligence -> observable state diff | `state_diff.py` | pre/post/diff reports | Phase46 passed | Yes | Diagnostic signal | Active annotation | `CURRENTLY_VERIFIED` |
| state diff -> world model update | `world_model.py` | world model summary/prediction | Phase47 passed | Yes | Advisory predictions | Advisory | `CURRENTLY_VERIFIED` |
| world model -> planner policy learning | `policy_learning_engine.py` | planner policy summaries | Phase51/51.2 passed | Yes | Possible guarded weight changes | Default advisory/guarded | `CURRENTLY_VERIFIED` |
| policy learning -> skill extraction | skill library engine, learning skill extractor | SkillRecord, registry | Phase52 passed | Yes | Possible reuse | Guarded | `CURRENTLY_VERIFIED` |
| skill extraction -> artifact proposal | learning artifacts models/registry | policy_patch/memory_note/eval_case | Promotion integration passed | Yes | Potential after promotion | Guarded | `WORKING_BUT_NEEDS_RERUN` |
| artifact proposal -> validation/replay/eval | promotion service, eval scripts | eval report/signatures | Promotion integration passed | Yes | Blocks unsafe changes | Active gate | `WORKING_BUT_NEEDS_RERUN` |
| validation -> promotion/canary | promotion service | artifact states/rollout events | Promotion integration passed | Yes | Only when promoted | Guarded | `WORKING_BUT_NEEDS_RERUN` |
| promotion -> changed future behavior | policy flags, memory, planner policy, skill library | promoted artifacts/policies/skills | Partial unit only | Partial | Proven in slices, not full E2E | Guarded/advisory | `PARTIAL_RUNTIME` |
| changed behavior -> rollback if worse | rollback triggers/kill-switches | rollout event JSONL | Promotion tests partial | Yes | Reverts activation | Active guard | `WORKING_BUT_NEEDS_RERUN` |

Skeptical conclusion: the cognitive/self-improvement substrate is implemented and current-unit-verified, but the fully closed loop that changes future behavior safely in a live product scenario remains unproven.

## 6. Planner Intelligence Layers Audit

| Layer | What it adds | Pure annotation/advisory/active | Enabled by default? | Config/control | Planner effect | Executor effect | Future behavior | Feeds learning | Tests rerun now | Honest verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| Phase43 semantic success | Correct semantic success separate from raw tool success | Active annotation | Yes | Execution schema/executor | Indirect | Yes | Indirect | Yes | 7 tests in Phase43 file passed | `CURRENTLY_VERIFIED` |
| Phase44 unified failure | Normalized failure type | Active annotation | Yes | Execution schema/classifier | Indirect | Yes | Indirect | Yes | 11 tests passed | `CURRENTLY_VERIFIED` |
| Phase45 structural intelligence | Structured representation of observation/action context | Mostly advisory/diagnostic | Likely additive default | Module defaults | Context signal | Annotation | Indirect | Yes | 9 tests passed | `CURRENTLY_VERIFIED` |
| Phase46 state diff | Observable pre/post diff | Active diagnostic annotation | Likely additive default | State diff module | Context signal | Yes | Indirect | Yes | 9 tests passed | `CURRENTLY_VERIFIED` |
| Phase47 world model | Predictive advisory model from transitions | Advisory | Advisory by design | world model config/state | Advisory context | Annotates feedback | Indirect | Yes | 6 tests passed | `CURRENTLY_VERIFIED` |
| Phase48 adaptive planning | Model-based/adaptive ranking | Optional active, otherwise diagnostic | Guarded/configured | adaptive planning config | Can select ranked plan when enabled | Annotates feedback | Possible | Yes | 8 tests passed | `CURRENTLY_VERIFIED` |
| Phase49 hierarchical planning | Long-horizon decomposition/ranking/recovery | Optional active/diagnostic | Guarded/configured | hierarchical planning config | Can rank/select | Recovery annotation | Possible | Yes | 4 tests passed | `CURRENTLY_VERIFIED` |
| Phase50 multi-view world model | Cross-view prediction/alignment | Advisory/optional ranking | Guarded/configured | world model configs | Can augment/rank | Annotates multi-view transitions | Indirect | Yes | 16 tests passed | `CURRENTLY_VERIFIED` |
| Phase51 policy learning | Learns planner heuristic weights from signals | Default advisory/guarded | Guarded | policy learning config | Weight overrides if allowed | Feedback summaries | Possible | Yes | 13 tests passed | `CURRENTLY_VERIFIED` |
| Phase51.2 hardening | Rollout, diagnostics, guardrails for policy learning | Guarded/advisory | Safe defaults | policy learning config | Prevents unsafe active use | Sanitizes payloads | Safer possible change | Yes | 10 tests passed | `CURRENTLY_VERIFIED` |
| Phase52 skill library/API synthesis | Skill schema, registry, extraction/retrieval/reuse/API synthesis | Guarded active in slices | Guarded | skill library config | Adds skill context/reuse | Extracts/admission signals | Possible | Yes | 19 tests passed | `CURRENTLY_VERIFIED` |

## 7. QLoRA Reality

Final QLoRA verdict: `QLORA_PIPELINE_IMPLEMENTED_NOT_PROVEN`.

| Question | Answer |
|---|---|
| 1. Is there adaptive model routing? | Yes. `LLMRouter` uses `AdaptiveModelSelector`; tests passed. |
| 2. Is selected model passed into planner/reasoner runtime? | Yes in code: planner/reasoner pass `model=routing.selected_model` and `fallback_models` to `llm.generate`. |
| 3. Is router feedback recorded? | Yes. Planner/reasoner call `router.observe_outcome`; `data/llm/adaptive_router_state.json` contains stats. |
| 4. Is there a dataset builder? | A real `QLoRALearningDatasetBuilder` exists on disk in `src/aria/core/models/qlora_dataset.py`, but it is ignored by `.gitignore` and not tracked by `git ls-files`. Treat it as workspace-present, not release-baseline proven. |
| 5. Is there a real sample schema? | The builder writes SFT-style JSONL rows; no separately tracked schema file was verified. |
| 6. Is there positive/negative sample selection? | Yes in code: runtime lessons, negative failures, skill/policy patterns, quality filter, success/failure balance. Not currently unit-tested in tracked tests. |
| 7. Is there a quality gate? | Yes. QLoRA pipeline has benchmark thresholds and hygiene gates; tests passed. |
| 8. Is there a train command builder? | Yes. TRL/Unsloth/Axolotl command builders exist in `qlora_pipeline.py`; tests passed. |
| 9. Is there an actual training executor? | Partially. The background worker executes generated commands. Real training depends on missing/installed backend scripts/dependencies. |
| 10. Is there evidence training has ever run? | Yes, one run attempted and failed. `data/qlora/runs.json` shows `ModuleNotFoundError: No module named 'trl'` and WorkFinder paths. No successful training proof observed. |
| 11. Is there pre/post eval? | Only benchmark-file gate and frozen eval score checks were verified. No real inference pre/post eval proof. |
| 12. Is there registry/deployer integration? | Yes metadata integration with `ModelRegistry`, `ModelDeployer`, and hot-swap slots. |
| 13. Is there runtime loading of promoted adapters? | No proven adapter loading into model inference/runtime path was found. |
| 14. Is there rollback? | Metadata/model lifecycle rollback concepts exist; no real adapter serving rollback proof. |
| 15. Is there a background worker? | Yes. `scripts/llm/qlora_background_worker.py` exists and unit tests passed. |
| 16. Is it safe for 8GB VRAM or only planned around it? | It plans around low-impact/4-bit/idle/VRAM thresholds. No real 8GB VRAM training proof was observed. |

Key QLoRA blockers:

- `src/aria/core/models/qlora_dataset.py` is ignored by `.gitignore` through `models/`.
- `scripts\llm\train_unsloth_sft.py` is missing.
- `scripts\llm\train_axolotl_recipe.py` is missing.
- Existing run metadata contains `D:\Projects\WorkFinder` paths.
- Existing failed run shows `trl` missing.
- No successful adapter artifact, pre/post inference eval, runtime loading, canary, promotion, or rollback proof was observed.

## 8. Minimum User-Presentable Product

Target user: a technical reviewer or early beta user evaluating a guarded automation assistant, not a general-public autonomous AI product.

Supported workflows:

1. Start a task from the API/UI, observe planner progress, and complete a simple web/file/report workflow under HITL.
2. Demonstrate the dashboard, real-time updates, evidence pack/trace, policy wall blocks, and a controlled learning-artifact proposal in non-auto-apply mode.

Must be disabled:

- QLoRA training, adapter promotion, and runtime adapter claims.
- Any autonomous desktop action that has not been rerun in the current environment.
- Broad "general-purpose across all tools" claims.

Must be advisory only:

- World model, multi-view model, adaptive planning, planner policy learning, skill extraction reuse, and API synthesis until a live before/after scenario proves behavior change.

Must be manual/HITL:

- Login, CAPTCHA, payment, destructive file actions, external tool/server actions, learned artifact promotion, and all user-data-sensitive operations.

Must not be claimed yet:

- Production-ready self-improvement.
- QLoRA-driven improvement.
- Fully autonomous general agent.
- Fresh Phase9/10 launch readiness without rerunning gates.

Required UI/API commands:

- Start task via `/api/tasks`.
- Observe task via WebSocket `/ws`.
- View HITL queue and approve/deny.
- View evidence/artifacts.
- View metrics/readiness.

Required safety defaults:

- Policy wall on.
- HITL on for sensitive actions.
- Learning artifact auto-apply off.
- QLoRA worker off or explicitly experimental.
- Domain allowlist/denylist active.

Required tests/evidence:

- Current API/UI smoke.
- Current task start and WebSocket update proof.
- Current evidence pack proof.
- Current policy block proof.
- Current HITL approval proof.
- Current scoped E2E for one supported workflow.

GO / NO-GO verdict today: `NO-GO` for real users. `GO_WITH_RESTRICTIONS` only for an internal technical demo after one current scoped E2E is rerun and the import/PYTHONPATH issue is documented or fixed.

## 9. Current Test Rerun Plan and Results

All successful pytest commands required `PYTHONPATH=D:\Projects\ARIA\src`.

| Area | Command | Result |
|---|---|---|
| Default import | `.\.venv\Scripts\python.exe -c "import aria; print(aria.__file__)"` | Failed: `ModuleNotFoundError: No module named 'aria'` |
| Import with PYTHONPATH | `$env:PYTHONPATH='D:\Projects\ARIA\src'; .\.venv\Scripts\python.exe -c "import aria; print(aria.__file__)"` | Passed |
| Syntax for audited modules | `py_compile` on QLoRA, cognitive, and skill modules | Passed |
| Phase43-52 cognitive suite | `pytest` on Phase43-52 selected unit files | `112 passed, 1 warning in 34.39s` |
| Core/API/MCP/QLoRA unit slice | `pytest` on planner, executor, hand, policy, safety, memory, teacher/judge, learning artifacts, QLoRA, adaptive selector/router, API, MCP | `79 passed, 1 warning in 32.42s` |
| API/learning integration slice | `pytest tests/integration/test_api.py tests/integration/test_tasks_hitl_route.py tests/integration/test_learning.py tests/integration/test_phase6_learning_promotion_pipeline.py -q` | `28 passed, 1 skipped, 1 warning in 25.42s` |
| MCP unit slice | `pytest tests/unit/api/test_tasks_mcp_bootstrap.py tests/unit/mcp/test_registry.py tests/unit/mcp/test_capability_contracts.py tests/unit/mcp/test_client.py tests/unit/mcp/test_endpoint_resolution.py -q` | `28 passed in 10.26s` |
| UI contract static check | `python scripts/ci/check_ui_contract.py` | Passed: UI import/execution boundaries valid |
| Capability smoke | `python scripts/capability_smoke_check.py` | Passed: entrypoints ok, no missing paths |
| Selector leakage | `python scripts/ci/check_selector_leakage.py` | Passed |

Warnings:

- Qdrant compatibility warning appeared because the server version could not be obtained. Tests still passed.
- One integration learning test was skipped; this is not a failure but should be documented in release evidence.

Not run in this audit:

- Full test suite.
- Full Phase9/Phase10 launch gates.
- Live Playwright UI E2E.
- Live browser/desktop real-world workflow.
- Real QLoRA training.
- Real MCP external server/browser smoke.
- Real Docker compose health validation.

## 10. Blockers

### Immediate blockers

- Default `.venv` import fails without `PYTHONPATH`.
- Worktree is dirty with many pre-existing changes, generated artifacts, `.pytest-tmp` deletions, and product-code modifications.
- Governance path drift: root `AI_ENGINEERING_CONSTITUTION.md` is missing while tracked constitution is under `Docs/`.
- Historical evidence and QLoRA metadata reference `D:\Projects\WorkFinder`.
- `src/aria/core/models/qlora_dataset.py` exists but is ignored/untracked.

### User-presentation blockers

- No current live UI E2E was rerun from `D:\Projects\ARIA`.
- No current scoped real-world workflow was rerun.
- No current Docker compose health evidence was generated.
- Frontend/backend endpoint alignment has static/current proof, but not current browser proof.
- HITL is tested in API slices, but no current human-facing UI flow was rerun.

### Original-vision blockers

- QLoRA has no successful current training, eval, adapter load, promotion, or rollback proof.
- Cognitive/self-improvement loop lacks a current before/after proof where learned behavior changes a future run.
- World model, adaptive planning, policy learning, and skill library are mostly additive/guarded/advisory without live scenario proof.
- General-purpose desktop/web/API/files/tools operation is not proven across domains.
- Release gates and staging soak/RUM/Lighthouse remain historical or missing.

## 11. Next Engineering Plan

| Step | Goal | Files/modules to inspect or modify later | Expected artifact/report | Acceptance criteria | Tests to run |
|---:|---|---|---|---|---|
| 1 | Stabilize current runtime | packaging/import config, `pyproject.toml`, run scripts, `Docs/AGENTS*`, dirty worktree review | `ARIA_RUNTIME_STABILIZATION_REPORT.md` | Default `.venv` import works or run command is officially documented; path drift is fixed/waived | Import smoke, capability smoke, selected unit suite |
| 2 | Build user-presentable demo path | task API/UI, WebSocket, HITL UI, evidence pack, one web/file/report workflow | `ARIA_USER_DEMO_EVIDENCE.md` | One end-to-end demo works from UI/API with evidence pack and HITL | API integration, UI contract, Playwright scoped E2E |
| 3 | Prove cognitive/self-improvement loop | learning engine, policy learning, skill library, planner/executor hooks | `ARIA_CLOSED_LOOP_LEARNING_PROOF.md` | Before/after scenario shows learned signal changes future behavior and rollback disables it | Learning integration, Phase43-52, new closed-loop E2E |
| 4 | Prove QLoRA loop | QLoRA dataset, pipeline, worker, dependencies, registry/deployer/runtime loader | `ARIA_QLORA_OPERATIONAL_PROOF.md` | Dataset -> train -> eval -> promote -> runtime load -> rollback all proven or QLoRA downgraded | QLoRA dataset tests, worker dry-run, tiny train smoke, inference eval |
| 5 | Prepare controlled beta release | Phase9/10 gates, Docker, observability, kill switches, docs | `ARIA_CONTROLLED_BETA_READINESS.md` | Fresh current evidence from `D:\Projects\ARIA`, no WorkFinder path drift, scoped beta runbook | Phase9/10 gates, soak subset, kill-switch drill, UI E2E |

## 12. Evidence Pack

### Files read or inspected

Required first files:

- [Docs/AGENTS.md](Docs/AGENTS.md)
- [Docs/AGENTS_LEDGER.md](Docs/AGENTS_LEDGER.md)
- [Docs/AI_ENGINEERING_CONSTITUTION.md](Docs/AI_ENGINEERING_CONSTITUTION.md)
- [ARIA_SELF_IMPROVEMENT_REALITY_AUDIT.md](ARIA_SELF_IMPROVEMENT_REALITY_AUDIT.md)
- [ARIA_MASTER_PIPELINE_REPORT.md](ARIA_MASTER_PIPELINE_REPORT.md)
- [README.md](README.md)
- [pyproject.toml](pyproject.toml)
- [requirements.txt](requirements.txt)
- [docker-compose.yml](docker-compose.yml)

Reports/artifacts inventoried or sampled:

- Root `PHASE*_REPORT*.md` and `*_DOC_SYNC_REPORT.md`.
- [docs/Persian/phases/reports](docs/Persian/phases/reports) including phase 00-55 reports.
- [docs/Persian/phases/reports/artifacts](docs/Persian/phases/reports/artifacts) inventory.
- [outputs/master_pipeline_evidence](outputs/master_pipeline_evidence) inventory.
- [reports](reports) inventory and selected UI/endpoint reports.
- [evidence](evidence) inventory.
- [config](config) inventory and relevant configs.
- [contracts](contracts) inventory.

Important limitation: large logs, binaries, screenshots, and every individual artifact under `reports/**` and `evidence/**` were inventoried and sampled where relevant, not exhaustively revalidated line-by-line. Claims from those artifacts are treated as historical unless a current command above reran them.

### Commands run

```powershell
Get-Content -Path C:\Users\paran\.codex\attachments\177617a7-fd1a-4ecc-a929-2e12398f0539\pasted-text.txt
Get-Content -Path docs/AGENTS.md
Get-Content -Path docs/AGENTS_LEDGER.md -Tail 120
Get-Content -Path docs/AI_ENGINEERING_CONSTITUTION.md
Get-Content -Path ARIA_SELF_IMPROVEMENT_REALITY_AUDIT.md
Get-Content -Path ARIA_MASTER_PIPELINE_REPORT.md -TotalCount 260
Get-Content -Path README.md
Get-Content -Path pyproject.toml
Get-Content -Path requirements.txt
Get-Content -Path docker-compose.yml
git status --short --branch
git log -1 --oneline
python --version
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -c "import aria; print(aria.__file__)"
$env:PYTHONPATH='D:\Projects\ARIA\src'; .\.venv\Scripts\python.exe -c "import aria; print(aria.__file__)"
Get-ChildItem -Path . -Recurse -File -Filter PHASE*_REPORT*.md
Get-ChildItem -Path . -Recurse -File -Filter *_DOC_SYNC_REPORT.md
Get-ChildItem -Path docs\Persian\phases\reports -Recurse -File
Get-ChildItem -Path outputs\master_pipeline_evidence,reports,evidence,config,contracts -Recurse -File
rg --files tests | rg "(brain|planner|executor|hand|hitl|policy|safety|memory|teacher|judge|learning|phase43|phase44|phase45|phase46|phase47|phase48|phase49|phase50|phase51|phase52|semantic|failure|structural|state_diff|world|hierarchical|skill|api_synthesis|qlora|adaptive|router|selector|mcp|api|ui|frontend|endpoint)"
rg --files src/aria scripts config data tests | rg "(phase43|phase44|phase45|phase46|phase47|phase48|phase49|phase50|phase51|phase52|semantic_success|success_semantics|unified_failure|structural|state_diff|world_model|adaptive|hierarchical|policy_learning|skill|synthesis|qlora|selector|router)"
Get-Content -Path data\qlora\runs.json
Get-Content -Path data\qlora\frozen_eval.json
Get-Content -Path data\llm\adaptive_router_state.json
Get-Content -Path src\aria\core\models\qlora_dataset.py -TotalCount 220
git check-ignore -v src/aria/core/models/qlora_dataset.py
git ls-files | Select-String -Pattern "AGENTS_LEDGER|AGENTS\.md|AI_ENGINEERING_CONSTITUTION"
Test-Path scripts\llm\train_unsloth_sft.py
Test-Path scripts\llm\train_axolotl_recipe.py
$env:PYTHONPATH='D:\Projects\ARIA\src'; .\.venv\Scripts\python.exe -m py_compile ...
$env:PYTHONPATH='D:\Projects\ARIA\src'; .\.venv\Scripts\python.exe -m pytest ... -q
$env:PYTHONPATH='D:\Projects\ARIA\src'; .\.venv\Scripts\python.exe scripts\ci\check_ui_contract.py
$env:PYTHONPATH='D:\Projects\ARIA\src'; .\.venv\Scripts\python.exe scripts\capability_smoke_check.py
$env:PYTHONPATH='D:\Projects\ARIA\src'; .\.venv\Scripts\python.exe scripts\ci\check_selector_leakage.py
Get-Date -Format "yyyy-MM-dd HH:mm:ss zzz"
```

### Tests run and results

- `py_compile` audited modules: passed.
- Phase43-52 targeted cognitive suite: `112 passed, 1 warning`.
- Core/API/MCP/QLoRA unit slice: `79 passed, 1 warning`.
- API/learning integration slice: `28 passed, 1 skipped, 1 warning`.
- MCP unit slice: `28 passed`.
- UI contract script: passed.
- Capability smoke: passed.
- Selector leakage check: passed.
- Default import smoke without `PYTHONPATH`: failed with `ModuleNotFoundError`.

### Reports inspected

- [ARIA_SELF_IMPROVEMENT_REALITY_AUDIT.md](ARIA_SELF_IMPROVEMENT_REALITY_AUDIT.md)
- [ARIA_MASTER_PIPELINE_REPORT.md](ARIA_MASTER_PIPELINE_REPORT.md)
- Phase reports 37-52 headings and first sections under [docs/Persian/phases/reports](docs/Persian/phases/reports)
- [reports/front_back_endpoint_audit_step3.json](reports/front_back_endpoint_audit_step3.json)
- [reports/ui_audit/playwright_user_e2e_20260217_204209/report.json](reports/ui_audit/playwright_user_e2e_20260217_204209/report.json)

### Claims downgraded

- "User-presentable" downgraded to `NOT_USER_PRESENTABLE_YET`.
- "QLoRA ready" downgraded to `QLORA_PIPELINE_IMPLEMENTED_NOT_PROVEN`.
- "Self-improving" downgraded to `SELF_IMPROVEMENT_PARTIAL`.
- "Phase9/10 release-ready" downgraded to controlled rollout candidate requiring current reruns.
- "All reports prove runtime" downgraded to historical/static unless rerun in this audit.

### Gaps found

- Import requires `PYTHONPATH`.
- Path drift: `WorkFinder` vs `ARIA`.
- Root constitution missing; tracked governance files are under `Docs/`.
- QLoRA dataset builder ignored/untracked.
- Missing Unsloth/Axolotl training scripts.
- Failed QLoRA run due missing `trl`.
- No current live UI E2E, Docker health, real-world workflow, QLoRA train, or production gate rerun.

### Ledger checkpoint

Completed: appended `[59] Current Reality Baseline Audit` to [Docs/AGENTS_LEDGER.md](Docs/AGENTS_LEDGER.md) with:

- timestamp: `1405-03-14 03:31:16 +03:30`
- files created/modified: `ARIA_CURRENT_REALITY_BASELINE.md`, `Docs/AGENTS_LEDGER.md`
- tests run: current targeted suites above
- headline verdict: architecture and targeted runtime slices are strong; not user-presentable yet; QLoRA pipeline implemented but not proven
- next recommended step: stabilize import/path drift and rerun one scoped UI/API E2E demo from `D:\Projects\ARIA`
