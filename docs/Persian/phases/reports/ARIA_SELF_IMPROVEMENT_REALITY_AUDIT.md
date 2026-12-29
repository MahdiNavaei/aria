# ARIA Self-Improvement Reality Audit

Generated: 1405-03-14 02:23:08 +03:30  
Workspace: `D:\Projects\ARIA`  
Audit posture: skeptical, evidence-backed, no product-code changes.

## 1. Executive Summary

ARIA is a stateful, event-driven agentic automation platform with explicit Brain, Eye, Hand, Memory/Learning, Teacher/Judge, HITL, Policy Wall, Reliability, MCP, API, WebSocket, and UI planes. The repository contains substantial implementation and historical verification evidence for deterministic orchestration, guarded execution, policy enforcement, HITL escalation, evidence packs, replay, observability, MCP tool selection, and controlled rollout readiness.

The hard truth is narrower than the reports sometimes imply:

- The core Brain/Eye/Hand runtime is implemented and historically tested, but most historical phase claims need a current full rerun before being treated as live readiness evidence.
- The self-improvement loop is real in parts: traces and events feed learning handlers; skills, policies, UI references, learning artifacts, judge gates, shadow/canary states, rollback drills, and rollout manifests exist. It is not proven as a fully closed autonomous loop that reliably changes future behavior end to end in production-like runs.
- QLoRA/fine-tuning is partial. There is a run registry, CLI, background worker, TRL command generation, hygiene guardrails, evaluation gate, promotion registry, and E2E feedback queuing. There is no verified evidence in this audit that a real adapter was trained, evaluated by inference, loaded into runtime Brain/selector/vision components, shadowed, promoted, and then measurably changed behavior with rollback.
- The project is best classified as `SAFETY_RELIABILITY_HARDENED`, `SELF_IMPROVEMENT_PARTIAL`, and `CONTROLLED_ROLLOUT_READY_WITH_CURRENT_RERUN_REQUIRED`, not as fully production-ready or QLoRA-ready.

Primary sources used include [docs/AGENTS_LEDGER.md](docs/AGENTS_LEDGER.md), [docs/AGENTS.md](docs/AGENTS.md), [docs/AI_ENGINEERING_CONSTITUTION.md](docs/AI_ENGINEERING_CONSTITUTION.md), [ARIA_MASTER_PIPELINE_REPORT.md](ARIA_MASTER_PIPELINE_REPORT.md), [outputs/master_pipeline_evidence/manifest.json](outputs/master_pipeline_evidence/manifest.json), [outputs/master_pipeline_evidence/brain_eye_hand_wiring.json](outputs/master_pipeline_evidence/brain_eye_hand_wiring.json), [outputs/master_pipeline_evidence/qlora_training_catalog.json](outputs/master_pipeline_evidence/qlora_training_catalog.json), [config/qlora.yaml](config/qlora.yaml), [src/aria/core/models/qlora_pipeline.py](src/aria/core/models/qlora_pipeline.py), [scripts/llm/qlora_background_worker.py](scripts/llm/qlora_background_worker.py), [scripts/llm/manage_qlora_pipeline.py](scripts/llm/manage_qlora_pipeline.py), [src/aria/core/memory/manager.py](src/aria/core/memory/manager.py), [src/aria/core/learning/__init__.py](src/aria/core/learning/__init__.py), and [src/aria/core/learning_artifacts/promotion.py](src/aria/core/learning_artifacts/promotion.py).

## 2. Architecture Reality Map

| Plane | Purpose | Principal files/modules | Runtime status | Evidence status | Reality verdict |
|---|---|---|---|---|---|
| Brain | Plans, reasons, executes graph nodes, observes state, escalates HITL | [src/aria/core/brain/graph.py](src/aria/core/brain/graph.py), `src/aria/core/brain/nodes/*` | Implemented | Historical unit/integration/E2E and hardening reports | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| Eye | Perception, screenshots, OCR/VLM fallback, UI reference evidence | [src/aria/core/eye/eye.py](src/aria/core/eye/eye.py), browser/vision adapters | Implemented, some VLM proof unclear | Historical phase and wiring evidence | `PARTIAL` |
| Hand | Deterministic tool/capability execution, rollback, policy checks | [src/aria/core/hand/executor.py](src/aria/core/hand/executor.py), [src/aria/adapters/browser/adapter.py](src/aria/adapters/browser/adapter.py) | Implemented and hardened | Hand V2 report plus targeted tests | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| Memory | Working, episodic, semantic memory and context assembly | [src/aria/core/memory/manager.py](src/aria/core/memory/manager.py), `working.py`, `episodic.py`, `semantic.py`, `context_assembler.py` | Implemented; planner uses context | Unit and integration tests exist | `PARTIAL` |
| Learning | Event-driven skill extraction, policy learning, UI reference refinement | [src/aria/core/learning/__init__.py](src/aria/core/learning/__init__.py), `engine.py`, `skill_extractor.py`, `policy_learner.py`, `uiref_refiner.py` | Implemented | Integration tests and reports | `PARTIAL` |
| Teacher/Judge | Critique, scoring, learning gates, counters, runtime linkage | `src/aria/core/teacher_judge/*` | Implemented | Reports and tests referenced | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| Learning artifacts | Proposed policy patches, memory notes, eval cases, shadow/canary/promotion/rollback | [src/aria/core/learning_artifacts/models.py](src/aria/core/learning_artifacts/models.py), [src/aria/core/learning_artifacts/registry.py](src/aria/core/learning_artifacts/registry.py), [src/aria/core/learning_artifacts/promotion.py](src/aria/core/learning_artifacts/promotion.py) | Implemented with guarded promotion | Phase6/6.1 reports and tests | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| QLoRA | Continual fine-tuning queue, training command generation, eval/promotion metadata | [src/aria/core/models/qlora_pipeline.py](src/aria/core/models/qlora_pipeline.py), [scripts/llm/qlora_background_worker.py](scripts/llm/qlora_background_worker.py), [config/qlora.yaml](config/qlora.yaml) | Partial | Unit tests and static catalog; no real adapter proof observed | `QLORA_PARTIAL` |
| Policy Wall | Safety gate, action firewall, domain/runtime policy, permissions | `src/aria/core/policy_wall/*`, `src/aria/core/security/*`, [config/policy_wall.yaml](config/policy_wall.yaml), [config/safety.yaml](config/safety.yaml) | Implemented | Historical hardening tests | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| HITL | Human approval/correction workflow and auditability | `src/aria/core/hitl/*`, brain HITL node, API/UI routes | Implemented | HITL V2 hardening evidence | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| Reliability | Kafka/Redis, replay, DLQ, idempotency, circuit breakers, evidence | `src/aria/core/events/*`, Redis state store, replay scripts, evidence modules | Implemented | Phase2/2.5/Phase9/10 reports | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| MCP | Tool registry, capability contracts, selector, task bootstrap | `src/aria/core/mcp/*`, [config/mcp_registry.yaml](config/mcp_registry.yaml), [config/mcp_capability_contracts.yaml](config/mcp_capability_contracts.yaml) | Implemented | Ledger entries [56.16]-[56.18] | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| API/UI | FastAPI, WebSocket, Next frontend, metrics and task APIs | [src/aria/api/main.py](src/aria/api/main.py), [src/aria/api/routes/tasks.py](src/aria/api/routes/tasks.py), [src/aria/api/websocket/server.py](src/aria/api/websocket/server.py), `frontend/*` | Implemented | UI audit and phase reports | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |

## 3. A. Original Goal vs Current Reality

Verdict values are limited to the requested vocabulary.

| # | Capability / original goal | Current reality | Verdict |
|---:|---|---|---|
| 1 | General-purpose task execution | Brain graph, task API, adapters, and real-world scenario runners exist; proof is strongest for selected workflows, not arbitrary task domains. | `PARTIAL` |
| 2 | Web automation | Browser adapter, Hand executor, policy guards, and Digikala/UI E2E evidence exist; needs current rerun for live readiness. | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| 3 | Desktop automation | Desktop/file/Windows paths exist and were exercised historically; current live desktop proof was not rerun in this audit. | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| 4 | Tool/MCP orchestration | MCP registry, capability contracts, selector, bootstrap, governance tests, and connect smoke evidence exist. | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| 5 | Brain planning and reasoning | Planner/reasoner/executor/observer/HITL graph nodes are implemented and hardened. | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| 6 | Eye perception, OCR, VLM fallback | Eye plane and sanitizer wiring exist; full current OCR/VLM runtime quality evidence is incomplete. | `PARTIAL` |
| 7 | Hand deterministic execution | Capability contracts, rollback, policy checks, evidence records, and hardening tests exist. | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| 8 | HITL escalation and correction | HITL is first-class in Brain/API/UI and hardening reports; live rerun not performed here. | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| 9 | Memory of past executions | Working/episodic/semantic memory and planner context injection exist; universal end-of-run experience persistence is not fully proven. | `PARTIAL` |
| 10 | Learning from successes/failures | Event handlers learn skills, policies, and UI references; closed-loop behavioral improvement proof is partial. | `PARTIAL` |
| 11 | Teacher/Judge critique and gating | Runtime linkage, counters, judge-gated artifacts, and reports exist. | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| 12 | Learning artifact creation | Policy patch, memory note, eval case artifact models and registries exist with state transitions. | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| 13 | Artifact validation, shadow, canary, promotion, rollback | Promotion service, rollout states, rollback triggers, drills, and gates exist; production auto-apply remains guarded. | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| 14 | QLoRA dataset generation | Real-world scenario can append feedback JSONL and queue a coder run; no complete train/validation/test dataset pipeline was verified. | `PARTIAL` |
| 15 | QLoRA training execution | CLI and idle-aware worker can build/launch external TRL command; no verified trained adapter artifact observed, and Unsloth/Axolotl scripts are missing. | `PARTIAL` |
| 16 | QLoRA adapter registry | JSON registry and hot-swap metadata exist; no observed runtime inference adapter loading path. | `PARTIAL` |
| 17 | QLoRA pre/post evaluation | Benchmark-file gate exists; no verified real inference pre/post eval harness was observed. | `PARTIAL` |
| 18 | QLoRA shadow/canary/promotion | Model deployer and hot-swap IDs exist; no proof of adapter-loaded shadow/canary runtime behavior. | `STUB_OR_SCAFFOLD` |
| 19 | Continuous self-improvement | Multiple loop components exist; end-to-end automatic future-behavior change remains unproven. | `PARTIAL` |
| 20 | Safety/Policy Wall | Safety, policy wall, permissions, signing, allowlists, and action firewall are implemented. | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| 21 | Sandbox and least privilege | Sandbox probes, remote runner allowlist, permissions, rollback helpers, and Phase6.1 evidence exist; current host enforcement was not rerun. | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| 22 | Evidence packs and manifests | Evidence pack generation, manifests, redaction, hashes, and master pipeline evidence exist. | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| 23 | Replay/eval/regression | Replay, eval cases, regression gates, and deterministic checks exist historically. | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| 24 | Observability dashboards/metrics | Metrics APIs, dashboards, telemetry docs, Prometheus-style artifacts exist; local `promtool` gap is recorded. | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| 25 | Controlled rollout and kill switch | Phase9/10 rollout, kill-switch, canary, drills, feature flags, and gates exist. | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| 26 | Real-world E2E | Digikala and UI real-world artifacts exist; current full real-world rerun was not executed in this audit. | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |

## 4. B. Self-Improvement Loop Audit

| Loop step | Files / modules | Format / persisted artifact | Tests / evidence | Runtime wired? | Real run evidence? | Changes future behavior? | Rollback? | Verdict |
|---|---|---|---|---|---|---|---|---|
| Task execution | [src/aria/api/routes/tasks.py](src/aria/api/routes/tasks.py), [src/aria/core/brain/graph.py](src/aria/core/brain/graph.py), [src/aria/core/hand/executor.py](src/aria/core/hand/executor.py) | Task state, execution events, evidence packs | Phase3-5, Brain/Hand V2, Digikala E2E | Yes | Yes, historical | Indirectly, via traces/learning | Hand rollback and replay | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| Traces and events | Event bus modules, Redis state store, evidence modules | Kafka/Redis/events/evidence JSON | Phase1/2/2.5, replay reports | Yes | Yes, historical | Feeds learning handlers | DLQ/replay/quarantine | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| Classification | Learning handlers, error taxonomy, effect tracking | Classified trace summaries, learning effect records | [tests/unit/core/learning/test_effect_tracking.py](tests/unit/core/learning/test_effect_tracking.py) and learning tests | Yes, partial | Digikala KPI evidence | Can influence learning decisions | Guardrails/rollback states | `PARTIAL` |
| Teacher/Judge | `src/aria/core/teacher_judge/*`, runtime linkage | Critiques, scores, counters, judge refs | Hardening reports and UI audit teacher files | Yes | Yes, historical | Gates artifacts and decisions | Rollback counters/signals | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| Learning event | [src/aria/core/learning/__init__.py](src/aria/core/learning/__init__.py), [src/aria/core/learning/engine.py](src/aria/core/learning/engine.py) | Event subscriptions and handler outputs | [tests/integration/test_learning.py](tests/integration/test_learning.py) | Yes | Partial | Skills/policies/UIRefs can be persisted | Guardrails rollback | `PARTIAL` |
| Artifact proposal | [src/aria/core/learning_artifacts/models.py](src/aria/core/learning_artifacts/models.py), registry/promotion service | `policy_patch`, `memory_note`, `eval_case` JSON plus audit summaries | Phase6/6.1 tests and artifacts | Yes | Historical artifacts exist | Potentially, after promotion | Registry transition rollback | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| Validation/eval | [src/aria/core/learning_artifacts/promotion.py](src/aria/core/learning_artifacts/promotion.py), eval scripts, judge gates | Eval report paths, signatures, lint reports | Phase6/6.1, Phase10 gates | Yes | Historical | Blocks unsafe changes | Failed transitions retained | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| Shadow/canary/promotion | Promotion service, feature flags, rollout files | Artifact states: `shadow`, `canary`, `staged`, `promoted` | Phase6/6.1 canary/rollback tests | Yes, guarded | Historical/drill evidence | Yes only for promoted artifacts | Automatic rollback triggers | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| Behavior change | Memory manager, semantic memory, policy learner, UIRef refiner, policy patch flags | Skills, policies, locator updates, flags | Learning integration tests | Partially | Partial | Yes for selected learned items; not proven universally | Guardrails and artifact rollback | `PARTIAL` |
| Rollback | Promotion service, rollout evaluator, permissions rollback, kill switches | Rollout event JSONL, rollback reasons, drill logs | Phase6.1/Phase9/Phase10 drills | Yes | Historical | Reverts/blocks learned artifact activation | Yes | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |

Bottom line: the loop has real infrastructure, but the fully autonomous claim is too strong. The correct classification is `SELF_IMPROVEMENT_PARTIAL`.

## 5. C. QLoRA / Fine-Tuning Reality Audit

Blunt verdict: `QLORA_PARTIAL`.

| Subsystem | Evidence | Reality |
|---|---|---|
| Configuration | [config/qlora.yaml](config/qlora.yaml) defines roles, thresholds, chunking, background constraints, deployment strategy, and gates. | Real config exists. |
| Run lifecycle | [src/aria/core/models/qlora_pipeline.py](src/aria/core/models/qlora_pipeline.py) persists runs to `data/qlora/runs.json` and supports create, set datasets, mark trained, evaluate, promote, requeue, pause, and fail. | Real lifecycle metadata exists. |
| CLI | [scripts/llm/manage_qlora_pipeline.py](scripts/llm/manage_qlora_pipeline.py) supports `create`, `mark-trained`, `build-train-cmd`, `evaluate`, `promote`, `list`. | Real CLI exists. |
| Background worker | [scripts/llm/qlora_background_worker.py](scripts/llm/qlora_background_worker.py) normalizes CWD, checks resources, picks pending runs, launches training chunks, and records pause/failure/completion. | Real worker exists. |
| Training command | TRL command generation uses `python -m trl.scripts.sft` with 4-bit PEFT/LoRA args. | Real command generation, but external training not proven. |
| Dataset path | Scenario runner queues `data/llm/feedback/web_agentic_feedback.jsonl`; pipeline falls back to `data/llm/feedback/default.jsonl`. | Partial dataset flow; no robust split/curation/eval dataset proof. |
| Hygiene | [src/aria/core/models/qlora_hygiene.py](src/aria/core/models/qlora_hygiene.py) blocks sensitive personalization signals and frozen-eval drift. | Real guardrails exist. |
| Eval | Pipeline reads benchmark JSON and checks thresholds/regression. | Partial. This is not proof of real model inference evaluation. |
| Registry/deployment | [src/aria/core/models/registry.py](src/aria/core/models/registry.py), [src/aria/core/models/deployer.py](src/aria/core/models/deployer.py), [src/aria/core/models/hot_swap.py](src/aria/core/models/hot_swap.py). | Metadata and in-memory slot switching exist; adapter loading into runtime inference was not found. |
| Missing scripts | `scripts/llm/train_unsloth_sft.py` and `scripts/llm/train_axolotl_recipe.py` were referenced by builders but not present. | Missing backend implementations. |
| Operational proof | Ledger entry [34.3] says QLoRA worker is optional and not a startup gate. Ledger entry [40.1] says QLoRA was `Tier C / Not Proven`. | Historical record already admits QLoRA was not proven. |

QLoRA is not `QLORA_REAL_AND_WIRED`. It has useful scaffolding and some executable paths, but it is not production-proven self-improving fine-tuning.

## 6. D. Memory Audit

| Memory type | Files | Purpose | Runtime use | Tests / evidence | Limitations | Verdict |
|---|---|---|---|---|---|---|
| Working memory | [src/aria/core/memory/working.py](src/aria/core/memory/working.py) | Recent observations/actions via Redis state store with fallback | Brain/planner/session flows | [tests/unit/test_working_memory.py](tests/unit/test_working_memory.py) | Current Redis-backed live proof not rerun | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| Episodic memory | [src/aria/core/memory/episodic.py](src/aria/core/memory/episodic.py) | Similar experiences and outcome recall through Mem0 | MemoryManager and job apply service | [tests/unit/test_episodic_memory.py](tests/unit/test_episodic_memory.py) | Universal run finalization/save not fully proven | `PARTIAL` |
| Semantic memory | [src/aria/core/memory/semantic.py](src/aria/core/memory/semantic.py) | Skills, policies, knowledge, UI refs/artifacts | Planner context and learning handlers | [tests/unit/test_semantic_memory.py](tests/unit/test_semantic_memory.py) | Future behavior improvement proven only in slices | `PARTIAL` |
| Context assembly | [src/aria/core/memory/context_assembler.py](src/aria/core/memory/context_assembler.py), [src/aria/core/memory/manager.py](src/aria/core/memory/manager.py) | Deterministic token-budgeted context | Planner calls `build_context` | [tests/unit/test_memory_advanced.py](tests/unit/test_memory_advanced.py), [tests/unit/test_planner.py](tests/unit/test_planner.py) | No current full Brain run rerun | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| Consolidation | [src/aria/core/memory/consolidation.py](src/aria/core/memory/consolidation.py) | Promote important working memory to episodic memory | Worker module exists | Unit references exist | Runtime scheduling/effect not fully verified here | `PARTIAL` |
| Learning-to-memory | Learning engine, skill extractor, policy learner, UIRef refiner | Convert events/corrections/traces into stored learned items | Yes for handlers | [tests/integration/test_learning.py](tests/integration/test_learning.py) | Closed-loop production behavior proof partial | `PARTIAL` |
| QLoRA memory | QLoRA feedback dataset/runs | Queue training from real-world feedback | Scenario runner queues feedback run | Historical E2E references | Not integrated as memory retrieval or runtime adapter behavior | `PARTIAL` |

## 7. E. Agent Capability Audit

| Capability area | Implemented evidence | Known gaps | Verdict |
|---|---|---|---|
| Planning | Brain graph and planner node with memory context | Current full rerun needed; generality not proven across arbitrary tasks | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| Reasoning | Reasoner node, LLM routing, model selection history | Quality depends on model/runtime config; not audited by live eval here | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| Execution | Hand executor, capability schemas, adapters, rollback | Live capability matrix rerun not executed | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| Observation | Eye and observer paths, evidence summaries | Full current VLM/OCR path proof incomplete | `PARTIAL` |
| HITL | First-class escalation and UI/API | Current end-to-end human workflow not rerun | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| Tool selection | MCP selector, contracts, config, metrics, selection learning | Needs current connect smoke for all configured tools | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| Learning | Event learning, policies, skills, UIRef updates | Closed-loop future behavior remains partial | `PARTIAL` |
| Safety | Policy wall, safety gate, permissions, signing, allowlists | Needs current full gate rerun | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| Reliability | Kafka/Redis, replay, DLQ, chaos/retry evidence | Historical evidence only in this audit | `IMPLEMENTED_BUT_NEEDS_CURRENT_RERUN` |
| Production rollout | Phase9/10 docs, gates, kill switches, drills | Real staging soak/RUM and current rerun remain gaps | `PARTIAL` |

## 8. F. Report vs Reality Check

| Claim family | Reported evidence | Reality check | Risk |
|---|---|---|---|
| Master pipeline coverage | [outputs/aria_report_coverage.json](outputs/aria_report_coverage.json) reports 420 files, 413 Python, 0 missing files, coverage pass. | Useful static coverage; not equivalent to runtime correctness. | Medium |
| Brain-Eye-Hand wiring | [outputs/master_pipeline_evidence/brain_eye_hand_wiring.json](outputs/master_pipeline_evidence/brain_eye_hand_wiring.json) reports brain_to_eye 5, brain_to_hand 4, eye_to_sanitizer 32, hand_to_adapters 53, policy_points 166. | Strong wiring inventory; not a substitute for current live E2E. | Medium |
| Phase10 readiness | Ledger says READY FOR V1 WITH CONTROLLED ROLLOUT. | Accept only as controlled rollout readiness with rerun/staging evidence requirements. | High if treated as unrestricted production approval |
| QLoRA pipeline | Static catalog found QLoRA references. | Catalog existence does not prove training, adapter load, inference eval, or behavior change. | High |
| Learning artifacts | Phase6/6.1 artifacts and tests exist. | Artifact lifecycle is real; autonomous behavior change remains partial and guarded. | Medium |
| Real-world Digikala | Run109 and scenario outputs show fixes and KPI movement. | Important real evidence; still one domain and historical. | Medium |
| Observability | Dashboards/metrics docs and artifacts exist. | `promtool` was missing locally in prior evidence; live telemetry not rerun here. | Medium |
| Path consistency | Some reports refer to `D:/Projects/WorkFinder`; current workspace is `D:/Projects/ARIA`. | Path drift must be treated as a reproducibility discrepancy. | Medium |
| Constitution path | `docs/AGENTS.md` mentions `AI_ENGINEERING_CONSTITUTION.md`; actual file observed at [docs/AI_ENGINEERING_CONSTITUTION.md](docs/AI_ENGINEERING_CONSTITUTION.md), while root file was not found in this audit. | Governance reference mismatch. | Medium |
| Ledger recency | Ledger header can be stale while tail entries [56]/[57] are more recent. | Resume should use latest verified tail entry, not only header. | Medium |

## 9. G. Current Project State Classification

| Classification | Applies? | Reason |
|---|---:|---|
| `SAFETY_RELIABILITY_HARDENED` | Yes | Policy Wall, Hand rollback, HITL, replay, evidence, governance, MCP, and reliability hardening reports exist. |
| `SELF_IMPROVEMENT_PARTIAL` | Yes | Learning and artifact loops exist, but full autonomous future-behavior change is not proven end to end. |
| `CONTROLLED_ROLLOUT_READY_WITH_CURRENT_RERUN_REQUIRED` | Yes | Phase10 says controlled rollout ready; current gate rerun and real staging evidence are still required. |
| `QLORA_READY` | No | No verified real adapter training, inference eval, runtime load, shadow/canary, promotion, or behavior-change proof. |
| `GENERAL_PRODUCTION_READY` | No | Current full gate rerun, staging soak/RUM, QLoRA proof, and path-governance cleanup remain open. |

## 10. Phase-by-Phase Reality Summary

| Phase | Purpose | Key files/modules/artifacts | Reported verification | Reality status |
|---|---|---|---|---|
| Phase0 | System contract, governance, foundation | Phase0 reports, governance scripts, docs | 34 unit/script passed; 9 integration passed; addendum 19 and 5 passed | Done historically; current rerun needed |
| Phase1 | Events/data/HITL foundation | Event models, HITL routes, state store | 17 passed, 7 passed, HITL 15 unit and 6 integration, failover drill | Done historically; current rerun needed |
| Phase2 | Reliability, Kafka/event bus, replay | Event bus, replay CLI, DLQ | 12 reliability unit, 3 integration trio, 6 Kafka, 9 event tests, 1 replay CLI | Done historically; current rerun needed |
| Phase2.5 | Reliability hardening | Chaos/retry/replay hardening | 34 unit, 11 integration/chaos | Done historically; current rerun needed |
| Phase3 | Brain | Brain graph/nodes/contracts | 91 unit, 8 integration, 2 E2E | Done historically; current rerun needed |
| Phase4 | Eye | Eye/perception/evidence/sanitizer | 29 unit, 5 integration, 2 E2E; strict signing expected fail/pass behavior | Partial for live VLM/OCR proof |
| Phase5 | Hand | Hand executor, adapters, safety | 13 unit, 3 integration, 3 E2E | Done historically; current rerun needed |
| Phase6 | Learning artifacts | Artifact schema, signing, promotion, shadow/canary/rollback | 11 unit, 4 integration, 4 E2E | Implemented; behavior-change proof partial |
| Phase6.1 | Learning rollout hardening | Remote runner allowlist, sandbox probe, break-glass, attribution | 24 unit, 10 integration, 1 E2E | Implemented; current rerun needed |
| Phase7 | Further hardening/readiness | Phase7 reports and tests | 15 unit, 4 integration, 1 E2E | Done historically; current rerun needed |
| Phase8 | Observability/monitoring | Dashboards, telemetry, Prometheus artifacts | 4 unit, 2 integration; `promtool` unavailable | Partial due local tool gap |
| Phase9 | Launch gating | CI gates, contracts, permissions, soak/canary/kill-switch docs | Report says unit/integration/E2E/gates pass | Gaps: real Lighthouse/RUM, 24h/48h soak, Redis permission state, attribution propagation |
| Phase10 | Controlled rollout readiness | Load/soak/canary evidence, incident drills, launch checklist | Phase10 tests/gates pass; readiness says controlled rollout ready | Not unrestricted production-ready; real staging evidence remains |
| Phase36 | Hybrid LLM runtime/model selection | LLM router/model selection docs and tests | Historical phase evidence | Implemented historically; current rerun needed |
| Phase37 | Adaptive routing and continual QLoRA | QLoRA configs, adaptive selector, feedback scripts | Catalog/static references and unit tests | QLoRA partial, not proven |
| Phase38 | Continual QLoRA pipeline and release gates | QLoRA pipeline, hygiene, eval gates | Unit tests and reports | Partial; no real adapter proof |
| Phase39 | Background QLoRA orchestrator | QLoRA worker and Windows task | Worker exists; optional, prior startup crash fixed | Partial; training not proven |
| Phase43-55 | Advanced cognitive/capability phases | Ledger phase timeline and reports | Historical reports | Treat as artifact-backed but needing current rerun |
| Phase56 | MCP and Digikala hardening | MCP stack, Brain executor artifact projection, learning KPI | MCP 13/11/29/12 passes; Digikala E2E 1 pass; learning 66 + 1 E2E | Strong recent evidence; still targeted domain |
| Phase57 | Project knowledge capsule | Ledger capsule over 407 files and 64 reports | 0 read failures reported | Useful onboarding summary; not runtime proof |

## 11. Hardening and Real-World Evidence

| Artifact / report | Path | Known metadata | Scope / purpose | Verification notes |
|---|---|---|---|---|
| Master pipeline report | [ARIA_MASTER_PIPELINE_REPORT.md](ARIA_MASTER_PIPELINE_REPORT.md) | Generated UTC 2026-02-21T01:32:18+00:00; evidence dir `outputs/master_pipeline_evidence` | Whole-project architecture/evidence report | Artifact exists; static + generated evidence, not current live proof |
| Master manifest | [outputs/master_pipeline_evidence/manifest.json](outputs/master_pipeline_evidence/manifest.json) | Git SHA `58c7269fc939719a6ff2a503ab74ddf80db2f781` per prior audit context | Evidence hashes | Artifact exists |
| Brain-Eye-Hand wiring | [outputs/master_pipeline_evidence/brain_eye_hand_wiring.json](outputs/master_pipeline_evidence/brain_eye_hand_wiring.json) | Counts: brain_to_eye 5, brain_to_hand 4, eye_to_sanitizer 32, hand_to_adapters 53, policy_points 166 | Wiring inventory | Artifact exists |
| QLoRA catalog | [outputs/master_pipeline_evidence/qlora_training_catalog.json](outputs/master_pipeline_evidence/qlora_training_catalog.json) | Status found by static scan | QLoRA references | Artifact exists; not training proof |
| Brain hardening V2 | [BRAIN_REFACTOR_REPORT_V2.md](BRAIN_REFACTOR_REPORT_V2.md) | 71 passed; regression 41 passed / 5 skipped | Brain hardening | Artifact exists: report referenced by ledger |
| Hand hardening V2 | [HAND_HARDENING_REPORT_V2.md](HAND_HARDENING_REPORT_V2.md) | Unit guards 6, Hand unit 36, browser adapter 33, executor 6, integration 5, E2E-ish 1 | Hand hardening | Artifact exists: report referenced by ledger |
| HITL hardening V2 | [HITL_HARDENING_REPORT_V2.md](HITL_HARDENING_REPORT_V2.md) | Unit 49, integration 6, E2E-ish 1, worker exit 0 | HITL hardening | Artifact exists: report referenced by ledger |
| Digikala E2E run109 | [reports/e2e_digikala](reports/e2e_digikala), [reports/scenario_outputs_run109_digikala](reports/scenario_outputs_run109_digikala) | Ledger [56.20] says acceptance 66 passed and real E2E 1 passed | Real-world extraction/write Excel learning evidence | Artifact exists; strong domain-specific evidence |
| UI audit run | [reports/ui_audit](reports/ui_audit) | Multiple Playwright runs, screenshots, logs, teacher files | API/UI/E2E evidence | Artifact exists; not fully revalidated here |
| Phase10 evidence | [evidence/phase10](evidence/phase10) | Gate result, manifest, drills, health badge | Controlled rollout readiness | Artifact exists; current rerun not done here |
| Phase9 evidence | [evidence/phase9](evidence/phase9) | Kill-switch drill and launch-gate artifacts | Launch readiness | Artifact exists; current rerun not done here |

## 12. Dependencies and Orchestration

| Area | Evidence | Status |
|---|---|---|
| Kafka / Redpanda | Event bus, phase reports, UI audit logs, Docker orchestration references | Implemented historically; current broker run not verified here |
| Redis | State store, memory, UI audit logs, Docker orchestration references | Implemented historically; current Redis permission/state issue remains a known Phase9 gap |
| Docker / orchestration | Compose/config docs and run scripts | Artifact-backed; live compose run not executed here |
| LangGraph / Brain orchestration | Brain graph and nodes | Implemented; current full rerun needed |
| FastAPI | API main/routes/tasks/metrics | Implemented; current API smoke not run here |
| WebSocket | API WebSocket server, UI audit ws artifacts | Implemented; current reconnect/live test not run here |
| Next frontend | UI artifacts and reports | Implemented; current UI E2E not run here |
| MCP | Registry/contracts/selector/bootstrap | Implemented; ledger recent smoke evidence exists |
| Mem0 / vector memory | Episodic/semantic memory modules | Implemented; current external/vector backend live check not run |
| QLoRA stack | TRL/PEFT/bitsandbytes/accelerate in config | Configured; real training not proven |

## 13. Done / In Progress / Planned / Missing

### Done

- Brain, Eye, Hand, HITL, Policy Wall, reliability, API/UI, MCP, learning artifacts, and memory planes have implemented code paths and historical test evidence.
- Evidence pack, manifest, redaction, replay, and rollback concepts are implemented across the system.
- MCP governance and Digikala hardening have relatively recent ledger evidence.
- Learning artifact lifecycle includes proposed, judged, shadow, canary, staged, promoted, rolled_back, and retired states.
- QLoRA has run lifecycle metadata, CLI, background worker, hygiene guards, and evaluation/promotion metadata.

### In Progress / Ambiguous

- Full self-improvement loop from task trace to behavior change is partial.
- Memory impacts planner context, but universal persistence of every execution into future behavior is not fully proven.
- Teacher/Judge is integrated as gating/runtime linkage, but current live rerun evidence was not produced in this audit.
- Observability is implemented but local Prometheus tooling and live dashboards need current validation.
- Phase9/10 readiness is controlled-rollout readiness, not unrestricted production approval.
- Historical report paths sometimes reference `D:/Projects/WorkFinder` while current workspace is `D:/Projects/ARIA`.

### Planned / Follow-up

- Current full gate rerun: unit, integration, selected E2E, Phase9/10 gates, MCP connect smoke, API/UI smoke.
- Real staging or staging-like soak with current code and current workspace paths.
- QLoRA proof run from dataset generation through adapter training, inference eval, shadow/canary, promotion, runtime load, behavior-change measurement, and rollback.
- Close-loop learning proof using one controlled scenario where a learned policy/skill/UIRef changes a later Brain/Hand decision.
- Governance cleanup for constitution path and ledger header recency.

### Missing

- Root-level `AI_ENGINEERING_CONSTITUTION.md`; observed constitution is [docs/AI_ENGINEERING_CONSTITUTION.md](docs/AI_ENGINEERING_CONSTITUTION.md).
- `scripts/llm/train_unsloth_sft.py`.
- `scripts/llm/train_axolotl_recipe.py`.
- Verified real QLoRA trained adapter artifact and runtime loading path.
- Verified current full real-world E2E rerun for the whole project.

## 14. H. Prioritized Next-Step Plan

| Priority | Goal | Files / areas | Expected output | Acceptance criteria | Tests / commands |
|---:|---|---|---|---|---|
| 1 | Establish current truth baseline | Tests, phase gates, MCP, API/UI | Current evidence pack | All selected tests/gates pass or failures documented | `python -m pytest ...`, Phase9/10 gate scripts, MCP smoke, API/UI smoke |
| 2 | Prove closed-loop learning | Learning engine, memory, artifact promotion, planner/hand | One scenario where learned item changes a later decision | Before/after run shows deterministic changed behavior with rollback path | Integration + E2E learning scenario |
| 3 | Prove or downgrade QLoRA | QLoRA pipeline, worker, model registry/deployer, runtime LLM router | Real adapter artifact or explicit no-QLoRA readiness decision | Train -> eval -> shadow -> canary -> promote -> runtime load -> rollback demonstrated | QLoRA operational proof suite |
| 4 | Fix governance/path drift | [docs/AGENTS.md](docs/AGENTS.md), [docs/AI_ENGINEERING_CONSTITUTION.md](docs/AI_ENGINEERING_CONSTITUTION.md), ledger header | Consistent constitution path and resume pointer | No ambiguous governance reference | Governance lint/check script |
| 5 | Validate production-like rollout | Phase9/10 docs/evidence, Docker, telemetry, UI | Staging runbook evidence | 24h/48h soak or explicit scoped alternative, RUM/Lighthouse, kill-switch drill | Phase10 profile scripts and external monitoring checks |

## 15. I. Evidence Pack

### Summary of intent

Create a skeptical, self-contained Markdown reality audit of ARIA's self-improvement, memory, QLoRA, agent capability, reports, and readiness status, and update the project ledger with a concise checkpoint.

### Changed files

- Added: [ARIA_SELF_IMPROVEMENT_REALITY_AUDIT.md](ARIA_SELF_IMPROVEMENT_REALITY_AUDIT.md)
- Modified: [docs/AGENTS_LEDGER.md](docs/AGENTS_LEDGER.md)

### Commands run

Commands executed from `D:\Projects\ARIA` unless otherwise noted:

```powershell
Get-Content -Path C:\Users\paran\.codex\attachments\67c635d8-95c5-4e47-96f6-f3d2f4672e31\pasted-text.txt
Get-Content -Path docs/AGENTS.md
if (Test-Path AI_ENGINEERING_CONSTITUTION.md) { Get-Content -Path AI_ENGINEERING_CONSTITUTION.md } else { Write-Output 'MISSING: AI_ENGINEERING_CONSTITUTION.md' }
Get-Content -Path docs/AGENTS_LEDGER.md -Tail 260
Get-Content -Path src/aria/core/learning/__init__.py
rg -n "setup_learning|LearningEngine|SkillExtractor|PolicyLearner|UIRefRefiner|LearningPromotionService|propose|promote|canary|rollback|MemoryManager|save_experience|build_context|qlora|QLoRA|HotSwap|ModelRegistry" src/aria tests scripts config docs/AGENTS_LEDGER.md
Get-ChildItem -Path reports,outputs,docs -Recurse -File -ErrorAction SilentlyContinue | Select-Object FullName,Length,LastWriteTime | Sort-Object FullName
Get-Content -Path docs/AI_ENGINEERING_CONSTITUTION.md
Get-Date -Format "yyyy-MM-dd HH:mm:ss zzz"
git status --short
.\.venv\Scripts\python.exe -m py_compile scripts\llm\manage_qlora_pipeline.py scripts\llm\qlora_background_worker.py src\aria\core\models\qlora_pipeline.py src\aria\core\models\qlora_hygiene.py src\aria\core\memory\manager.py src\aria\core\learning_artifacts\promotion.py
.\.venv\Scripts\python.exe -m pytest tests/unit/core/test_qlora_pipeline.py tests/unit/core/test_qlora_hygiene.py tests/unit/core/test_qlora_background.py tests/unit/test_memory_advanced.py tests/integration/test_phase6_learning_promotion_pipeline.py -q
$env:PYTHONPATH='D:\Projects\ARIA\src'; .\.venv\Scripts\python.exe -m pytest tests/unit/core/test_qlora_pipeline.py tests/unit/core/test_qlora_hygiene.py tests/unit/core/test_qlora_background.py tests/unit/test_memory_advanced.py tests/integration/test_phase6_learning_promotion_pipeline.py -q
```

### Tests run and results

- Syntax verification passed:
  - `.\.venv\Scripts\python.exe -m py_compile scripts\llm\manage_qlora_pipeline.py scripts\llm\qlora_background_worker.py src\aria\core\models\qlora_pipeline.py src\aria\core\models\qlora_hygiene.py src\aria\core\memory\manager.py src\aria\core\learning_artifacts\promotion.py`
- Initial focused pytest command failed before collection:
  - `.\.venv\Scripts\python.exe -m pytest tests/unit/core/test_qlora_pipeline.py tests/unit/core/test_qlora_hygiene.py tests/unit/core/test_qlora_background.py tests/unit/test_memory_advanced.py tests/integration/test_phase6_learning_promotion_pipeline.py -q`
  - Failure: `ModuleNotFoundError: No module named 'aria'`
  - Notable path drift in failure output: conftest was reported from `D:\Projects\WorkFinder\tests\integration\conftest.py` while the current workspace is `D:\Projects\ARIA`.
- Rerun with workspace source path pinned passed:
  - `$env:PYTHONPATH='D:\Projects\ARIA\src'; .\.venv\Scripts\python.exe -m pytest tests/unit/core/test_qlora_pipeline.py tests/unit/core/test_qlora_hygiene.py tests/unit/core/test_qlora_background.py tests/unit/test_memory_advanced.py tests/integration/test_phase6_learning_promotion_pipeline.py -q`
  - Result: `28 passed in 29.40s`

### Contract / schema verification

- Governance documents read: [docs/AGENTS.md](docs/AGENTS.md), [docs/AI_ENGINEERING_CONSTITUTION.md](docs/AI_ENGINEERING_CONSTITUTION.md), [docs/AGENTS_LEDGER.md](docs/AGENTS_LEDGER.md).
- Contract-level review was documentation/static plus targeted syntax and focused unit/integration verification of QLoRA, memory, and learning promotion modules.
- Product schemas and API contracts were not changed.

### Risk and rollback

- Risk: Audit may overstate historical evidence if old reports are treated as current. Mitigation: verdicts distinguish historical implementation from current rerun evidence.
- Risk: Dirty worktree contains many pre-existing changes unrelated to this audit. Mitigation: this audit does not revert or modify unrelated files.
- Rollback: delete [ARIA_SELF_IMPROVEMENT_REALITY_AUDIT.md](ARIA_SELF_IMPROVEMENT_REALITY_AUDIT.md) and remove the appended ledger checkpoint.

### Resume / checkpoint update

- Completed: [docs/AGENTS_LEDGER.md](docs/AGENTS_LEDGER.md) now includes checkpoint `[58] Self-Improvement Reality Audit (Completed)`.
