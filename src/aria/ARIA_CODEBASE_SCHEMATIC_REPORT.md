# ARIA Codebase Schematic Report

## Executive Snapshot
- Generated At (UTC): `2026-02-20T20:14:41+00:00`
- Repository Root: `D:/Projects/WorkFinder`
- Target Root: `src/aria`
- Total Files (inventory): `420`
- Total Folders (including nested): `87`
- File Type Distribution: `.css`=5, `.json`=2, `.py`=413
- Top-Level Modules: `adapters`, `api`, `cli`, `config`, `contract`, `core`, `decay`, `events`, `failures`, `governance`, `hitl`, `inspector`, `observability`, `ownership`, `plugins`, `replay`, `routing`, `teacher`, `testing`, `ui`, `utils`
- Validation Snapshot: `missing_files=0`, `extra_sections=0`, `usage_missing=0`

## Full Directory Schematic (Complete Tree)
```text
src/aria
├── adapters
│   ├── browser
│   │   ├── __init__.py
│   │   ├── adapter.py
│   │   └── form_filler.py
│   ├── crawler
│   │   └── __init__.py
│   ├── cursor
│   │   ├── __init__.py
│   │   └── adapter.py
│   ├── desktop
│   │   ├── __init__.py
│   │   └── adapter.py
│   ├── kafka
│   │   ├── __init__.py
│   │   ├── consumer.py
│   │   ├── event_bus.py
│   │   ├── init_topics.py
│   │   └── topics.py
│   ├── ml
│   │   ├── __init__.py
│   │   └── adapter.py
│   ├── qdrant
│   │   └── __init__.py
│   ├── redis
│   │   ├── __init__.py
│   │   ├── memory.py
│   │   ├── session.py
│   │   └── state_store.py
│   └── __init__.py
├── api
│   ├── middleware
│   │   ├── __init__.py
│   │   ├── correlation.py
│   │   └── metrics.py
│   ├── routes
│   │   ├── __init__.py
│   │   ├── alerts.py
│   │   ├── analytics.py
│   │   ├── artifacts.py
│   │   ├── audit.py
│   │   ├── data_governance.py
│   │   ├── failures.py
│   │   ├── features.py
│   │   ├── health.py
│   │   ├── hitl.py
│   │   ├── inspector.py
│   │   ├── jobs.py
│   │   ├── latency.py
│   │   ├── mcp.py
│   │   ├── metrics.py
│   │   ├── outcomes.py
│   │   ├── profiles.py
│   │   ├── replay.py
│   │   ├── stt.py
│   │   ├── tasks.py
│   │   ├── teacher.py
│   │   ├── user_context.py
│   │   └── warmup.py
│   ├── websocket
│   │   ├── __init__.py
│   │   ├── screenshot_stream.py
│   │   └── server.py
│   ├── __init__.py
│   └── main.py
├── cli
│   ├── commands
│   │   ├── __init__.py
│   │   ├── _utils.py
│   │   ├── apply.py
│   │   ├── artifact.py
│   │   ├── config_cmd.py
│   │   ├── feature.py
│   │   ├── match.py
│   │   ├── memory.py
│   │   ├── outcome.py
│   │   └── plugin.py
│   ├── __init__.py
│   └── main.py
├── config
│   ├── __init__.py
│   ├── api.py
│   ├── event_bus.py
│   ├── eye.py
│   ├── hand.py
│   ├── job_apply.py
│   ├── kafka.py
│   ├── learning.py
│   ├── llm.py
│   ├── matching.py
│   ├── mcp.py
│   ├── memory.py
│   ├── outcome_tracking.py
│   ├── redis.py
│   ├── safety.py
│   ├── settings.py
│   ├── ui.py
│   ├── user_context.py
│   ├── vendor.py
│   └── voice.py
├── contract
│   ├── __init__.py
│   └── validator.py
├── core
│   ├── artifacts
│   │   ├── schemas
│   │   │   ├── __init__.py
│   │   │   ├── failure.py
│   │   │   ├── trace.py
│   │   │   └── trace_store.py
│   │   ├── __init__.py
│   │   └── store.py
│   ├── brain
│   │   ├── extraction
│   │   │   └── offers.py
│   │   ├── nodes
│   │   │   ├── __init__.py
│   │   │   ├── executor.py
│   │   │   ├── hitl.py
│   │   │   ├── observer.py
│   │   │   ├── planner.py
│   │   │   └── reasoner.py
│   │   ├── planning
│   │   │   └── web_extraction.py
│   │   ├── playbooks
│   │   │   ├── __init__.py
│   │   │   └── web_extraction.py
│   │   ├── __init__.py
│   │   ├── capability_specs.py
│   │   ├── coordination.py
│   │   ├── executor_core.py
│   │   ├── graph.py
│   │   ├── observation_sanitizer.py
│   │   ├── policy_evaluator.py
│   │   ├── postconditions.py
│   │   └── state.py
│   ├── config
│   │   ├── __init__.py
│   │   ├── ab_testing.py
│   │   └── feature_flags.py
│   ├── eval
│   │   ├── __init__.py
│   │   └── metrics.py
│   ├── events
│   │   ├── schemas
│   │   │   ├── agent_os_metric_event.schema.json
│   │   │   └── agent_runtime_event.schema.json
│   │   ├── __init__.py
│   │   ├── keying.py
│   │   └── validator.py
│   ├── eye
│   │   ├── __init__.py
│   │   ├── eye.py
│   │   ├── models.py
│   │   ├── observation_diff.py
│   │   ├── screenshot.py
│   │   ├── uiref.py
│   │   └── vlm.py
│   ├── hand
│   │   ├── guards
│   │   │   ├── __init__.py
│   │   │   ├── desktop_guard.py
│   │   │   ├── domain_guard.py
│   │   │   └── ssrf_guard.py
│   │   ├── idempotency
│   │   │   ├── __init__.py
│   │   │   ├── memory_store.py
│   │   │   ├── redis_store.py
│   │   │   └── store.py
│   │   ├── windows
│   │   │   ├── __init__.py
│   │   │   ├── action_executor.py
│   │   │   ├── reliability.py
│   │   │   ├── state_manager.py
│   │   │   └── uiref_resolver.py
│   │   ├── __init__.py
│   │   ├── capability.py
│   │   ├── contracts.py
│   │   ├── executor.py
│   │   ├── hand.py
│   │   ├── idempotency_store.py
│   │   ├── observation_sanitizer.py
│   │   ├── telemetry.py
│   │   └── uiref_resolver.py
│   ├── learning
│   │   ├── __init__.py
│   │   ├── engine.py
│   │   ├── guardrails.py
│   │   ├── lessons.py
│   │   ├── policy_learner.py
│   │   ├── skill_extractor.py
│   │   ├── trace_store.py
│   │   └── uiref_refiner.py
│   ├── llm
│   │   ├── __init__.py
│   │   ├── adaptive_selector.py
│   │   ├── base.py
│   │   ├── cache.py
│   │   ├── ollama.py
│   │   ├── openai.py
│   │   ├── response_cache.py
│   │   ├── router.py
│   │   ├── speculative.py
│   │   └── warmup.py
│   ├── matching
│   │   ├── __init__.py
│   │   ├── calibration.py
│   │   ├── cover_letter.py
│   │   ├── hard_filters.py
│   │   ├── job_ranker.py
│   │   ├── llm_justification.py
│   │   ├── matcher.py
│   │   ├── overlap_scoring.py
│   │   └── schema.py
│   ├── mcp
│   │   ├── __init__.py
│   │   ├── client.py
│   │   └── endpoint.py
│   ├── memory
│   │   ├── __init__.py
│   │   ├── consolidation.py
│   │   ├── context_assembler.py
│   │   ├── embedder.py
│   │   ├── episodic.py
│   │   ├── manager.py
│   │   ├── mem0_config.py
│   │   ├── scope.py
│   │   ├── semantic.py
│   │   └── working.py
│   ├── onboarding
│   │   ├── __init__.py
│   │   ├── manager.py
│   │   └── steps.py
│   ├── outcomes
│   │   ├── __init__.py
│   │   ├── analyzer.py
│   │   ├── bi_analytics.py
│   │   ├── email_parser.py
│   │   ├── narratives.py
│   │   ├── prediction.py
│   │   ├── reports.py
│   │   ├── salary.py
│   │   ├── schema.py
│   │   ├── taxonomy.py
│   │   └── tracker.py
│   ├── resilience
│   │   ├── __init__.py
│   │   ├── checkpoint.py
│   │   ├── checks.py
│   │   ├── circuit_breaker.py
│   │   ├── fallback.py
│   │   ├── gpu_manager.py
│   │   ├── health.py
│   │   ├── infra_autostart.py
│   │   ├── memory_monitor.py
│   │   ├── offline_queue.py
│   │   ├── preflight.py
│   │   └── watchdog.py
│   ├── router
│   │   ├── __init__.py
│   │   ├── capability_registry.py
│   │   └── task_router.py
│   ├── safety
│   │   ├── __init__.py
│   │   ├── captcha_handler.py
│   │   ├── domain_policy.py
│   │   ├── pii_handler.py
│   │   ├── rate_limiter.py
│   │   ├── risk_detector.py
│   │   └── safety_gate.py
│   ├── schemas
│   │   ├── __init__.py
│   │   └── execution.py
│   ├── security
│   │   ├── __init__.py
│   │   ├── audit.py
│   │   ├── auth.py
│   │   ├── encryption.py
│   │   ├── injection.py
│   │   ├── oauth2.py
│   │   ├── permissions.py
│   │   ├── secrets.py
│   │   └── secrets_rotation.py
│   ├── teacher_judge
│   │   ├── __init__.py
│   │   ├── adapters.py
│   │   ├── counters.py
│   │   ├── interfaces.py
│   │   ├── kafka_contracts.py
│   │   ├── ladder.py
│   │   ├── learning.py
│   │   ├── message_models.py
│   │   ├── modes.py
│   │   ├── pipeline.py
│   │   ├── policy_flags.py
│   │   ├── redaction.py
│   │   ├── triggers.py
│   │   └── trust_registry.py
│   ├── trust
│   │   ├── rbac
│   │   │   ├── __init__.py
│   │   │   ├── audit.py
│   │   │   ├── context.py
│   │   │   ├── policy.py
│   │   │   └── roles.py
│   │   ├── __init__.py
│   │   ├── calibration.py
│   │   ├── constraints.py
│   │   ├── envelope.py
│   │   ├── integration.py
│   │   └── signals.py
│   ├── user_context
│   │   ├── __init__.py
│   │   ├── feedback_collector.py
│   │   ├── manager.py
│   │   ├── preference_learner.py
│   │   ├── profile_builder.py
│   │   ├── schema.py
│   │   └── storage.py
│   ├── voice
│   │   ├── __init__.py
│   │   └── stt.py
│   ├── warmup
│   │   ├── __init__.py
│   │   └── manager.py
│   └── __init__.py
├── decay
│   ├── __init__.py
│   ├── decay.py
│   ├── forgetting.py
│   ├── quarantine.py
│   ├── relearning.py
│   └── schema.py
├── events
│   └── bus
│       ├── __init__.py
│       ├── factory.py
│       ├── inmemory.py
│       ├── interface.py
│       └── redis_streams.py
├── failures
│   ├── __init__.py
│   ├── analyzer.py
│   ├── classifier.py
│   ├── clusterer.py
│   ├── patterns.py
│   └── store.py
├── governance
│   ├── __init__.py
│   ├── compliance.py
│   ├── data_controls.py
│   ├── deletion.py
│   ├── retention.py
│   ├── schema.py
│   └── user_controls.py
├── hitl
│   ├── __init__.py
│   └── timeout_worker.py
├── inspector
│   ├── __init__.py
│   ├── inspector.py
│   └── response.py
├── observability
│   ├── latency
│   │   ├── __init__.py
│   │   ├── budget.py
│   │   ├── config.py
│   │   └── tracker.py
│   ├── slo
│   │   ├── __init__.py
│   │   ├── allocator.py
│   │   ├── definition.py
│   │   └── enforcer.py
│   ├── windows
│   │   ├── __init__.py
│   │   ├── collector.py
│   │   ├── metrics.py
│   │   └── signals.py
│   ├── __init__.py
│   └── prometheus.py
├── ownership
│   ├── __init__.py
│   ├── manager.py
│   ├── messaging.py
│   ├── recovery.py
│   ├── resolver.py
│   └── schema.py
├── plugins
│   ├── cursor
│   │   ├── __init__.py
│   │   └── plugin.py
│   ├── desktop
│   │   ├── __init__.py
│   │   └── plugin.py
│   ├── job_apply
│   │   ├── __init__.py
│   │   ├── application_store.py
│   │   ├── extractor.py
│   │   ├── matcher.py
│   │   ├── search.py
│   │   └── service.py
│   └── __init__.py
├── replay
│   ├── __init__.py
│   ├── config.py
│   ├── engine.py
│   ├── mocker.py
│   └── result.py
├── routing
│   ├── __init__.py
│   ├── capabilities.py
│   ├── constraints.py
│   ├── intent.py
│   ├── records.py
│   └── router.py
├── teacher
│   ├── __init__.py
│   ├── analyzer.py
│   ├── client.py
│   ├── contract.py
│   ├── display.py
│   ├── judge.py
│   ├── ladder.py
│   ├── rules.py
│   ├── structured_contract.py
│   ├── trigger_engine.py
│   └── vision.py
├── testing
│   ├── e2e
│   │   ├── __init__.py
│   │   ├── fixtures.py
│   │   ├── result.py
│   │   ├── runner.py
│   │   └── scenario.py
│   ├── golden
│   │   ├── __init__.py
│   │   ├── cli.py
│   │   ├── report.py
│   │   ├── repository.py
│   │   ├── runner.py
│   │   └── trace.py
│   ├── prr
│   │   ├── __init__.py
│   │   ├── __main__.py
│   │   ├── checklist.py
│   │   ├── cli.py
│   │   ├── report.py
│   │   └── runner.py
│   └── __init__.py
├── ui
│   ├── api
│   │   ├── __init__.py
│   │   └── data_controls.py
│   ├── components
│   │   ├── __init__.py
│   │   ├── activity_log.py
│   │   ├── agent_controls.py
│   │   ├── browser_view.py
│   │   ├── chat.py
│   │   ├── hitl_panel.py
│   │   ├── status_bar.py
│   │   ├── step_panel.py
│   │   ├── teacher_feedback.py
│   │   └── voice_input.py
│   ├── contract
│   │   ├── __init__.py
│   │   └── validator.py
│   ├── hooks
│   │   ├── __init__.py
│   │   └── use_websocket.py
│   ├── i18n
│   │   ├── __init__.py
│   │   ├── translations.py
│   │   └── utils.py
│   ├── onboarding
│   │   ├── __init__.py
│   │   ├── manager.py
│   │   └── steps.py
│   ├── pages
│   │   ├── 1_Dashboard.py
│   │   ├── 2_Jobs.py
│   │   ├── 3_Settings.py
│   │   ├── 4_Analytics.py
│   │   └── __init__.py
│   ├── services
│   │   ├── __init__.py
│   │   ├── api_client.py
│   │   └── websocket_client.py
│   ├── styles
│   │   ├── animations.css
│   │   ├── dark.css
│   │   ├── design-tokens.css
│   │   ├── rtl.css
│   │   └── theme.css
│   ├── __init__.py
│   └── app.py
├── utils
│   ├── __init__.py
│   ├── audit.py
│   ├── events.py
│   ├── logging.py
│   ├── net.py
│   ├── numbers.py
│   ├── paths.py
│   └── tracing.py
└── __init__.py
```

## Top-Level Architecture Map
| Top Folder | Purpose | Files | Primary Usage Sources |
|---|---|---:|---|
| `src/aria/adapters` | لایه اتصال به سرویس های بیرونی (Browser/Redis/Kafka/Desktop/ML). | 21 | `Docs`(83), `tests`(29), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(21), `src/aria/core`(20), `src/aria/adapters`(18) |
| `src/aria/api` | مرز API شامل HTTP/WebSocket برای تعامل با کلاینت. | 31 | `Docs`(58), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(31), `src/aria/api`(29), `tests`(23), `outputs`(11) |
| `src/aria/cli` | ابزارهای خط فرمان برای اجرا/عملیات. | 12 | `src/aria/cli`(26), `Docs`(22), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(12), `pyproject.toml`(1), `tests`(1) |
| `src/aria/config` | تنظیمات و پارس environment. | 20 | `Docs`(46), `src/aria/core`(39), `src/aria/config`(35), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(20), `tests`(13) |
| `src/aria/contract` | قراردادهای داده و interfaceهای مشترک. | 2 | `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(2), `src/aria/contract`(1) |
| `src/aria/core` | هسته منطق سیستم: Brain/Hand/Memory/Security/LLM. | 188 | `Docs`(445), `tests`(335), `src/aria/core`(318), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(188), `outputs`(71) |
| `src/aria/decay` | منطق decay/relearning برای کیفیت دانش. | 6 | `tests`(9), `src/aria/decay`(9), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(6) |
| `src/aria/events` | bus/event transport abstraction. | 5 | `src/aria/events`(9), `Docs`(8), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(5), `tests`(4), `src/aria/utils`(1) |
| `src/aria/failures` | تحلیل و دسته بندی شکست ها. | 6 | `src/aria/failures`(12), `Docs`(10), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(6), `tests`(5), `src/aria/api`(3) |
| `src/aria/governance` | حاکمیت داده و compliance. | 7 | `src/aria/governance`(11), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(7), `tests`(5), `src/aria/ui`(2) |
| `src/aria/hitl` | جریان های Human-In-The-Loop. | 2 | `Docs`(11), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(2), `src/aria/api`(1), `tests`(1) |
| `src/aria/inspector` | بازرسی پاسخ/رفتار سیستم. | 3 | `Docs`(6), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(3), `src/aria/inspector`(3), `tests`(2), `src/aria/api`(1) |
| `src/aria/observability` | متریک، latency، SLO و signals. | 14 | `Docs`(14), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(14), `src/aria/observability`(14), `tests`(8), `src/aria/core`(5) |
| `src/aria/ownership` | مالکیت task/session و recovery. | 6 | `src/aria/ownership`(11), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(6), `tests`(4) |
| `src/aria/plugins` | افزونه های دامنه ای. | 11 | `Docs`(28), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(11), `src/aria/plugins`(11), `tests`(10), `src/aria/cli`(4) |
| `src/aria/replay` | بازپخش برای بازتولید رفتار. | 5 | `Docs`(9), `src/aria/replay`(7), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(5), `tests`(5), `src/aria/api`(2) |
| `src/aria/routing` | مسیردهی دامنه و task. | 6 | `Docs`(11), `src/aria/routing`(10), `tests`(8), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(6), `src/aria/core`(6) |
| `src/aria/teacher` | Teacher/Judge یا ماژول های آموزشی. | 11 | `src/aria/teacher`(15), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(11), `tests`(9), `outputs`(8), `Docs`(7) |
| `src/aria/testing` | ابزارهای تست داخلی. | 18 | `src/aria/testing`(31), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(18), `Docs`(15), `tests`(10) |
| `src/aria/ui` | UI pages/components/services/i18n. | 37 | `src/aria/ui`(40), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(37), `Docs`(36), `tests`(7) |
| `src/aria/utils` | utilityهای مشترک. | 8 | `src/aria/core`(109), `Docs`(86), `src/aria/api`(15), `src/aria/adapters`(13), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(8) |

## Folder-by-Folder Deep Dive

<a id="folder-src-aria"></a>
### Folder `src/aria`
- Folder Path: `src/aria`
- Purpose (چیست): پوشه `aria` بخشی از ساختار اجرایی ARIA است.
- Why It Exists (چرا هست): ریشه بسته ARIA برای یکپارچه سازی زیرسیستم ها.
- Where Used (کجا استفاده می شود): `Docs`(895), `src/aria/core`(508), `tests`(493), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(420), `src/aria/api`(105), `outputs`(104), `src/aria/adapters`(58), `src/aria/ui`(58)
- Critical Subfolders: `src/aria/adapters`, `src/aria/api`, `src/aria/cli`, `src/aria/config`, `src/aria/contract`, `src/aria/core`, `src/aria/decay`, `src/aria/events`, `src/aria/failures`, `src/aria/governance`, `src/aria/hitl`, `src/aria/inspector`, `src/aria/observability`, `src/aria/ownership`, `src/aria/plugins`, `src/aria/replay`, `src/aria/routing`, `src/aria/teacher`, `src/aria/testing`, `src/aria/ui`, `src/aria/utils`
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-adapters"></a>
### Folder `src/aria/adapters`
- Folder Path: `src/aria/adapters`
- Purpose (چیست): لایه اتصال به سرویس های بیرونی (Browser/Redis/Kafka/Desktop/ML).
- Why It Exists (چرا هست): برای تفکیک دامنه `adapters` و کاهش coupling؛ اکنون 21 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(83), `tests`(29), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(21), `src/aria/core`(20), `src/aria/adapters`(18), `outputs`(8), `scripts`(5), `src/aria/api`(5)
- Critical Subfolders: `src/aria/adapters/browser`, `src/aria/adapters/crawler`, `src/aria/adapters/cursor`, `src/aria/adapters/desktop`, `src/aria/adapters/kafka`, `src/aria/adapters/ml`, `src/aria/adapters/qdrant`, `src/aria/adapters/redis`
- Common Failure Surface: Side-effect duplication یا runtime policy bypass.

<a id="folder-src-aria-adapters-browser"></a>
### Folder `src/aria/adapters/browser`
- Folder Path: `src/aria/adapters/browser`
- Purpose (چیست): browser runtime adapter + navigation safeguards.
- Why It Exists (چرا هست): برای تفکیک دامنه `adapters/browser` و کاهش coupling؛ اکنون 3 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(18), `tests`(9), `outputs`(4), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(3), `src/aria/adapters`(3), `src/aria/core`(2), `scripts`(2), `src/aria/plugins`(2)
- Critical Subfolders: (none)
- Common Failure Surface: Side-effect duplication یا runtime policy bypass.

<a id="folder-src-aria-adapters-crawler"></a>
### Folder `src/aria/adapters/crawler`
- Folder Path: `src/aria/adapters/crawler`
- Purpose (چیست): لایه اتصال به سرویس های بیرونی (Browser/Redis/Kafka/Desktop/ML).
- Why It Exists (چرا هست): برای تفکیک دامنه `adapters/crawler` و کاهش coupling؛ اکنون 1 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Side-effect duplication یا runtime policy bypass.

<a id="folder-src-aria-adapters-cursor"></a>
### Folder `src/aria/adapters/cursor`
- Folder Path: `src/aria/adapters/cursor`
- Purpose (چیست): لایه اتصال به سرویس های بیرونی (Browser/Redis/Kafka/Desktop/ML).
- Why It Exists (چرا هست): برای تفکیک دامنه `adapters/cursor` و کاهش coupling؛ اکنون 2 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(2), `src/aria/core`(1), `tests`(1), `src/aria/adapters`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Side-effect duplication یا runtime policy bypass.

<a id="folder-src-aria-adapters-desktop"></a>
### Folder `src/aria/adapters/desktop`
- Folder Path: `src/aria/adapters/desktop`
- Purpose (چیست): لایه اتصال به سرویس های بیرونی (Browser/Redis/Kafka/Desktop/ML).
- Why It Exists (چرا هست): برای تفکیک دامنه `adapters/desktop` و کاهش coupling؛ اکنون 2 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(6), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(2), `src/aria/core`(2), `outputs`(1), `src/aria/adapters`(1), `tests`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Side-effect duplication یا runtime policy bypass.

<a id="folder-src-aria-adapters-kafka"></a>
### Folder `src/aria/adapters/kafka`
- Folder Path: `src/aria/adapters/kafka`
- Purpose (چیست): لایه اتصال به سرویس های بیرونی (Browser/Redis/Kafka/Desktop/ML).
- Why It Exists (چرا هست): برای تفکیک دامنه `adapters/kafka` و کاهش coupling؛ اکنون 5 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(28), `src/aria/adapters`(7), `tests`(6), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(5), `src/aria/core`(2), `outputs`(1), `src/aria/events`(1), `scripts`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Side-effect duplication یا runtime policy bypass.

<a id="folder-src-aria-adapters-ml"></a>
### Folder `src/aria/adapters/ml`
- Folder Path: `src/aria/adapters/ml`
- Purpose (چیست): لایه اتصال به سرویس های بیرونی (Browser/Redis/Kafka/Desktop/ML).
- Why It Exists (چرا هست): برای تفکیک دامنه `adapters/ml` و کاهش coupling؛ اکنون 2 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(4), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(2), `src/aria/core`(2), `outputs`(1), `src/aria/adapters`(1), `tests`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Side-effect duplication یا runtime policy bypass.

<a id="folder-src-aria-adapters-qdrant"></a>
### Folder `src/aria/adapters/qdrant`
- Folder Path: `src/aria/adapters/qdrant`
- Purpose (چیست): لایه اتصال به سرویس های بیرونی (Browser/Redis/Kafka/Desktop/ML).
- Why It Exists (چرا هست): برای تفکیک دامنه `adapters/qdrant` و کاهش coupling؛ اکنون 1 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(1), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(1), `src/aria/api`(1), `src/aria/core`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Side-effect duplication یا runtime policy bypass.

<a id="folder-src-aria-adapters-redis"></a>
### Folder `src/aria/adapters/redis`
- Folder Path: `src/aria/adapters/redis`
- Purpose (چیست): state store مبتنی بر Redis.
- Why It Exists (چرا هست): برای تفکیک دامنه `adapters/redis` و کاهش coupling؛ اکنون 4 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(26), `tests`(11), `src/aria/core`(10), `src/aria/adapters`(5), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(4), `src/aria/api`(4), `src/aria/cli`(1), `scripts`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Side-effect duplication یا runtime policy bypass.

<a id="folder-src-aria-api"></a>
### Folder `src/aria/api`
- Folder Path: `src/aria/api`
- Purpose (چیست): مرز API شامل HTTP/WebSocket برای تعامل با کلاینت.
- Why It Exists (چرا هست): برای تفکیک دامنه `api` و کاهش coupling؛ اکنون 31 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(58), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(31), `src/aria/api`(29), `tests`(23), `outputs`(11), `scripts`(2), `Dockerfile`(1), `frontend`(1)
- Critical Subfolders: `src/aria/api/middleware`, `src/aria/api/routes`, `src/aria/api/websocket`
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-api-middleware"></a>
### Folder `src/aria/api/middleware`
- Folder Path: `src/aria/api/middleware`
- Purpose (چیست): مرز API شامل HTTP/WebSocket برای تعامل با کلاینت.
- Why It Exists (چرا هست): برای تفکیک دامنه `api/middleware` و کاهش coupling؛ اکنون 3 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(4), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(3), `src/aria/api`(3), `tests`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-api-routes"></a>
### Folder `src/aria/api/routes`
- Folder Path: `src/aria/api/routes`
- Purpose (چیست): HTTP route handlers.
- Why It Exists (چرا هست): برای تفکیک دامنه `api/routes` و کاهش coupling؛ اکنون 23 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(25), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(23), `src/aria/api`(23), `tests`(6), `outputs`(4)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-api-websocket"></a>
### Folder `src/aria/api/websocket`
- Folder Path: `src/aria/api/websocket`
- Purpose (چیست): WebSocket realtime server/contract.
- Why It Exists (چرا هست): برای تفکیک دامنه `api/websocket` و کاهش coupling؛ اکنون 3 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(16), `tests`(5), `outputs`(5), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(3), `src/aria/api`(3)
- Critical Subfolders: (none)
- Common Failure Surface: Event ordering/contract mismatch یا reconnect drift.

<a id="folder-src-aria-cli"></a>
### Folder `src/aria/cli`
- Folder Path: `src/aria/cli`
- Purpose (چیست): ابزارهای خط فرمان برای اجرا/عملیات.
- Why It Exists (چرا هست): برای تفکیک دامنه `cli` و کاهش coupling؛ اکنون 12 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/cli`(26), `Docs`(22), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(12), `pyproject.toml`(1), `tests`(1)
- Critical Subfolders: `src/aria/cli/commands`
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-cli-commands"></a>
### Folder `src/aria/cli/commands`
- Folder Path: `src/aria/cli/commands`
- Purpose (چیست): ابزارهای خط فرمان برای اجرا/عملیات.
- Why It Exists (چرا هست): برای تفکیک دامنه `cli/commands` و کاهش coupling؛ اکنون 10 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/cli`(25), `Docs`(18), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(10)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-config"></a>
### Folder `src/aria/config`
- Folder Path: `src/aria/config`
- Purpose (چیست): تنظیمات و پارس environment.
- Why It Exists (چرا هست): برای تفکیک دامنه `config` و کاهش coupling؛ اکنون 20 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(46), `src/aria/core`(39), `src/aria/config`(35), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(20), `tests`(13), `src/aria/api`(10), `src/aria/ui`(8), `src/aria/adapters`(8)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-contract"></a>
### Folder `src/aria/contract`
- Folder Path: `src/aria/contract`
- Purpose (چیست): قراردادهای داده و interfaceهای مشترک.
- Why It Exists (چرا هست): برای تفکیک دامنه `contract` و کاهش coupling؛ اکنون 2 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(2), `src/aria/contract`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-core"></a>
### Folder `src/aria/core`
- Folder Path: `src/aria/core`
- Purpose (چیست): هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.
- Why It Exists (چرا هست): برای تفکیک دامنه `core` و کاهش coupling؛ اکنون 188 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(445), `tests`(335), `src/aria/core`(318), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(188), `outputs`(71), `src/aria/api`(31), `src/aria/adapters`(19), `HAND_HARDENING_REPORT.md`(17)
- Critical Subfolders: `src/aria/core/artifacts`, `src/aria/core/brain`, `src/aria/core/config`, `src/aria/core/eval`, `src/aria/core/events`, `src/aria/core/eye`, `src/aria/core/hand`, `src/aria/core/learning`, `src/aria/core/llm`, `src/aria/core/matching`, `src/aria/core/mcp`, `src/aria/core/memory`, `src/aria/core/onboarding`, `src/aria/core/outcomes`, `src/aria/core/resilience`, `src/aria/core/router`, `src/aria/core/safety`, `src/aria/core/schemas`, `src/aria/core/security`, `src/aria/core/teacher_judge`, `src/aria/core/trust`, `src/aria/core/user_context`, `src/aria/core/voice`, `src/aria/core/warmup`
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-core-artifacts"></a>
### Folder `src/aria/core/artifacts`
- Folder Path: `src/aria/core/artifacts`
- Purpose (چیست): هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/artifacts` و کاهش coupling؛ اکنون 6 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(18), `tests`(12), `src/aria/core`(7), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(6), `src/aria/failures`(5), `src/aria/teacher`(3), `src/aria/replay`(3), `src/aria/testing`(2)
- Critical Subfolders: `src/aria/core/artifacts/schemas`
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-core-artifacts-schemas"></a>
### Folder `src/aria/core/artifacts/schemas`
- Folder Path: `src/aria/core/artifacts/schemas`
- Purpose (چیست): هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/artifacts/schemas` و کاهش coupling؛ اکنون 4 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(11), `tests`(11), `src/aria/failures`(5), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(4), `src/aria/core`(4), `src/aria/teacher`(3), `src/aria/replay`(3), `src/aria/testing`(2)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-core-brain"></a>
### Folder `src/aria/core/brain`
- Folder Path: `src/aria/core/brain`
- Purpose (چیست): مغز تصمیم گیری و گراف ارکستریشن.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/brain` و کاهش coupling؛ اکنون 19 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(112), `tests`(67), `src/aria/core`(36), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(19), `outputs`(19), `BRAIN_REFACTOR_REPORT.md`(8), `BRAIN_REFACTOR_REPORT_V2.md`(6), `src/aria/api`(4)
- Critical Subfolders: `src/aria/core/brain/extraction`, `src/aria/core/brain/nodes`, `src/aria/core/brain/planning`, `src/aria/core/brain/playbooks`
- Common Failure Surface: Nondeterminism یا terminal/state transition issue.

<a id="folder-src-aria-core-brain-extraction"></a>
### Folder `src/aria/core/brain/extraction`
- Folder Path: `src/aria/core/brain/extraction`
- Purpose (چیست): هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/brain/extraction` و کاهش coupling؛ اکنون 1 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(2), `src/aria/core`(2), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Nondeterminism یا terminal/state transition issue.

<a id="folder-src-aria-core-brain-nodes"></a>
### Folder `src/aria/core/brain/nodes`
- Folder Path: `src/aria/core/brain/nodes`
- Purpose (چیست): هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/brain/nodes` و کاهش coupling؛ اکنون 6 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(48), `tests`(31), `src/aria/core`(10), `outputs`(7), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(6), `BRAIN_REFACTOR_REPORT.md`(4), `BRAIN_REFACTOR_REPORT_V2.md`(3), `src/aria/api`(2)
- Critical Subfolders: (none)
- Common Failure Surface: Nondeterminism یا terminal/state transition issue.

<a id="folder-src-aria-core-brain-planning"></a>
### Folder `src/aria/core/brain/planning`
- Folder Path: `src/aria/core/brain/planning`
- Purpose (چیست): هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/brain/planning` و کاهش coupling؛ اکنون 1 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(1), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(1), `src/aria/core`(1), `tests`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Nondeterminism یا terminal/state transition issue.

<a id="folder-src-aria-core-brain-playbooks"></a>
### Folder `src/aria/core/brain/playbooks`
- Folder Path: `src/aria/core/brain/playbooks`
- Purpose (چیست): هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/brain/playbooks` و کاهش coupling؛ اکنون 2 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(2), `src/aria/core`(2), `BRAIN_REFACTOR_REPORT.md`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Nondeterminism یا terminal/state transition issue.

<a id="folder-src-aria-core-config"></a>
### Folder `src/aria/core/config`
- Folder Path: `src/aria/core/config`
- Purpose (چیست): هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/config` و کاهش coupling؛ اکنون 3 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(7), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(3), `src/aria/core`(3), `src/aria/cli`(2), `tests`(2), `src/aria/api`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-core-eval"></a>
### Folder `src/aria/core/eval`
- Folder Path: `src/aria/core/eval`
- Purpose (چیست): هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/eval` و کاهش coupling؛ اکنون 2 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(2), `outputs`(2), `src/aria/core`(1), `tests`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-core-events"></a>
### Folder `src/aria/core/events`
- Folder Path: `src/aria/core/events`
- Purpose (چیست): هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/events` و کاهش coupling؛ اکنون 5 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(5), `outputs`(5), `src/aria/core`(3), `Docs`(3), `src/aria/utils`(2), `tests`(2), `src/aria/teacher`(1)
- Critical Subfolders: `src/aria/core/events/schemas`
- Common Failure Surface: Event ordering/contract mismatch یا reconnect drift.

<a id="folder-src-aria-core-events-schemas"></a>
### Folder `src/aria/core/events/schemas`
- Folder Path: `src/aria/core/events/schemas`
- Purpose (چیست): هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/events/schemas` و کاهش coupling؛ اکنون 2 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `outputs`(4), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(2), `tests`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Event ordering/contract mismatch یا reconnect drift.

<a id="folder-src-aria-core-eye"></a>
### Folder `src/aria/core/eye`
- Folder Path: `src/aria/core/eye`
- Purpose (چیست): هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/eye` و کاهش coupling؛ اکنون 7 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(30), `tests`(17), `src/aria/core`(15), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(7), `src/aria/adapters`(3), `src/aria/api`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-core-hand"></a>
### Folder `src/aria/core/hand`
- Folder Path: `src/aria/core/hand`
- Purpose (چیست): مرز اجرای deterministic برای side-effectها.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/hand` و کاهش coupling؛ اکنون 22 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `tests`(40), `src/aria/core`(35), `Docs`(32), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(22), `HAND_HARDENING_REPORT.md`(17), `src/aria/adapters`(7), `outputs`(5), `scripts`(4)
- Critical Subfolders: `src/aria/core/hand/guards`, `src/aria/core/hand/idempotency`, `src/aria/core/hand/windows`
- Common Failure Surface: Side-effect duplication یا runtime policy bypass.

<a id="folder-src-aria-core-hand-guards"></a>
### Folder `src/aria/core/hand/guards`
- Folder Path: `src/aria/core/hand/guards`
- Purpose (چیست): هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/hand/guards` و کاهش coupling؛ اکنون 4 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/core`(5), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(4), `HAND_HARDENING_REPORT.md`(2), `tests`(2), `src/aria/adapters`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Side-effect duplication یا runtime policy bypass.

<a id="folder-src-aria-core-hand-idempotency"></a>
### Folder `src/aria/core/hand/idempotency`
- Folder Path: `src/aria/core/hand/idempotency`
- Purpose (چیست): هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/hand/idempotency` و کاهش coupling؛ اکنون 4 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/core`(6), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(4), `HAND_HARDENING_REPORT.md`(3), `tests`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Side-effect duplication یا runtime policy bypass.

<a id="folder-src-aria-core-hand-windows"></a>
### Folder `src/aria/core/hand/windows`
- Folder Path: `src/aria/core/hand/windows`
- Purpose (چیست): هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/hand/windows` و کاهش coupling؛ اکنون 5 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/core`(7), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(5), `HAND_HARDENING_REPORT.md`(4), `Docs`(3), `tests`(2), `outputs`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Side-effect duplication یا runtime policy bypass.

<a id="folder-src-aria-core-learning"></a>
### Folder `src/aria/core/learning`
- Folder Path: `src/aria/core/learning`
- Purpose (چیست): هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/learning` و کاهش coupling؛ اکنون 8 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(27), `src/aria/core`(9), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(8), `tests`(6), `src/aria/testing`(1), `outputs`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-core-llm"></a>
### Folder `src/aria/core/llm`
- Folder Path: `src/aria/core/llm`
- Purpose (چیست): route/select/provider برای مدل ها.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/llm` و کاهش coupling؛ اکنون 10 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(32), `tests`(31), `src/aria/core`(26), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(10), `outputs`(5), `scripts`(4), `src/aria/plugins`(4), `BRAIN_REFACTOR_REPORT.md`(3)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-core-matching"></a>
### Folder `src/aria/core/matching`
- Folder Path: `src/aria/core/matching`
- Purpose (چیست): هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/matching` و کاهش coupling؛ اکنون 9 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(22), `src/aria/core`(18), `tests`(12), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(9), `src/aria/api`(1), `src/aria/adapters`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-core-mcp"></a>
### Folder `src/aria/core/mcp`
- Folder Path: `src/aria/core/mcp`
- Purpose (چیست): هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/mcp` و کاهش coupling؛ اکنون 3 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(6), `src/aria/api`(5), `tests`(5), `outputs`(4), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(3), `src/aria/core`(3), `src/aria/plugins`(1), `src/aria/adapters`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-core-memory"></a>
### Folder `src/aria/core/memory`
- Folder Path: `src/aria/core/memory`
- Purpose (چیست): مدیریت working/episodic/semantic memory.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/memory` و کاهش coupling؛ اکنون 10 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(31), `src/aria/core`(25), `tests`(14), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(10), `outputs`(10), `src/aria/plugins`(2), `BRAIN_REFACTOR_REPORT.md`(2), `CODEX_MASTER_PROMPT.md`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Context leakage یا retrieval inconsistency.

<a id="folder-src-aria-core-onboarding"></a>
### Folder `src/aria/core/onboarding`
- Folder Path: `src/aria/core/onboarding`
- Purpose (چیست): هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/onboarding` و کاهش coupling؛ اکنون 3 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(3), `src/aria/core`(3)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-core-outcomes"></a>
### Folder `src/aria/core/outcomes`
- Folder Path: `src/aria/core/outcomes`
- Purpose (چیست): هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/outcomes` و کاهش coupling؛ اکنون 11 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(19), `tests`(17), `src/aria/core`(12), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(11), `src/aria/api`(5), `src/aria/cli`(2)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-core-resilience"></a>
### Folder `src/aria/core/resilience`
- Folder Path: `src/aria/core/resilience`
- Purpose (چیست): هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/resilience` و کاهش coupling؛ اکنون 12 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(16), `src/aria/core`(13), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(12), `tests`(7), `src/aria/api`(3), `src/aria/adapters`(3), `src/aria/events`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-core-router"></a>
### Folder `src/aria/core/router`
- Folder Path: `src/aria/core/router`
- Purpose (چیست): هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/router` و کاهش coupling؛ اکنون 3 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/core`(4), `Docs`(3), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(3), `outputs`(2), `tests`(2), `src/aria/api`(2), `scripts`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-core-safety"></a>
### Folder `src/aria/core/safety`
- Folder Path: `src/aria/core/safety`
- Purpose (چیست): risk detection و policy gate.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/safety` و کاهش coupling؛ اکنون 7 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(26), `tests`(23), `src/aria/core`(15), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(7), `src/aria/utils`(1), `src/aria/routing`(1), `outputs`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Unauthorized pass/block یا audit gap.

<a id="folder-src-aria-core-schemas"></a>
### Folder `src/aria/core/schemas`
- Folder Path: `src/aria/core/schemas`
- Purpose (چیست): قرارداد canonical اجرا.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/schemas` و کاهش coupling؛ اکنون 2 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/core`(13), `tests`(8), `Docs`(7), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(2), `BRAIN_REFACTOR_REPORT.md`(1), `BRAIN_REFACTOR_REPORT_V2.md`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-core-security"></a>
### Folder `src/aria/core/security`
- Folder Path: `src/aria/core/security`
- Purpose (چیست): auth/permission/encryption/audit.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/security` و کاهش coupling؛ اکنون 9 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/core`(13), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(9), `Docs`(8), `tests`(5), `outputs`(2), `src/aria/api`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Unauthorized pass/block یا audit gap.

<a id="folder-src-aria-core-teacher-judge"></a>
### Folder `src/aria/core/teacher_judge`
- Folder Path: `src/aria/core/teacher_judge`
- Purpose (چیست): هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/teacher_judge` و کاهش coupling؛ اکنون 14 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `tests`(25), `src/aria/core`(24), `outputs`(15), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(14), `Docs`(4)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-core-trust"></a>
### Folder `src/aria/core/trust`
- Folder Path: `src/aria/core/trust`
- Purpose (چیست): هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/trust` و کاهش coupling؛ اکنون 11 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/core`(24), `Docs`(19), `tests`(15), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(11), `src/aria/testing`(2), `src/aria/routing`(2), `src/aria/ownership`(1), `src/aria/inspector`(1)
- Critical Subfolders: `src/aria/core/trust/rbac`
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-core-trust-rbac"></a>
### Folder `src/aria/core/trust/rbac`
- Folder Path: `src/aria/core/trust/rbac`
- Purpose (چیست): هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/trust/rbac` و کاهش coupling؛ اکنون 5 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/core`(10), `Docs`(6), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(5), `tests`(4)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-core-user-context"></a>
### Folder `src/aria/core/user_context`
- Folder Path: `src/aria/core/user_context`
- Purpose (چیست): هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/user_context` و کاهش coupling؛ اکنون 7 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `tests`(23), `Docs`(22), `src/aria/core`(13), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(7), `src/aria/api`(6), `scripts`(2), `src/aria/plugins`(1), `src/aria/adapters`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-core-voice"></a>
### Folder `src/aria/core/voice`
- Folder Path: `src/aria/core/voice`
- Purpose (چیست): هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/voice` و کاهش coupling؛ اکنون 2 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(2), `src/aria/core`(2), `CODEX_MASTER_PROMPT.md`(1), `src/aria/api`(1), `src/aria/ui`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-core-warmup"></a>
### Folder `src/aria/core/warmup`
- Folder Path: `src/aria/core/warmup`
- Purpose (چیست): هسته منطق سیستم: Brain/Hand/Memory/Security/LLM.
- Why It Exists (چرا هست): برای تفکیک دامنه `core/warmup` و کاهش coupling؛ اکنون 2 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(2), `src/aria/api`(1), `tests`(1), `Docs`(1), `src/aria/core`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-decay"></a>
### Folder `src/aria/decay`
- Folder Path: `src/aria/decay`
- Purpose (چیست): منطق decay/relearning برای کیفیت دانش.
- Why It Exists (چرا هست): برای تفکیک دامنه `decay` و کاهش coupling؛ اکنون 6 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `tests`(9), `src/aria/decay`(9), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(6)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-events"></a>
### Folder `src/aria/events`
- Folder Path: `src/aria/events`
- Purpose (چیست): bus/event transport abstraction.
- Why It Exists (چرا هست): برای تفکیک دامنه `events` و کاهش coupling؛ اکنون 5 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/events`(9), `Docs`(8), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(5), `tests`(4), `src/aria/utils`(1), `src/aria/api`(1), `scripts`(1), `src/aria/core`(1)
- Critical Subfolders: `src/aria/events/bus`
- Common Failure Surface: Event ordering/contract mismatch یا reconnect drift.

<a id="folder-src-aria-events-bus"></a>
### Folder `src/aria/events/bus`
- Folder Path: `src/aria/events/bus`
- Purpose (چیست): bus/event transport abstraction.
- Why It Exists (چرا هست): برای تفکیک دامنه `events/bus` و کاهش coupling؛ اکنون 5 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/events`(9), `Docs`(8), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(5), `tests`(4), `src/aria/utils`(1), `src/aria/api`(1), `scripts`(1), `src/aria/core`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Event ordering/contract mismatch یا reconnect drift.

<a id="folder-src-aria-failures"></a>
### Folder `src/aria/failures`
- Folder Path: `src/aria/failures`
- Purpose (چیست): تحلیل و دسته بندی شکست ها.
- Why It Exists (چرا هست): برای تفکیک دامنه `failures` و کاهش coupling؛ اکنون 6 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/failures`(12), `Docs`(10), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(6), `tests`(5), `src/aria/api`(3), `src/aria/core`(3)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-governance"></a>
### Folder `src/aria/governance`
- Folder Path: `src/aria/governance`
- Purpose (چیست): حاکمیت داده و compliance.
- Why It Exists (چرا هست): برای تفکیک دامنه `governance` و کاهش coupling؛ اکنون 7 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/governance`(11), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(7), `tests`(5), `src/aria/ui`(2)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-hitl"></a>
### Folder `src/aria/hitl`
- Folder Path: `src/aria/hitl`
- Purpose (چیست): جریان های Human-In-The-Loop.
- Why It Exists (چرا هست): برای تفکیک دامنه `hitl` و کاهش coupling؛ اکنون 2 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(11), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(2), `src/aria/api`(1), `tests`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-inspector"></a>
### Folder `src/aria/inspector`
- Folder Path: `src/aria/inspector`
- Purpose (چیست): بازرسی پاسخ/رفتار سیستم.
- Why It Exists (چرا هست): برای تفکیک دامنه `inspector` و کاهش coupling؛ اکنون 3 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(6), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(3), `src/aria/inspector`(3), `tests`(2), `src/aria/api`(1), `src/aria/core`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-observability"></a>
### Folder `src/aria/observability`
- Folder Path: `src/aria/observability`
- Purpose (چیست): متریک، latency، SLO و signals.
- Why It Exists (چرا هست): برای تفکیک دامنه `observability` و کاهش coupling؛ اکنون 14 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(14), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(14), `src/aria/observability`(14), `tests`(8), `src/aria/core`(5), `src/aria/api`(2), `src/aria/testing`(2)
- Critical Subfolders: `src/aria/observability/latency`, `src/aria/observability/slo`, `src/aria/observability/windows`
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-observability-latency"></a>
### Folder `src/aria/observability/latency`
- Folder Path: `src/aria/observability/latency`
- Purpose (چیست): متریک، latency، SLO و signals.
- Why It Exists (چرا هست): برای تفکیک دامنه `observability/latency` و کاهش coupling؛ اکنون 4 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/observability`(5), `Docs`(4), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(4), `tests`(3), `src/aria/api`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-observability-slo"></a>
### Folder `src/aria/observability/slo`
- Folder Path: `src/aria/observability/slo`
- Purpose (چیست): متریک، latency، SLO و signals.
- Why It Exists (چرا هست): برای تفکیک دامنه `observability/slo` و کاهش coupling؛ اکنون 4 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/observability`(6), `Docs`(4), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(4), `tests`(3), `src/aria/testing`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-observability-windows"></a>
### Folder `src/aria/observability/windows`
- Folder Path: `src/aria/observability/windows`
- Purpose (چیست): متریک، latency، SLO و signals.
- Why It Exists (چرا هست): برای تفکیک دامنه `observability/windows` و کاهش coupling؛ اکنون 4 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(5), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(4), `src/aria/core`(4), `src/aria/observability`(3), `tests`(2)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-ownership"></a>
### Folder `src/aria/ownership`
- Folder Path: `src/aria/ownership`
- Purpose (چیست): مالکیت task/session و recovery.
- Why It Exists (چرا هست): برای تفکیک دامنه `ownership` و کاهش coupling؛ اکنون 6 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/ownership`(11), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(6), `tests`(4)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-plugins"></a>
### Folder `src/aria/plugins`
- Folder Path: `src/aria/plugins`
- Purpose (چیست): افزونه های دامنه ای.
- Why It Exists (چرا هست): برای تفکیک دامنه `plugins` و کاهش coupling؛ اکنون 11 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(28), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(11), `src/aria/plugins`(11), `tests`(10), `src/aria/cli`(4), `scripts`(4), `src/aria/core`(3), `outputs`(3)
- Critical Subfolders: `src/aria/plugins/cursor`, `src/aria/plugins/desktop`, `src/aria/plugins/job_apply`
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-plugins-cursor"></a>
### Folder `src/aria/plugins/cursor`
- Folder Path: `src/aria/plugins/cursor`
- Purpose (چیست): افزونه های دامنه ای.
- Why It Exists (چرا هست): برای تفکیک دامنه `plugins/cursor` و کاهش coupling؛ اکنون 2 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(4), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(2), `src/aria/plugins`(2), `src/aria/core`(1), `tests`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-plugins-desktop"></a>
### Folder `src/aria/plugins/desktop`
- Folder Path: `src/aria/plugins/desktop`
- Purpose (چیست): افزونه های دامنه ای.
- Why It Exists (چرا هست): برای تفکیک دامنه `plugins/desktop` و کاهش coupling؛ اکنون 2 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(4), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(2), `src/aria/plugins`(2), `src/aria/core`(1), `tests`(1), `outputs`(1), `scripts`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-plugins-job-apply"></a>
### Folder `src/aria/plugins/job_apply`
- Folder Path: `src/aria/plugins/job_apply`
- Purpose (چیست): افزونه های دامنه ای.
- Why It Exists (چرا هست): برای تفکیک دامنه `plugins/job_apply` و کاهش coupling؛ اکنون 6 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(20), `tests`(8), `src/aria/plugins`(7), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(6), `src/aria/api`(3), `src/aria/cli`(3), `outputs`(2), `scripts`(2)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-replay"></a>
### Folder `src/aria/replay`
- Folder Path: `src/aria/replay`
- Purpose (چیست): بازپخش برای بازتولید رفتار.
- Why It Exists (چرا هست): برای تفکیک دامنه `replay` و کاهش coupling؛ اکنون 5 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(9), `src/aria/replay`(7), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(5), `tests`(5), `src/aria/api`(2), `src/aria/testing`(2), `src/aria/core`(2)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-routing"></a>
### Folder `src/aria/routing`
- Folder Path: `src/aria/routing`
- Purpose (چیست): مسیردهی دامنه و task.
- Why It Exists (چرا هست): برای تفکیک دامنه `routing` و کاهش coupling؛ اکنون 6 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(11), `src/aria/routing`(10), `tests`(8), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(6), `src/aria/core`(6), `outputs`(2), `src/aria/testing`(1), `src/aria/plugins`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-teacher"></a>
### Folder `src/aria/teacher`
- Folder Path: `src/aria/teacher`
- Purpose (چیست): Teacher/Judge یا ماژول های آموزشی.
- Why It Exists (چرا هست): برای تفکیک دامنه `teacher` و کاهش coupling؛ اکنون 11 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/teacher`(15), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(11), `tests`(9), `outputs`(8), `Docs`(7), `src/aria/api`(1), `src/aria/testing`(1), `src/aria/core`(1)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-testing"></a>
### Folder `src/aria/testing`
- Folder Path: `src/aria/testing`
- Purpose (چیست): ابزارهای تست داخلی.
- Why It Exists (چرا هست): برای تفکیک دامنه `testing` و کاهش coupling؛ اکنون 18 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/testing`(31), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(18), `Docs`(15), `tests`(10)
- Critical Subfolders: `src/aria/testing/e2e`, `src/aria/testing/golden`, `src/aria/testing/prr`
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-testing-e2e"></a>
### Folder `src/aria/testing/e2e`
- Folder Path: `src/aria/testing/e2e`
- Purpose (چیست): ابزارهای تست داخلی.
- Why It Exists (چرا هست): برای تفکیک دامنه `testing/e2e` و کاهش coupling؛ اکنون 5 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/testing`(9), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(5), `Docs`(4), `tests`(2)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-testing-golden"></a>
### Folder `src/aria/testing/golden`
- Folder Path: `src/aria/testing/golden`
- Purpose (چیست): ابزارهای تست داخلی.
- Why It Exists (چرا هست): برای تفکیک دامنه `testing/golden` و کاهش coupling؛ اکنون 6 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/testing`(12), `Docs`(7), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(6), `tests`(5)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-testing-prr"></a>
### Folder `src/aria/testing/prr`
- Folder Path: `src/aria/testing/prr`
- Purpose (چیست): ابزارهای تست داخلی.
- Why It Exists (چرا هست): برای تفکیک دامنه `testing/prr` و کاهش coupling؛ اکنون 6 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/testing`(10), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(6), `Docs`(4), `tests`(3)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

<a id="folder-src-aria-ui"></a>
### Folder `src/aria/ui`
- Folder Path: `src/aria/ui`
- Purpose (چیست): UI pages/components/services/i18n.
- Why It Exists (چرا هست): برای تفکیک دامنه `ui` و کاهش coupling؛ اکنون 37 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/ui`(40), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(37), `Docs`(36), `tests`(7)
- Critical Subfolders: `src/aria/ui/api`, `src/aria/ui/components`, `src/aria/ui/contract`, `src/aria/ui/hooks`, `src/aria/ui/i18n`, `src/aria/ui/onboarding`, `src/aria/ui/pages`, `src/aria/ui/services`, `src/aria/ui/styles`
- Common Failure Surface: UI-state mismatch و stale updates.

<a id="folder-src-aria-ui-api"></a>
### Folder `src/aria/ui/api`
- Folder Path: `src/aria/ui/api`
- Purpose (چیست): UI pages/components/services/i18n.
- Why It Exists (چرا هست): برای تفکیک دامنه `ui/api` و کاهش coupling؛ اکنون 2 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(3), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(2), `tests`(1)
- Critical Subfolders: (none)
- Common Failure Surface: UI-state mismatch و stale updates.

<a id="folder-src-aria-ui-components"></a>
### Folder `src/aria/ui/components`
- Folder Path: `src/aria/ui/components`
- Purpose (چیست): کامپوننت های UI.
- Why It Exists (چرا هست): برای تفکیک دامنه `ui/components` و کاهش coupling؛ اکنون 10 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(10), `src/aria/ui`(10), `Docs`(6), `tests`(2)
- Critical Subfolders: (none)
- Common Failure Surface: UI-state mismatch و stale updates.

<a id="folder-src-aria-ui-contract"></a>
### Folder `src/aria/ui/contract`
- Folder Path: `src/aria/ui/contract`
- Purpose (چیست): UI pages/components/services/i18n.
- Why It Exists (چرا هست): برای تفکیک دامنه `ui/contract` و کاهش coupling؛ اکنون 2 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(3), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(2), `tests`(2), `src/aria/ui`(1)
- Critical Subfolders: (none)
- Common Failure Surface: UI-state mismatch و stale updates.

<a id="folder-src-aria-ui-hooks"></a>
### Folder `src/aria/ui/hooks`
- Folder Path: `src/aria/ui/hooks`
- Purpose (چیست): UI pages/components/services/i18n.
- Why It Exists (چرا هست): برای تفکیک دامنه `ui/hooks` و کاهش coupling؛ اکنون 2 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/ui`(3), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(2)
- Critical Subfolders: (none)
- Common Failure Surface: UI-state mismatch و stale updates.

<a id="folder-src-aria-ui-i18n"></a>
### Folder `src/aria/ui/i18n`
- Folder Path: `src/aria/ui/i18n`
- Purpose (چیست): UI pages/components/services/i18n.
- Why It Exists (چرا هست): برای تفکیک دامنه `ui/i18n` و کاهش coupling؛ اکنون 3 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/ui`(16), `Docs`(6), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(3)
- Critical Subfolders: (none)
- Common Failure Surface: UI-state mismatch و stale updates.

<a id="folder-src-aria-ui-onboarding"></a>
### Folder `src/aria/ui/onboarding`
- Folder Path: `src/aria/ui/onboarding`
- Purpose (چیست): UI pages/components/services/i18n.
- Why It Exists (چرا هست): برای تفکیک دامنه `ui/onboarding` و کاهش coupling؛ اکنون 3 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(3), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(3), `src/aria/ui`(3), `tests`(2)
- Critical Subfolders: (none)
- Common Failure Surface: UI-state mismatch و stale updates.

<a id="folder-src-aria-ui-pages"></a>
### Folder `src/aria/ui/pages`
- Folder Path: `src/aria/ui/pages`
- Purpose (چیست): صفحات UI.
- Why It Exists (چرا هست): برای تفکیک دامنه `ui/pages` و کاهش coupling؛ اکنون 5 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(5)
- Critical Subfolders: (none)
- Common Failure Surface: UI-state mismatch و stale updates.

<a id="folder-src-aria-ui-services"></a>
### Folder `src/aria/ui/services`
- Folder Path: `src/aria/ui/services`
- Purpose (چیست): کلاینت های API/WebSocket برای UI.
- Why It Exists (چرا هست): برای تفکیک دامنه `ui/services` و کاهش coupling؛ اکنون 3 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/ui`(7), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(3)
- Critical Subfolders: (none)
- Common Failure Surface: UI-state mismatch و stale updates.

<a id="folder-src-aria-ui-styles"></a>
### Folder `src/aria/ui/styles`
- Folder Path: `src/aria/ui/styles`
- Purpose (چیست): UI pages/components/services/i18n.
- Why It Exists (چرا هست): برای تفکیک دامنه `ui/styles` و کاهش coupling؛ اکنون 5 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `Docs`(7), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(5)
- Critical Subfolders: (none)
- Common Failure Surface: UI-state mismatch و stale updates.

<a id="folder-src-aria-utils"></a>
### Folder `src/aria/utils`
- Folder Path: `src/aria/utils`
- Purpose (چیست): utilityهای مشترک.
- Why It Exists (چرا هست): برای تفکیک دامنه `utils` و کاهش coupling؛ اکنون 8 فایل زیر این مسیر است.
- Where Used (کجا استفاده می شود): `src/aria/core`(109), `Docs`(86), `src/aria/api`(15), `src/aria/adapters`(13), `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md`(8), `src/aria/plugins`(8), `src/aria/observability`(6), `tests`(5)
- Critical Subfolders: (none)
- Common Failure Surface: Functional regression در دامنه مربوطه.

## File-by-File Technical Catalog

<a id="file-src-aria-init-py"></a>
### File `src/aria/__init__.py`
- File Path: `src/aria/__init__.py`
- Role Summary: ARIA package root.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: No explicit imports detected (or dynamic/runtime imports only).
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/api/main.py` (from-import); `src/aria/cli/main.py` (from-import); `src/aria/observability/prometheus.py` (from-import)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-adapters-init-py"></a>
### File `src/aria/adapters/__init__.py`
- File Path: `src/aria/adapters/__init__.py`
- Role Summary: Adapters for external tools and services.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Normalized adapter responses/errors.
- Dependencies: No explicit imports detected (or dynamic/runtime imports only).
- Used By (Across Repo): `scripts/ci/check-ui-imports.py` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-adapters-browser-init-py"></a>
### File `src/aria/adapters/browser/__init__.py`
- File Path: `src/aria/adapters/browser/__init__.py`
- Role Summary: Browser automation adapters.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Normalized adapter responses/errors.
- Dependencies: internal=`aria.adapters.browser.adapter`, `aria.adapters.browser.form_filler`
- Used By (Across Repo): `Docs/English/phases/phase-05-hand.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-06-job-apply.md` (string-module-ref); `Docs/English/phases/phase-11-vendor-integrations.md` (string-module-ref); `Docs/Persian/phases/phase-05-hand.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-06-job-apply.md` (string-module-ref); `Docs/Persian/phases/phase-11-vendor-integrations.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/hand/__init__.py` (from-import,string-module-ref); `src/aria/core/hand/hand.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Automation-sensitive; URL/domain guardrails required.

<a id="file-src-aria-adapters-browser-adapter-py"></a>
### File `src/aria/adapters/browser/adapter.py`
- File Path: `src/aria/adapters/browser/adapter.py`
- Role Summary: Browser automation adapter using Playwright.
- Key Classes/Functions: classes=`BrowserAdapter`, `BrowserEventEmitter`, `HITLHooks` | functions=`__init__`, `_agent`, `_assess_navigation_drift`, `_bootstrap_from_instruction`, `_browser_use_profile_dir`, `_build_recovery_action`, `_build_recovery_action_from_drift`, `_capability_to_nl`, `_click`, `_click_with_navigation_observation`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: exc, event, capability, parameters, context, instruction, vendor_browser_use, result. | outputs=Normalized adapter responses/errors.
- Dependencies: internal=`aria.adapters.browser.form_filler`, `aria.config`, `aria.core.eye`, `aria.core.hand.capability`, `aria.core.hand.guards`, `aria.core.hand.uiref_resolver`, `aria.core.llm`, `aria.core.llm.base` | external=`__future__`, `asyncio`, `browser_use`, `collections`, `importlib`, `json`, `os`, `pathlib`
- Used By (Across Repo): `BRAIN_REFACTOR_REPORT_V2.md` (string-path-ref); `Docs/English/phases/phase-05-hand.md` (string-path-ref); `Docs/English/phases/phase-11-vendor-integrations.md` (string-path-ref); `Docs/English/phases/phase-12-completion.md` (string-path-ref); `Docs/Persian/phases/phase-05-hand.md` (string-path-ref); `Docs/Persian/phases/phase-11-vendor-integrations.md` (string-path-ref); `Docs/Persian/phases/phase-12-completion.md` (string-path-ref); `HAND_HARDENING_REPORT.md` (string-path-ref); `outputs/codeonly_repair_summary.md` (string-path-ref); `outputs/fix_cursor_e2e_blockers_summary.md` (string-path-ref); ... (+13 more)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Automation-sensitive; URL/domain guardrails required.

<a id="file-src-aria-adapters-browser-form-filler-py"></a>
### File `src/aria/adapters/browser/form_filler.py`
- File Path: `src/aria/adapters/browser/form_filler.py`
- Role Summary: Form filling helper using Eye observations.
- Key Classes/Functions: classes=`FormFiller` | functions=`__init__`, `_extract_form_fields`, `_fill_with_skyvern`, `_map_data_to_fields`, `_normalize_profile_data`, `_should_use_skyvern`, `fill_form`, `fill_from_profile`, `fill_with_vision`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: browser_adapter, form_data, context, profile, observation, data, fields, field_description. | outputs=Normalized adapter responses/errors.
- Dependencies: internal=`aria.config`, `aria.core.eye`, `aria.core.hand.capability`, `aria.utils.logging` | external=`__future__`, `rapidfuzz`, `typing`, `vendor`
- Used By (Across Repo): `Docs/English/phases/phase-05-hand.md` (string-path-ref); `Docs/English/phases/phase-06-job-apply.md` (string-module-ref); `Docs/English/phases/phase-11-vendor-integrations.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-05-hand.md` (string-path-ref); `Docs/Persian/phases/phase-06-job-apply.md` (string-module-ref); `Docs/Persian/phases/phase-11-vendor-integrations.md` (string-module-ref,string-path-ref); `outputs/vendor_research_usage_report.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/adapters/browser/__init__.py` (from-import,string-module-ref); `src/aria/adapters/browser/adapter.py` (from-import,string-module-ref); ... (+3 more)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Automation-sensitive; URL/domain guardrails required.

<a id="file-src-aria-adapters-crawler-init-py"></a>
### File `src/aria/adapters/crawler/__init__.py`
- File Path: `src/aria/adapters/crawler/__init__.py`
- Role Summary: Web crawling adapters.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Normalized adapter responses/errors.
- Dependencies: No explicit imports detected (or dynamic/runtime imports only).
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-adapters-cursor-init-py"></a>
### File `src/aria/adapters/cursor/__init__.py`
- File Path: `src/aria/adapters/cursor/__init__.py`
- Role Summary: Cursor MCP adapter exports.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Normalized adapter responses/errors.
- Dependencies: internal=`aria.adapters.cursor.adapter`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/hand/hand.py` (from-import,string-module-ref); `tests/unit/adapters/test_cursor_adapter.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-adapters-cursor-adapter-py"></a>
### File `src/aria/adapters/cursor/adapter.py`
- File Path: `src/aria/adapters/cursor/adapter.py`
- Role Summary: Cursor adapter backed by MCP tools.
- Key Classes/Functions: classes=`CursorAdapter` | functions=`__init__`, `_resolve_tool_name`, `capabilities`, `category`, `cleanup`, `execute`, `initialize`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: mcp_client, capability, parameters, context, suffix. | outputs=Normalized adapter responses/errors.
- Dependencies: internal=`aria.core.hand.capability`, `aria.core.mcp.client`, `aria.utils.logging` | external=`__future__`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/adapters/cursor/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-adapters-desktop-init-py"></a>
### File `src/aria/adapters/desktop/__init__.py`
- File Path: `src/aria/adapters/desktop/__init__.py`
- Role Summary: Desktop automation adapters.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Normalized adapter responses/errors.
- Dependencies: internal=`aria.adapters.desktop.adapter`
- Used By (Across Repo): `Docs/English/phases/phase-05-hand.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-05-hand.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/hand/__init__.py` (from-import,string-module-ref); `src/aria/core/hand/hand.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: UI automation-sensitive; ambiguity/mis-click risk.

<a id="file-src-aria-adapters-desktop-adapter-py"></a>
### File `src/aria/adapters/desktop/adapter.py`
- File Path: `src/aria/adapters/desktop/adapter.py`
- Role Summary: Desktop automation adapter using pyautogui and pywinauto.
- Key Classes/Functions: classes=`DesktopAdapter` | functions=`__init__`, `_click`, `_emit_event`, `_execute_capability`, `_execute_pywinauto_capability`, `_find_window`, `_focus_window`, `_hotkey`, `_move_mouse`, `_screenshot`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: capability, parameters, context, params, event_type, payload, app, element. | outputs=Normalized adapter responses/errors.
- Dependencies: internal=`aria.config`, `aria.core.eye`, `aria.core.hand.capability`, `aria.models.events`, `aria.utils.events`, `aria.utils.logging` | external=`__future__`, `platform`, `pyautogui`, `pyperclip`, `pywinauto`, `time`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-05-hand.md` (string-path-ref); `Docs/English/phases/phase-12-completion.md` (string-path-ref); `Docs/Persian/phases/phase-05-hand.md` (string-path-ref); `Docs/Persian/phases/phase-12-completion.md` (string-path-ref); `outputs/vendor_research_usage_report.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/adapters/desktop/__init__.py` (from-import,string-module-ref); `tests/unit/test_desktop_adapter.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: UI automation-sensitive; ambiguity/mis-click risk.

<a id="file-src-aria-adapters-kafka-init-py"></a>
### File `src/aria/adapters/kafka/__init__.py`
- File Path: `src/aria/adapters/kafka/__init__.py`
- Role Summary: Kafka adapter for ARIA event bus.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Normalized adapter responses/errors.
- Dependencies: internal=`aria.adapters.kafka.consumer`, `aria.adapters.kafka.event_bus`, `aria.adapters.kafka.topics`
- Used By (Across Repo): `Docs/English/phases/phase-01-events-data.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-02-memory.md` (string-module-ref); `Docs/English/phases/phase-03-brain.md` (string-module-ref); `Docs/English/phases/phase-07-learning.md` (string-module-ref); `Docs/English/phases/phase-09-testing.md` (string-module-ref); `Docs/English/phases/phase-13-observability.md` (string-module-ref); `Docs/English/phases/phase-15-ui-integration.md` (string-module-ref); `Docs/Persian/phases/phase-01-events-data.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-02-memory.md` (string-module-ref); `Docs/Persian/phases/phase-03-brain.md` (string-module-ref); ... (+4 more)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: Event-integrity-sensitive; ordering/loss risks.

<a id="file-src-aria-adapters-kafka-consumer-py"></a>
### File `src/aria/adapters/kafka/consumer.py`
- File Path: `src/aria/adapters/kafka/consumer.py`
- Role Summary: Kafka consumer utilities for ARIA.
- Key Classes/Functions: classes=`EventConsumer` | functions=`__init__`, `_handle_message`, `_send_to_dlq`, `run`, `running`, `start`, `stop`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: topics, handler, group_id, max_retries, dlq_topic, event, exc. | outputs=Normalized adapter responses/errors.
- Dependencies: internal=`aria.adapters.kafka.event_bus`, `aria.adapters.kafka.topics`, `aria.models.events`, `aria.utils.logging` | external=`__future__`, `aiokafka`, `asyncio`, `collections`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-01-events-data.md` (string-path-ref); `Docs/Persian/phases/phase-01-events-data.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/adapters/kafka/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: Event-integrity-sensitive; ordering/loss risks.

<a id="file-src-aria-adapters-kafka-event-bus-py"></a>
### File `src/aria/adapters/kafka/event_bus.py`
- File Path: `src/aria/adapters/kafka/event_bus.py`
- Role Summary: Kafka event bus implementation for ARIA.
- Key Classes/Functions: classes=`EventBus` | functions=`__init__`, `_get_loop_lock`, `_get_topic_for_event`, `_is_duplicate_event_key`, `_resolve_timeout_seconds`, `connect`, `disconnect`, `get_event_bus`, `publish`, `publish_to_topic`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: env_name, default, event, retries, topic, event_key, event_type, topics. | outputs=Normalized adapter responses/errors.
- Dependencies: internal=`aria.adapters.kafka.topics`, `aria.config`, `aria.core.resilience.infra_autostart`, `aria.models.events`, `aria.utils.logging` | external=`__future__`, `aiokafka`, `asyncio`, `collections`, `os`, `time`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-01-events-data.md` (string-path-ref); `Docs/English/phases/phase-21-brain-hand-contract.md` (string-module-ref); `Docs/Persian/QA/report/fix-log.md` (string-path-ref); `Docs/Persian/QA/report/master-execution-context.md` (string-path-ref); `Docs/Persian/QA/report/phase-01-context-understanding.md` (string-path-ref); `Docs/Persian/QA/report/phase-01-kafka-audit.md` (string-path-ref); `Docs/Persian/QA/report/phase-04-decision-logging.md` (string-path-ref); `Docs/Persian/QA/report/phase-04-fixes.md` (string-path-ref); `Docs/Persian/phases/phase-01-events-data.md` (string-path-ref); `outputs/market_readiness/kafka_schema.md` (string-path-ref); ... (+7 more)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: Event-integrity-sensitive; ordering/loss risks.

<a id="file-src-aria-adapters-kafka-init-topics-py"></a>
### File `src/aria/adapters/kafka/init_topics.py`
- File Path: `src/aria/adapters/kafka/init_topics.py`
- Role Summary: Kafka topic initialization utilities.
- Key Classes/Functions: functions=`check_kafka_health`, `init_topics`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Normalized adapter responses/errors.
- Dependencies: internal=`aria.adapters.kafka.topics`, `aria.config`, `aria.utils.logging` | external=`__future__`, `aiokafka`, `asyncio`
- Used By (Across Repo): `Docs/English/phases/phase-01-events-data.md` (string-path-ref); `Docs/Persian/phases/phase-01-events-data.md` (string-path-ref); `scripts/init-topics.py` (from-import,string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: Event-integrity-sensitive; ordering/loss risks.; Executable module with __main__ guard.

<a id="file-src-aria-adapters-kafka-topics-py"></a>
### File `src/aria/adapters/kafka/topics.py`
- File Path: `src/aria/adapters/kafka/topics.py`
- Role Summary: Kafka topic definitions for ARIA.
- Key Classes/Functions: classes=`TopicSpec` | functions=`_topic_configs_from_settings`, `build_new_topics`, `ensure_topics`, `resolve_topic_specs` | dataclasses=`TopicSpec`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: settings, existing_topics. | outputs=Normalized adapter responses/errors.
- Dependencies: internal=`aria.config`, `aria.utils.logging` | external=`__future__`, `aiokafka`, `collections`, `dataclasses`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-01-events-data.md` (string-path-ref); `Docs/Persian/phases/phase-01-events-data.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/adapters/kafka/__init__.py` (from-import,string-module-ref); `src/aria/adapters/kafka/consumer.py` (from-import,string-module-ref); `src/aria/adapters/kafka/event_bus.py` (from-import,string-module-ref); `src/aria/adapters/kafka/init_topics.py` (from-import,string-module-ref); `src/aria/core/learning/engine.py` (from-import,string-module-ref); `src/aria/core/learning/lessons.py` (from-import,string-module-ref); `tests/integration/conftest.py` (from-import,string-module-ref); ... (+2 more)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: Event-integrity-sensitive; ordering/loss risks.

<a id="file-src-aria-adapters-ml-init-py"></a>
### File `src/aria/adapters/ml/__init__.py`
- File Path: `src/aria/adapters/ml/__init__.py`
- Role Summary: ML adapters for Hand capabilities.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Normalized adapter responses/errors.
- Dependencies: internal=`aria.adapters.ml.adapter`
- Used By (Across Repo): `Docs/English/phases/phase-05-hand.md` (string-module-ref); `Docs/Persian/phases/phase-05-hand.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/hand/__init__.py` (from-import,string-module-ref); `src/aria/core/hand/hand.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-adapters-ml-adapter-py"></a>
### File `src/aria/adapters/ml/adapter.py`
- File Path: `src/aria/adapters/ml/adapter.py`
- Role Summary: ML capability adapter for Hand.
- Key Classes/Functions: classes=`MLAdapter` | functions=`__init__`, `_coerce_job`, `_coerce_profile`, `_extract_job_info`, `_generate_cover_letter`, `_match_job`, `_parse_json_response`, `_parse_years`, `_result_to_payload`, `_safe_float`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: content, fallback, profile_data, job_data, text, value, result, capability. | outputs=Normalized adapter responses/errors.
- Dependencies: internal=`aria.core.hand.capability`, `aria.core.llm`, `aria.core.matching`, `aria.core.user_context.schema`, `aria.utils.logging` | external=`__future__`, `crawl4ai`, `json`, `re`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-05-hand.md` (string-path-ref); `Docs/Persian/phases/phase-05-hand.md` (string-path-ref); `outputs/vendor_research_usage_report.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/adapters/ml/__init__.py` (from-import,string-module-ref); `tests/unit/adapters/test_ml_adapter.py` (string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-adapters-qdrant-init-py"></a>
### File `src/aria/adapters/qdrant/__init__.py`
- File Path: `src/aria/adapters/qdrant/__init__.py`
- Role Summary: Qdrant adapter utilities.
- Key Classes/Functions: functions=`_get_lock`, `_ping`, `_scroll`, `count_points_containing_trace_id`, `get_qdrant_client`, `get_vector_store`, `ping_qdrant`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Normalized adapter responses/errors.
- Dependencies: internal=`aria.config`, `aria.utils.logging` | external=`__future__`, `asyncio`, `json`, `qdrant_client`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-07-learning.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/routes/metrics.py` (from-import,string-module-ref); `src/aria/core/learning/lessons.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-adapters-redis-init-py"></a>
### File `src/aria/adapters/redis/__init__.py`
- File Path: `src/aria/adapters/redis/__init__.py`
- Role Summary: Redis adapter exports for ARIA.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Normalized adapter responses/errors.
- Dependencies: internal=`aria.adapters.redis.memory`, `aria.adapters.redis.session`, `aria.adapters.redis.state_store`
- Used By (Across Repo): `Docs/English/phases/phase-01-events-data.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-02-memory.md` (string-module-ref); `Docs/English/phases/phase-03-brain.md` (string-module-ref); `Docs/English/phases/phase-09-testing.md` (string-module-ref); `Docs/English/phases/phase-10-safety.md` (string-module-ref); `Docs/English/phases/phase-13-observability.md` (string-module-ref); `Docs/English/phases/phase-16-outcome-tracking.md` (string-module-ref); `Docs/English/phases/phase-17-user-context.md` (string-module-ref); `Docs/Persian/phases/phase-01-events-data.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-02-memory.md` (string-module-ref); ... (+18 more)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state drift، lock conflict، mismatch after restart.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Coordination/storage-critical; race/consistency risk.

<a id="file-src-aria-adapters-redis-memory-py"></a>
### File `src/aria/adapters/redis/memory.py`
- File Path: `src/aria/adapters/redis/memory.py`
- Role Summary: Working memory utilities for Redis.
- Key Classes/Functions: classes=`WorkingMemoryStore` | functions=`__init__`, `_get_store`, `append`, `clear`, `recent`, `search`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: store, session_id, item, max_items, limit, field, value. | outputs=Normalized adapter responses/errors.
- Dependencies: internal=`aria.adapters.redis.state_store` | external=`__future__`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-01-events-data.md` (string-path-ref); `Docs/Persian/phases/phase-01-events-data.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/adapters/redis/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state drift، lock conflict، mismatch after restart.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Coordination/storage-critical; race/consistency risk.; Context consistency-sensitive.

<a id="file-src-aria-adapters-redis-session-py"></a>
### File `src/aria/adapters/redis/session.py`
- File Path: `src/aria/adapters/redis/session.py`
- Role Summary: Session management utilities for Redis state store.
- Key Classes/Functions: classes=`SessionManager` | functions=`__init__`, `_get_store`, `create_session`, `end_session`, `get_session`, `session_scope`, `update_session`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: store, session_id, initial_state, updates, reason. | outputs=Normalized adapter responses/errors.
- Dependencies: internal=`aria.adapters.redis.state_store` | external=`__future__`, `collections`, `contextlib`, `datetime`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-01-events-data.md` (string-path-ref); `Docs/Persian/phases/phase-01-events-data.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/adapters/redis/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state drift، lock conflict، mismatch after restart.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Coordination/storage-critical; race/consistency risk.

<a id="file-src-aria-adapters-redis-state-store-py"></a>
### File `src/aria/adapters/redis/state_store.py`
- File Path: `src/aria/adapters/redis/state_store.py`
- Role Summary: Redis state store for ARIA.
- Key Classes/Functions: classes=`InMemoryStateStore`, `StateStore` | functions=`__init__`, `_deep_copy`, `_execute`, `_prefix`, `_safe_json_loads`, `_ttl`, `acquire_lock`, `cache_delete`, `cache_get`, `cache_set`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: value, data, method, prefix_key, suffix, ttl_key, default, session_id. | outputs=Normalized adapter responses/errors.
- Dependencies: internal=`aria.config`, `aria.core.resilience.circuit_breaker`, `aria.core.resilience.infra_autostart`, `aria.utils.logging` | external=`__future__`, `asyncio`, `json`, `redis`, `time`, `typing`
- Used By (Across Repo): `BRAIN_REFACTOR_REPORT_V2.md` (string-path-ref); `Docs/English/phases/phase-01-events-data.md` (string-path-ref); `Docs/Persian/QA/report/master-execution-context.md` (string-path-ref); `Docs/Persian/QA/report/phase-01-context-understanding.md` (string-path-ref); `Docs/Persian/QA/report/phase-02-context-understanding.md` (string-path-ref); `Docs/Persian/phases/phase-01-events-data.md` (string-path-ref); `outputs/arch_hardening/memory_audit.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/adapters/redis/__init__.py` (from-import,string-module-ref); `src/aria/adapters/redis/memory.py` (from-import,string-module-ref); ... (+19 more)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state drift، lock conflict، mismatch after restart.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Persistence-critical; state drift/corruption risk.; Coordination/storage-critical; race/consistency risk.

<a id="file-src-aria-api-init-py"></a>
### File `src/aria/api/__init__.py`
- File Path: `src/aria/api/__init__.py`
- Role Summary: Package initializer: تنظیم namespace/export و wiring اولیه.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: No explicit imports detected (or dynamic/runtime imports only).
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.
- Parse Notes: `syntax_error: invalid non-printable character U+FEFF line=1`

<a id="file-src-aria-api-main-py"></a>
### File `src/aria/api/main.py`
- File Path: `src/aria/api/main.py`
- Role Summary: ARIA FastAPI application.
- Key Classes/Functions: functions=`_lifespan`, `prometheus_metrics`, `root`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: app. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: internal=`aria.api.middleware`, `aria.api.middleware.metrics`, `aria.api.routes`, `aria.api.websocket.server`, `aria.config`, `aria.hitl.timeout_worker`, `aria.observability.prometheus`, `aria.utils.logging` | external=`__future__`, `aria`, `asyncio`, `contextlib`, `fastapi`, `opentelemetry`
- Used By (Across Repo): `Dockerfile` (string-module-ref); `Docs/English/phases/phase-09-testing.md` (string-module-ref); `Docs/English/phases/phase-13-observability.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-15-ui-integration.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-23-component-tests.md` (string-module-ref); `Docs/English/phases/phase-24-e2e-testing.md` (string-module-ref); `Docs/Persian/QA/report/master-execution-context.md` (string-path-ref); `Docs/Persian/QA/report/phase-01-context-understanding.md` (string-path-ref); `Docs/Persian/QA/report/phase-01-startup-race-analysis.md` (string-module-ref); `Docs/Persian/QA/report/phase-02-context-understanding.md` (string-path-ref); ... (+23 more)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-api-middleware-init-py"></a>
### File `src/aria/api/middleware/__init__.py`
- File Path: `src/aria/api/middleware/__init__.py`
- Role Summary: ARIA API middleware.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: internal=`aria.api.middleware.correlation` | external=`__future__`
- Used By (Across Repo): `Docs/English/phases/phase-13-observability.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-13-observability.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/main.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-api-middleware-correlation-py"></a>
### File `src/aria/api/middleware/correlation.py`
- File Path: `src/aria/api/middleware/correlation.py`
- Role Summary: Correlation ID middleware for request tracing.
- Key Classes/Functions: classes=`CorrelationMiddleware` | functions=`dispatch`, `get_correlation_ids`, `get_request_id`, `get_session_id`, `get_trace_id`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: request, call_next. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: internal=`aria.utils.logging` | external=`__future__`, `contextvars`, `starlette`, `typing`, `uuid`
- Used By (Across Repo): `Docs/English/phases/phase-13-observability.md` (string-path-ref); `Docs/Persian/phases/phase-13-observability.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/middleware/__init__.py` (from-import,string-module-ref); `tests/unit/observability/test_correlation.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-api-middleware-metrics-py"></a>
### File `src/aria/api/middleware/metrics.py`
- File Path: `src/aria/api/middleware/metrics.py`
- Role Summary: Prometheus HTTP metrics middleware for ARIA API.
- Key Classes/Functions: classes=`MetricsMiddleware` | functions=`_normalize_path`, `dispatch`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: path, request, call_next. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: internal=`aria.utils.logging` | external=`__future__`, `prometheus_client`, `re`, `starlette`, `time`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/main.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-api-routes-init-py"></a>
### File `src/aria/api/routes/__init__.py`
- File Path: `src/aria/api/routes/__init__.py`
- Role Summary: Package initializer: تنظیم namespace/export و wiring اولیه.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: No explicit imports detected (or dynamic/runtime imports only).
- Used By (Across Repo): `Docs/English/phases/phase-13-observability.md` (string-module-ref); `Docs/Persian/phases/phase-13-observability.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/main.py` (from-import,string-module-ref); `tests/integration/test_api.py` (from-import,string-module-ref); `tests/integration/test_tasks_domain_resolution.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.
- Parse Notes: `syntax_error: invalid non-printable character U+FEFF line=1`

<a id="file-src-aria-api-routes-alerts-py"></a>
### File `src/aria/api/routes/alerts.py`
- File Path: `src/aria/api/routes/alerts.py`
- Role Summary: Support module for ARIA runtime behavior.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: No explicit imports detected (or dynamic/runtime imports only).
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/api/main.py` (from-import-symbol)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.
- Parse Notes: `syntax_error: invalid non-printable character U+FEFF line=1`

<a id="file-src-aria-api-routes-analytics-py"></a>
### File `src/aria/api/routes/analytics.py`
- File Path: `src/aria/api/routes/analytics.py`
- Role Summary: Analytics endpoints for dashboard.
- Key Classes/Functions: classes=`AnalyticsData`, `LearningProgress` | functions=`_count_learning_artifacts`, `_generate_applications_chart`, `_generate_learning_chart`, `_generate_success_rate_chart`, `_load_json_object`, `get_analytics`, `get_dashboard_data`, `get_funnel`, `get_insights`, `get_learning_progress`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: period, days, total, successful, path. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: internal=`aria.config`, `aria.core.outcomes.bi_analytics`, `aria.utils.logging` | external=`__future__`, `datetime`, `fastapi`, `json`, `pathlib`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-26-outcome-tracking.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/api/main.py` (from-import-symbol)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-api-routes-artifacts-py"></a>
### File `src/aria/api/routes/artifacts.py`
- File Path: `src/aria/api/routes/artifacts.py`
- Role Summary: Artifact lifecycle routes (promote / rollback).
- Key Classes/Functions: functions=`_artifact_roots`, `_find_artifact_file`, `_read_payload`, `_write_payload`, `promote_artifact`, `rollback_artifact`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: artifact_id, path, payload. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: internal=`aria.config` | external=`__future__`, `datetime`, `fastapi`, `json`, `pathlib`, `typing`
- Used By (Across Repo): `Docs/Persian/QA/report/phase-02-context-understanding.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/api/main.py` (from-import-symbol)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-api-routes-audit-py"></a>
### File `src/aria/api/routes/audit.py`
- File Path: `src/aria/api/routes/audit.py`
- Role Summary: Audit trail API endpoints for compliance reporting.
- Key Classes/Functions: functions=`export_audit`, `get_audit_summary`, `get_audit_trail`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: hours, audit_type. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: internal=`aria.utils.audit` | external=`__future__`, `fastapi`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/api/main.py` (from-import-symbol)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-api-routes-data-governance-py"></a>
### File `src/aria/api/routes/data_governance.py`
- File Path: `src/aria/api/routes/data_governance.py`
- Role Summary: Data governance control endpoints used by Settings UI.
- Key Classes/Functions: functions=`_category_targets`, `_count_json`, `_remove_path`, `delete_data`, `export_summary`, `reset_skills`, `revoke_access`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: category, settings, path. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: internal=`aria.config`, `aria.core.security.secrets` | external=`__future__`, `fastapi`, `pathlib`, `shutil`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/api/main.py` (from-import-symbol)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-api-routes-failures-py"></a>
### File `src/aria/api/routes/failures.py`
- File Path: `src/aria/api/routes/failures.py`
- Role Summary: Failure Taxonomy API endpoints.
- Key Classes/Functions: functions=`get_analysis`, `get_clusters`, `get_failure`, `get_recent`, `record_failure`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: hours, limit, body, failure_id. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: internal=`aria.failures`, `aria.failures.analyzer`, `aria.failures.classifier` | external=`__future__`, `fastapi`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-19-failure-taxonomy.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/api/main.py` (from-import-symbol)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-api-routes-features-py"></a>
### File `src/aria/api/routes/features.py`
- File Path: `src/aria/api/routes/features.py`
- Role Summary: Feature flag and A/B testing API routes.
- Key Classes/Functions: classes=`ExperimentCreate`, `FeatureFlagUpdate`, `VariantPayload` | functions=`assign_variant`, `create_experiment`, `get_experiment_results`, `list_feature_flags`, `record_conversion`, `update_feature_flag`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: flag_name, payload, experiment_name, subject_id, converted. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: internal=`aria.core.config` | external=`__future__`, `fastapi`, `pydantic`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/api/main.py` (from-import-symbol)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-api-routes-health-py"></a>
### File `src/aria/api/routes/health.py`
- File Path: `src/aria/api/routes/health.py`
- Role Summary: Health endpoints for ARIA API.
- Key Classes/Functions: functions=`_check_all`, `_uptime_seconds`, `health`, `liveness`, `readiness`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: internal=`aria.core.resilience.checks`, `aria.core.resilience.health` | external=`__future__`, `asyncio`, `datetime`, `fastapi`
- Used By (Across Repo): `Docs/English/phases/phase-13-observability.md` (string-path-ref); `Docs/Persian/phases/phase-12-completion.md` (string-path-ref); `Docs/Persian/phases/phase-13-observability.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/api/main.py` (from-import-symbol)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-api-routes-hitl-py"></a>
### File `src/aria/api/routes/hitl.py`
- File Path: `src/aria/api/routes/hitl.py`
- Role Summary: HITL (Human-in-the-Loop) API routes.
- Key Classes/Functions: functions=`hitl_latest_pending`, `hitl_pending_count`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: internal=`aria.adapters.redis` | external=`__future__`, `fastapi`
- Used By (Across Repo): `Docs/Persian/QA/report/master-execution-context.md` (string-path-ref); `outputs/hitl_lifecycle_verification_report.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/api/main.py` (from-import-symbol)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Human-approval critical path.

<a id="file-src-aria-api-routes-inspector-py"></a>
### File `src/aria/api/routes/inspector.py`
- File Path: `src/aria/api/routes/inspector.py`
- Role Summary: Why NOT? Inspector API endpoints.
- Key Classes/Functions: functions=`why_not_action`, `why_not_trace`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: trace_id, action, step_id. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: internal=`aria.inspector` | external=`__future__`, `fastapi`
- Used By (Across Repo): `Docs/Persian/phases/phase-17-why-not-inspector.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/api/main.py` (from-import-symbol)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-api-routes-jobs-py"></a>
### File `src/aria/api/routes/jobs.py`
- File Path: `src/aria/api/routes/jobs.py`
- Role Summary: Job endpoints for search, matching, cover letter, and application.
- Key Classes/Functions: classes=`JobApplyRequest`, `JobCoverLetterRequest`, `JobExtractRequest`, `JobMatchRequest`, `JobSearchRequest` | functions=`_apply_phase28_match`, `_coerce_job`, `_expand_status_filter`, `_job_to_jd`, `_jobs_dir`, `_load_core_profile`, `_load_job`, `_load_plugin_profile`, `_plugin_profile_to_core`, `_save_job`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: request, status, limit, job, job_id, user_id, profile, payload. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: internal=`aria.config`, `aria.core.matching`, `aria.core.user_context.manager`, `aria.core.user_context.schema`, `aria.plugins.job_apply`, `aria.plugins.job_apply.extractor`, `aria.plugins.job_apply.models.job`, `aria.plugins.job_apply.models.profile` | external=`__future__`, `datetime`, `fastapi`, `pathlib`, `pydantic`, `typing`, `uuid`
- Used By (Across Repo): `Docs/Persian/phases/phase-28-matching.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/api/main.py` (from-import-symbol); `tests/integration/test_jobs_routes.py` (import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-api-routes-latency-py"></a>
### File `src/aria/api/routes/latency.py`
- File Path: `src/aria/api/routes/latency.py`
- Role Summary: Latency budget dashboard API.
- Key Classes/Functions: functions=`get_active_budgets`, `get_budget`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: trace_id. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: internal=`aria.observability.latency` | external=`__future__`, `fastapi`
- Used By (Across Repo): `Docs/Persian/phases/phase-13-observability.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/api/main.py` (from-import-symbol)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-api-routes-mcp-py"></a>
### File `src/aria/api/routes/mcp.py`
- File Path: `src/aria/api/routes/mcp.py`
- Role Summary: MCP management API routes.
- Key Classes/Functions: classes=`MCPCallRequest`, `MCPConnectRequest` | functions=`_normalize_mcp_status_diagnostics`, `call_mcp_tool`, `connect_mcp_server`, `disconnect_mcp_server`, `get_mcp_status`, `list_mcp_tools`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: payload, server_name, snapshot. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: internal=`aria.config`, `aria.core.mcp.client`, `aria.core.mcp.endpoint`, `aria.utils.logging` | external=`__future__`, `fastapi`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/Persian/QA/report/phase-02-context-understanding.md` (string-path-ref); `outputs/mcp_status_and_npx_fix_summary.md` (string-path-ref); `outputs/ws_mcp_stability_summary.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/api/main.py` (from-import-symbol)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-api-routes-metrics-py"></a>
### File `src/aria/api/routes/metrics.py`
- File Path: `src/aria/api/routes/metrics.py`
- Role Summary: Metrics endpoints for dashboard.
- Key Classes/Functions: classes=`DashboardMetrics`, `SystemHealth`, `WebVitalPayload` | functions=`_load_json_object`, `_load_qlora_state`, `_log_mcp_transition`, `_now_iso`, `_safe_state_store`, `_store_cache_get`, `_to_float`, `_to_int`, `get_metrics`, `get_recent_tasks`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: payload, limit, store, key, snapshot, path, value, default. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: internal=`aria.adapters.qdrant`, `aria.adapters.redis`, `aria.config`, `aria.core.mcp.client`, `aria.core.mcp.endpoint`, `aria.core.resilience.checks`, `aria.utils.logging` | external=`__future__`, `asyncio`, `datetime`, `fastapi`, `json`, `pathlib`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-13-observability.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-13-observability.md` (string-module-ref,string-path-ref); `outputs/ws_mcp_stability_summary.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/api/main.py` (from-import-symbol); `tests/integration/test_api.py` (from-import-symbol)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-api-routes-outcomes-py"></a>
### File `src/aria/api/routes/outcomes.py`
- File Path: `src/aria/api/routes/outcomes.py`
- Role Summary: API routes for Outcome Tracking.
- Key Classes/Functions: classes=`CreateOutcomeRequest`, `UpdateFeedbackRequest`, `UpdateStatusRequest` | functions=`create_outcome`, `delete_outcome`, `get_funnel`, `get_monthly_report`, `get_outcome`, `get_stats`, `get_weekly_report`, `list_outcomes`, `update_feedback`, `update_status`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: request, status, company, limit, offset, format, outcome_id. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: internal=`aria.core.outcomes.analyzer`, `aria.core.outcomes.reports`, `aria.core.outcomes.schema`, `aria.core.outcomes.tracker` | external=`__future__`, `fastapi`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-16-outcome-tracking.md` (string-path-ref); `Docs/Persian/phases/phase-26-outcome-tracking.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/api/main.py` (from-import-symbol)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-api-routes-profiles-py"></a>
### File `src/aria/api/routes/profiles.py`
- File Path: `src/aria/api/routes/profiles.py`
- Role Summary: Support module for ARIA runtime behavior.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: No explicit imports detected (or dynamic/runtime imports only).
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/api/main.py` (from-import-symbol)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.
- Parse Notes: `syntax_error: invalid non-printable character U+FEFF line=1`

<a id="file-src-aria-api-routes-replay-py"></a>
### File `src/aria/api/routes/replay.py`
- File Path: `src/aria/api/routes/replay.py`
- Role Summary: Replay API endpoints.
- Key Classes/Functions: classes=`ReplayRequest` | functions=`counterfactual_replay`, `replay_trace`, `simple_replay`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: request, trace_id, counterfactuals. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: internal=`aria.replay`, `aria.replay.config` | external=`__future__`, `fastapi`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-18-deterministic-replay.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/api/main.py` (from-import-symbol)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-api-routes-stt-py"></a>
### File `src/aria/api/routes/stt.py`
- File Path: `src/aria/api/routes/stt.py`
- Role Summary: Speech-to-text API routes.
- Key Classes/Functions: classes=`STTResponse` | functions=`transcribe_audio`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: file, language, engine. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: internal=`aria.core.voice.stt`, `aria.utils.logging` | external=`__future__`, `asyncio`, `fastapi`, `os`, `pathlib`, `pydantic`, `tempfile`, `time`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/api/main.py` (from-import-symbol)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-api-routes-tasks-py"></a>
### File `src/aria/api/routes/tasks.py`
- File Path: `src/aria/api/routes/tasks.py`
- Role Summary: Task management endpoints.
- Key Classes/Functions: classes=`HITLResponse`, `TaskCreate`, `TaskResponse` | functions=`_fallback_domain_from_goal`, `_normalize_status_for_task_state`, `_on_done`, `_resolve_domain`, `_run_brain_task`, `_safe_state_store`, `_set_flag`, `_spawn_background_task`, `_store_task_state`, `create_task`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: coro, task, task_id, response, status, session_id, state, flag. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: internal=`aria.adapters.redis`, `aria.core.brain`, `aria.core.brain.nodes.hitl`, `aria.core.router.task_router`, `aria.utils.logging` | external=`__future__`, `asyncio`, `contextlib`, `fastapi`, `pydantic`, `typing`, `uuid`
- Used By (Across Repo): `Docs/Persian/QA/report/fix-log.md` (string-path-ref); `Docs/Persian/QA/report/phase-02-context-understanding.md` (string-path-ref); `Docs/Persian/QA/report/phase-04-fixes.md` (string-path-ref); `Docs/Persian/QA/report/phase-05-e2e/fixes.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/api/main.py` (from-import-symbol); `tests/integration/test_api.py` (from-import-symbol); `tests/integration/test_tasks_domain_resolution.py` (from-import-symbol)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-api-routes-teacher-py"></a>
### File `src/aria/api/routes/teacher.py`
- File Path: `src/aria/api/routes/teacher.py`
- Role Summary: Teacher Feedback API endpoints.
- Key Classes/Functions: functions=`analyze_batch`, `analyze_trace`, `get_feedback`, `pending_reviews`, `submit_human_review`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: trace_id, task_description, body. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: internal=`aria.teacher` | external=`__future__`, `fastapi`, `typing`
- Used By (Across Repo): `Docs/Persian/QA/report/phase-02-context-understanding.md` (string-path-ref); `Docs/Persian/phases/phase-20-teacher-feedback.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/api/main.py` (from-import-symbol)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-api-routes-user-context-py"></a>
### File `src/aria/api/routes/user_context.py`
- File Path: `src/aria/api/routes/user_context.py`
- Role Summary: API routes for User Context Management.
- Key Classes/Functions: classes=`FeedbackRequest`, `UpdatePreferencesRequest`, `UpdateProfileRequest` | functions=`get_history`, `get_preferences`, `get_user_context`, `patch_profile`, `submit_feedback`, `update_preferences`, `update_profile`, `upload_resume`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: user_id, request, file, limit. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: internal=`aria.core.user_context.feedback_collector`, `aria.core.user_context.manager`, `aria.core.user_context.profile_builder`, `aria.core.user_context.schema`, `aria.utils.logging` | external=`__future__`, `asyncio`, `fastapi`, `os`, `pathlib`, `pydantic`, `tempfile`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/api/main.py` (from-import-symbol)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-api-routes-warmup-py"></a>
### File `src/aria/api/routes/warmup.py`
- File Path: `src/aria/api/routes/warmup.py`
- Role Summary: Warm-up and readiness API routes.
- Key Classes/Functions: functions=`warmup_run`, `warmup_status`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: background_tasks. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: internal=`aria.core.warmup` | external=`__future__`, `fastapi`
- Used By (Across Repo): `Docs/Persian/QA/report/phase-01-context-understanding.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/api/main.py` (from-import-symbol)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-api-websocket-init-py"></a>
### File `src/aria/api/websocket/__init__.py`
- File Path: `src/aria/api/websocket/__init__.py`
- Role Summary: Package initializer: تنظیم namespace/export و wiring اولیه.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: No explicit imports detected (or dynamic/runtime imports only).
- Used By (Across Repo): `Docs/English/phases/phase-13-observability.md` (string-module-ref); `Docs/Persian/phases/phase-13-observability.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `tests/integration/test_mcp_ws_gating.py` (from-import,string-module-ref); `tests/integration/test_websocket.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: event ناقص/تکراری، reconnect loop، UI stale state.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Realtime contract-sensitive; stale/missing events possible.
- Parse Notes: `syntax_error: invalid non-printable character U+FEFF line=1`

<a id="file-src-aria-api-websocket-screenshot-stream-py"></a>
### File `src/aria/api/websocket/screenshot_stream.py`
- File Path: `src/aria/api/websocket/screenshot_stream.py`
- Role Summary: Screenshot streaming for UI clients.
- Key Classes/Functions: classes=`ScreenshotStreamer` | functions=`__init__`, `_compress_screenshot`, `_get_manager`, `_stream_loop`, `get_screenshot_streamer`, `start`, `stop`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: session_id, image_bytes. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: internal=`aria.api.websocket.server`, `aria.config`, `aria.core.eye`, `aria.utils.logging` | external=`PIL`, `__future__`, `asyncio`, `base64`, `contextlib`, `io`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/websocket/server.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: event ناقص/تکراری، reconnect loop، UI stale state.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Realtime contract-sensitive; stale/missing events possible.

<a id="file-src-aria-api-websocket-server-py"></a>
### File `src/aria/api/websocket/server.py`
- File Path: `src/aria/api/websocket/server.py`
- Role Summary: WebSocket server for ARIA UI.
- Key Classes/Functions: classes=`ConnectionManager` | functions=`__init__`, `_consume_topic`, `_emit_human_action`, `_ensure_domain_dependencies`, `_event_consumer_loop`, `_extract_payload`, `_handle_client_message`, `_handle_command`, `_heartbeat_loop`, `_looks_like_web_task`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: session_id, message, current, error_code, event, coro, bus, topic. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: internal=`aria.adapters.redis`, `aria.api.websocket.screenshot_stream`, `aria.config`, `aria.core.brain`, `aria.core.brain.nodes.hitl`, `aria.core.mcp.client`, `aria.core.router.task_router`, `aria.events.bus` | external=`__future__`, `asyncio`, `contextlib`, `datetime`, `fastapi`, `hashlib`, `json`, `time`
- Used By (Across Repo): `Docs/Persian/QA/report/fix-log.md` (string-path-ref); `Docs/Persian/QA/report/master-execution-context.md` (string-path-ref); `Docs/Persian/QA/report/phase-02-concurrency-audit.md` (string-path-ref); `Docs/Persian/QA/report/phase-02-context-understanding.md` (string-path-ref); `Docs/Persian/QA/report/phase-02-emit-integrity.md` (string-path-ref); `Docs/Persian/QA/report/phase-02-race-matrix.md` (string-path-ref); `Docs/Persian/QA/report/phase-02-state-diagram.md` (string-path-ref); `Docs/Persian/QA/report/phase-03-backpressure.md` (string-path-ref); `Docs/Persian/QA/report/phase-03-context-understanding.md` (string-path-ref); `Docs/Persian/QA/report/phase-03-event-contract.md` (string-path-ref); ... (+15 more)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: event ناقص/تکراری، reconnect loop، UI stale state.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Realtime contract-sensitive; stale/missing events possible.

<a id="file-src-aria-cli-init-py"></a>
### File `src/aria/cli/__init__.py`
- File Path: `src/aria/cli/__init__.py`
- Role Summary: ARIA CLI exports.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.cli.main`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-cli-commands-init-py"></a>
### File `src/aria/cli/commands/__init__.py`
- File Path: `src/aria/cli/commands/__init__.py`
- Role Summary: CLI command modules.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.cli.commands.apply`, `aria.cli.commands.artifact`, `aria.cli.commands.config_cmd`, `aria.cli.commands.feature`, `aria.cli.commands.match`, `aria.cli.commands.memory`, `aria.cli.commands.outcome`, `aria.cli.commands.plugin`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-cli-commands-utils-py"></a>
### File `src/aria/cli/commands/_utils.py`
- File Path: `src/aria/cli/commands/_utils.py`
- Role Summary: Shared helpers for CLI command modules.
- Key Classes/Functions: functions=`echo_json`, `run_async`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: coro, payload. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `asyncio`, `click`, `json`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/cli/commands/apply.py` (from-import,string-module-ref); `src/aria/cli/commands/artifact.py` (from-import,string-module-ref); `src/aria/cli/commands/config_cmd.py` (from-import,string-module-ref); `src/aria/cli/commands/feature.py` (from-import,string-module-ref); `src/aria/cli/commands/match.py` (from-import,string-module-ref); `src/aria/cli/commands/memory.py` (from-import,string-module-ref); `src/aria/cli/commands/outcome.py` (from-import,string-module-ref); `src/aria/cli/commands/plugin.py` (from-import,string-module-ref); `src/aria/cli/main.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-cli-commands-apply-py"></a>
### File `src/aria/cli/commands/apply.py`
- File Path: `src/aria/cli/commands/apply.py`
- Role Summary: Apply command for ARIA CLI.
- Key Classes/Functions: functions=`_apply_async`, `apply`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: url, user_id, auto_apply, dry_run. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.cli.commands._utils`, `aria.plugins.job_apply.service` | external=`__future__`, `click`
- Used By (Across Repo): `Docs/English/phases/phase-20-cli-deployment-flags.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-30-cli-deployment-flags.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/cli/commands/__init__.py` (from-import,string-module-ref); `src/aria/cli/main.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-cli-commands-artifact-py"></a>
### File `src/aria/cli/commands/artifact.py`
- File Path: `src/aria/cli/commands/artifact.py`
- Role Summary: Artifact management commands for ARIA CLI.
- Key Classes/Functions: functions=`_parse_status`, `_run`, `artifact`, `artifact_list`, `artifact_promote`, `artifact_rollback`, `artifact_verify`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: name, status_name, domain, artifact_type, artifact_id. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.cli.commands._utils`, `aria.core.artifacts` | external=`__future__`, `click`
- Used By (Across Repo): `Docs/English/phases/phase-20-cli-deployment-flags.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-30-cli-deployment-flags.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/cli/commands/__init__.py` (from-import,string-module-ref); `src/aria/cli/main.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-cli-commands-config-cmd-py"></a>
### File `src/aria/cli/commands/config_cmd.py`
- File Path: `src/aria/cli/commands/config_cmd.py`
- Role Summary: Configuration inspection commands for ARIA CLI.
- Key Classes/Functions: functions=`_dot_get`, `config`, `config_set`, `config_show`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: key, value, rollout, payload. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.cli.commands._utils`, `aria.config`, `aria.core.config` | external=`__future__`, `click`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-20-cli-deployment-flags.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-30-cli-deployment-flags.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/cli/commands/__init__.py` (from-import,string-module-ref); `src/aria/cli/main.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-cli-commands-feature-py"></a>
### File `src/aria/cli/commands/feature.py`
- File Path: `src/aria/cli/commands/feature.py`
- Role Summary: Feature flag commands for ARIA CLI.
- Key Classes/Functions: functions=`feature`, `feature_check`, `feature_disable`, `feature_enable`, `feature_list`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: flag_name, rollout, subject_id. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.cli.commands._utils`, `aria.core.config` | external=`__future__`, `click`
- Used By (Across Repo): `Docs/English/phases/phase-20-cli-deployment-flags.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-30-cli-deployment-flags.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/cli/commands/__init__.py` (from-import,string-module-ref); `src/aria/cli/main.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-cli-commands-match-py"></a>
### File `src/aria/cli/commands/match.py`
- File Path: `src/aria/cli/commands/match.py`
- Role Summary: Job matching command for ARIA CLI.
- Key Classes/Functions: functions=`_run`, `match`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: url, job_file, user_id, json_output. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.cli.commands._utils`, `aria.config`, `aria.plugins.job_apply.extractor`, `aria.plugins.job_apply.matcher`, `aria.plugins.job_apply.models.job`, `aria.plugins.job_apply.models.profile` | external=`__future__`, `click`, `json`, `pathlib`
- Used By (Across Repo): `Docs/English/phases/phase-20-cli-deployment-flags.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-30-cli-deployment-flags.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/cli/commands/__init__.py` (from-import,string-module-ref); `src/aria/cli/main.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-cli-commands-memory-py"></a>
### File `src/aria/cli/commands/memory.py`
- File Path: `src/aria/cli/commands/memory.py`
- Role Summary: Memory inspection commands for ARIA CLI.
- Key Classes/Functions: functions=`_run`, `memory`, `memory_clear`, `memory_search`, `memory_working`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: query, domain, limit, session_id. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.adapters.redis`, `aria.cli.commands._utils`, `aria.core.memory.semantic` | external=`__future__`, `click`
- Used By (Across Repo): `Docs/English/phases/phase-20-cli-deployment-flags.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-30-cli-deployment-flags.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/cli/commands/__init__.py` (from-import,string-module-ref); `src/aria/cli/main.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: Context consistency-sensitive.

<a id="file-src-aria-cli-commands-outcome-py"></a>
### File `src/aria/cli/commands/outcome.py`
- File Path: `src/aria/cli/commands/outcome.py`
- Role Summary: Outcome tracking commands for ARIA CLI.
- Key Classes/Functions: functions=`outcome`, `outcome_list`, `outcome_stats`, `outcome_update`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: status_name, limit, outcome_id, source, notes. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.cli.commands._utils`, `aria.core.outcomes.schema`, `aria.core.outcomes.tracker` | external=`__future__`, `click`
- Used By (Across Repo): `Docs/English/phases/phase-16-outcome-tracking.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-20-cli-deployment-flags.md` (string-module-ref); `Docs/Persian/phases/phase-26-outcome-tracking.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-30-cli-deployment-flags.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/cli/commands/__init__.py` (from-import,string-module-ref); `src/aria/cli/main.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-cli-commands-plugin-py"></a>
### File `src/aria/cli/commands/plugin.py`
- File Path: `src/aria/cli/commands/plugin.py`
- Role Summary: Plugin management commands for ARIA CLI.
- Key Classes/Functions: functions=`_available_plugins`, `_load_state`, `_save_state`, `plugin`, `plugin_disable`, `plugin_enable`, `plugin_list`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: state, plugin_name. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.cli.commands._utils`, `aria.plugins` | external=`__future__`, `click`, `json`, `logging`, `pathlib`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-20-cli-deployment-flags.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-30-cli-deployment-flags.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/cli/commands/__init__.py` (from-import,string-module-ref); `src/aria/cli/main.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-cli-main-py"></a>
### File `src/aria/cli/main.py`
- File Path: `src/aria/cli/main.py`
- Role Summary: ARIA CLI entrypoint.
- Key Classes/Functions: functions=`_run`, `cli`, `interactive`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.cli.commands._utils`, `aria.cli.commands.apply`, `aria.cli.commands.artifact`, `aria.cli.commands.config_cmd`, `aria.cli.commands.feature`, `aria.cli.commands.match`, `aria.cli.commands.memory`, `aria.cli.commands.outcome` | external=`__future__`, `aria`, `click`
- Used By (Across Repo): `Docs/English/phases/phase-16-outcome-tracking.md` (string-path-ref); `Docs/English/phases/phase-20-cli-deployment-flags.md` (string-path-ref); `Docs/Persian/phases/phase-26-outcome-tracking.md` (string-path-ref); `Docs/Persian/phases/phase-30-cli-deployment-flags.md` (string-path-ref); `pyproject.toml` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/cli/__init__.py` (from-import,string-module-ref); `tests/unit/cli/test_cli_commands.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: Executable module with __main__ guard.

<a id="file-src-aria-config-init-py"></a>
### File `src/aria/config/__init__.py`
- File Path: `src/aria/config/__init__.py`
- Role Summary: Configuration package for ARIA.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config.api`, `aria.config.event_bus`, `aria.config.eye`, `aria.config.hand`, `aria.config.job_apply`, `aria.config.kafka`, `aria.config.learning`, `aria.config.llm`
- Used By (Across Repo): `Docs/English/phases/phase-00-foundation.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-01-events-data.md` (string-module-ref); `Docs/English/phases/phase-02-memory.md` (string-module-ref); `Docs/English/phases/phase-03-brain.md` (string-module-ref); `Docs/English/phases/phase-04-eye.md` (string-module-ref); `Docs/English/phases/phase-08-ui.md` (string-module-ref); `Docs/English/phases/phase-10-safety.md` (string-module-ref); `Docs/English/phases/phase-11-vendor-integrations.md` (string-module-ref); `Docs/English/phases/phase-13-observability.md` (string-module-ref); `Docs/English/phases/phase-14-artifacts.md` (string-module-ref); ... (+96 more)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-config-api-py"></a>
### File `src/aria/config/api.py`
- File Path: `src/aria/config/api.py`
- Role Summary: API configuration models.
- Key Classes/Functions: classes=`APIConfig`, `CORSConfig`, `WebSocketConfig`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `pydantic`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/config/__init__.py` (from-import,string-module-ref); `src/aria/config/settings.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-config-event-bus-py"></a>
### File `src/aria/config/event_bus.py`
- File Path: `src/aria/config/event_bus.py`
- Role Summary: Event bus configuration.
- Key Classes/Functions: classes=`EventBusConfig`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `pydantic`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/config/__init__.py` (from-import,string-module-ref); `src/aria/config/settings.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-config-eye-py"></a>
### File `src/aria/config/eye.py`
- File Path: `src/aria/config/eye.py`
- Role Summary: Eye configuration models.
- Key Classes/Functions: classes=`EyeConfig`, `ScreenshotConfig`, `UIRefConfig`, `VLMConfig`, `VLMFallbackConfig`, `VLMOCRConfig` | functions=`_validate_quality`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: value. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `pydantic`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/config/__init__.py` (from-import,string-module-ref); `src/aria/config/settings.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-config-hand-py"></a>
### File `src/aria/config/hand.py`
- File Path: `src/aria/config/hand.py`
- Role Summary: Hand configuration models.
- Key Classes/Functions: classes=`BrowserConfig`, `BrowserViewportConfig`, `DesktopConfig`, `HandConfig`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `pydantic`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/config/__init__.py` (from-import,string-module-ref); `src/aria/config/settings.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-config-job-apply-py"></a>
### File `src/aria/config/job_apply.py`
- File Path: `src/aria/config/job_apply.py`
- Role Summary: Job apply plugin configuration models.
- Key Classes/Functions: classes=`FormFillingConfig`, `JobApplyConfig`, `LinkedInConfig`, `MatchingConfig`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `pydantic`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/config/__init__.py` (from-import,string-module-ref); `src/aria/config/settings.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-config-kafka-py"></a>
### File `src/aria/config/kafka.py`
- File Path: `src/aria/config/kafka.py`
- Role Summary: Kafka configuration models.
- Key Classes/Functions: classes=`KafkaConfig`, `TopicConfig` | functions=`_parse_bootstrap_servers`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: value. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `pydantic`
- Used By (Across Repo): `Docs/English/phases/phase-00-foundation.md` (string-path-ref); `Docs/Persian/phases/phase-00-foundation.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/config/__init__.py` (from-import,string-module-ref); `src/aria/config/settings.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: Event-integrity-sensitive; ordering/loss risks.

<a id="file-src-aria-config-learning-py"></a>
### File `src/aria/config/learning.py`
- File Path: `src/aria/config/learning.py`
- Role Summary: Support module for ARIA runtime behavior.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: No explicit imports detected (or dynamic/runtime imports only).
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/config/__init__.py` (from-import,string-module-ref); `src/aria/config/settings.py` (from-import,string-module-ref); `src/aria/core/learning/policy_learner.py` (from-import,string-module-ref); `src/aria/core/learning/skill_extractor.py` (from-import,string-module-ref); `src/aria/core/learning/uiref_refiner.py` (from-import,string-module-ref); `tests/integration/test_learning.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.
- Parse Notes: `syntax_error: invalid non-printable character U+FEFF line=1`

<a id="file-src-aria-config-llm-py"></a>
### File `src/aria/config/llm.py`
- File Path: `src/aria/config/llm.py`
- Role Summary: LLM configuration models.
- Key Classes/Functions: classes=`AdaptiveRoutingSettings`, `LLMConfig`, `ModelConfig`, `OllamaModelOptions`, `OllamaModels`, `OllamaRoleFallbacks`, `OllamaSettings` | functions=`_validate_temperature`, `for_role`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: value, role. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-00-foundation.md` (string-path-ref); `Docs/Persian/phases/phase-00-foundation.md` (string-path-ref); `Docs/Persian/phases/phase-37-adaptive-routing-and-continual-qlora.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/config/__init__.py` (from-import,string-module-ref); `src/aria/config/settings.py` (from-import,string-module-ref); `tests/unit/core/test_health_checks.py` (from-import,string-module-ref); `tests/unit/test_ollama_client_fallback.py` (from-import,string-module-ref); `tests/unit/test_ollama_response_parsing.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: Model decision-sensitive path.

<a id="file-src-aria-config-matching-py"></a>
### File `src/aria/config/matching.py`
- File Path: `src/aria/config/matching.py`
- Role Summary: Matching configuration models.
- Key Classes/Functions: classes=`MatchingCalibrationConfig`, `MatchingConfig`, `MatchingHardFilters`, `MatchingLLMConfig`, `MatchingWeights`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `pydantic`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/config/__init__.py` (from-import,string-module-ref); `src/aria/config/settings.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-config-mcp-py"></a>
### File `src/aria/config/mcp.py`
- File Path: `src/aria/config/mcp.py`
- Role Summary: MCP configuration model.
- Key Classes/Functions: classes=`MCPConfig`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `pydantic`, `typing`
- Used By (Across Repo): `outputs/report.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/config/__init__.py` (from-import,string-module-ref); `src/aria/config/settings.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-config-memory-py"></a>
### File `src/aria/config/memory.py`
- File Path: `src/aria/config/memory.py`
- Role Summary: Memory configuration models.
- Key Classes/Functions: classes=`EmbedderConfig`, `EmbedderFallbackConfig`, `EmbedderSettings`, `EpisodicTierConfig`, `LLMRuntimeConfig`, `LLMSettings`, `Mem0Settings`, `MemoryConfig`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `pydantic`
- Used By (Across Repo): `Docs/English/phases/phase-02-memory.md` (string-path-ref); `Docs/Persian/phases/phase-02-memory.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/config/__init__.py` (from-import,string-module-ref); `src/aria/config/settings.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: Context consistency-sensitive.

<a id="file-src-aria-config-outcome-tracking-py"></a>
### File `src/aria/config/outcome_tracking.py`
- File Path: `src/aria/config/outcome_tracking.py`
- Role Summary: Outcome Tracking configuration.
- Key Classes/Functions: classes=`AnalyticsConfig`, `BenchmarksConfig`, `CalendarConfig`, `CalibrationConfig`, `EmailConfig`, `OutcomeTrackingConfig`, `PredictionConfig`, `ReportsConfig`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `pydantic`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/config/settings.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-config-redis-py"></a>
### File `src/aria/config/redis.py`
- File Path: `src/aria/config/redis.py`
- Role Summary: Redis configuration models.
- Key Classes/Functions: classes=`RedisConfig`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `pydantic`
- Used By (Across Repo): `BRAIN_REFACTOR_REPORT_V2.md` (string-path-ref); `Docs/English/phases/phase-00-foundation.md` (string-path-ref); `Docs/Persian/phases/phase-00-foundation.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/config/__init__.py` (from-import,string-module-ref); `src/aria/config/settings.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state drift، lock conflict، mismatch after restart.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: Coordination/storage-critical; race/consistency risk.

<a id="file-src-aria-config-safety-py"></a>
### File `src/aria/config/safety.py`
- File Path: `src/aria/config/safety.py`
- Role Summary: Support module for ARIA runtime behavior.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: No explicit imports detected (or dynamic/runtime imports only).
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/config/__init__.py` (from-import,string-module-ref); `src/aria/config/settings.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.
- Parse Notes: `syntax_error: invalid non-printable character U+FEFF line=1`

<a id="file-src-aria-config-settings-py"></a>
### File `src/aria/config/settings.py`
- File Path: `src/aria/config/settings.py`
- Role Summary: Application settings loader for ARIA.
- Key Classes/Functions: classes=`ARIASettings` | functions=`_deep_merge`, `_env_overrides`, `_env_settings_source`, `_load_yaml_file`, `_load_yaml_settings`, `_parse_bool`, `_parse_float`, `_parse_int`, `_project_root`, `_read_dotenv`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: path, base, override, value, default, settings_cls, init_settings, env_settings. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config.api`, `aria.config.event_bus`, `aria.config.eye`, `aria.config.hand`, `aria.config.job_apply`, `aria.config.kafka`, `aria.config.learning`, `aria.config.llm` | external=`__future__`, `functools`, `os`, `pathlib`, `pydantic`, `pydantic_settings`, `shlex`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-00-foundation.md` (string-path-ref); `Docs/Persian/phases/phase-00-foundation.md` (string-path-ref); `Docs/Persian/phases/phase-28-matching.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/config/__init__.py` (from-import,string-module-ref); `src/aria/core/outcomes/bi_analytics.py` (from-import,string-module-ref); `src/aria/core/outcomes/email_parser.py` (from-import,string-module-ref); `src/aria/core/outcomes/reports.py` (from-import,string-module-ref); `src/aria/core/outcomes/tracker.py` (from-import,string-module-ref); `src/aria/core/user_context/manager.py` (from-import,string-module-ref); ... (+4 more)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-config-ui-py"></a>
### File `src/aria/config/ui.py`
- File Path: `src/aria/config/ui.py`
- Role Summary: UI configuration models.
- Key Classes/Functions: classes=`ScreenshotStreamingConfig`, `UIConfig`, `UIFeatures`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `pydantic`
- Used By (Across Repo): `Docs/Persian/phases/phase-28-matching.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/config/__init__.py` (from-import,string-module-ref); `src/aria/config/settings.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-config-user-context-py"></a>
### File `src/aria/config/user_context.py`
- File Path: `src/aria/config/user_context.py`
- Role Summary: User Context configuration.
- Key Classes/Functions: classes=`HistoryConfig`, `PreferencesConfig`, `PreferencesDefaultsConfig`, `PrivacyConfig`, `ProfileConfig`, `SessionConfig`, `UserContextConfig`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `pydantic`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/config/settings.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-config-vendor-py"></a>
### File `src/aria/config/vendor.py`
- File Path: `src/aria/config/vendor.py`
- Role Summary: Vendor integration configuration models.
- Key Classes/Functions: classes=`AIHawkConfig`, `BrowserUseConfig`, `OpenAdaptConfig`, `SkyvernConfig`, `VendorConfig`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `pydantic`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/config/__init__.py` (from-import,string-module-ref); `src/aria/config/settings.py` (from-import,string-module-ref); `tests/integration/test_vendor_integrations.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-config-voice-py"></a>
### File `src/aria/config/voice.py`
- File Path: `src/aria/config/voice.py`
- Role Summary: Support module for ARIA runtime behavior.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: No explicit imports detected (or dynamic/runtime imports only).
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/config/__init__.py` (from-import,string-module-ref); `src/aria/config/settings.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.
- Parse Notes: `syntax_error: invalid non-printable character U+FEFF line=1`

<a id="file-src-aria-contract-init-py"></a>
### File `src/aria/contract/__init__.py`
- File Path: `src/aria/contract/__init__.py`
- Role Summary: UI Contract module.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.contract.validator`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-contract-validator-py"></a>
### File `src/aria/contract/validator.py`
- File Path: `src/aria/contract/validator.py`
- Role Summary: UI Contract Validator v1.0 — validates all UI actions.
- Key Classes/Functions: classes=`UIActionType`, `UIContractValidator`, `ValidationResult` | functions=`__init__`, `_check_preconditions`, `_check_rate_limit`, `get_allowed_actions`, `get_contract_validator`, `get_forbidden_actions`, `validate_action` | enums=`UIActionType`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: action_type, payload, context, action, ctx. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.utils.logging` | external=`__future__`, `collections`, `datetime`, `enum`, `pydantic`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/contract/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-init-py"></a>
### File `src/aria/core/__init__.py`
- File Path: `src/aria/core/__init__.py`
- Role Summary: Core ARIA components.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: No explicit imports detected (or dynamic/runtime imports only).
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-artifacts-init-py"></a>
### File `src/aria/core/artifacts/__init__.py`
- File Path: `src/aria/core/artifacts/__init__.py`
- Role Summary: Content-addressed artifact store for ARIA.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.artifacts.store` | external=`__future__`
- Used By (Across Repo): `Docs/Persian/phases/phase-15-trust-envelope.md` (string-module-ref); `Docs/Persian/phases/phase-17-why-not-inspector.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/cli/commands/artifact.py` (from-import,string-module-ref); `src/aria/core/matching/matcher.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-artifacts-schemas-init-py"></a>
### File `src/aria/core/artifacts/schemas/__init__.py`
- File Path: `src/aria/core/artifacts/schemas/__init__.py`
- Role Summary: Artifact schemas: execution traces, failure records.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Typed schemas/models used for validation and contracts.
- Dependencies: internal=`aria.core.artifacts.schemas.failure`, `aria.core.artifacts.schemas.trace`, `aria.core.artifacts.schemas.trace_store` | external=`__future__`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-artifacts-schemas-failure-py"></a>
### File `src/aria/core/artifacts/schemas/failure.py`
- File Path: `src/aria/core/artifacts/schemas/failure.py`
- Role Summary: Failure record schema for taxonomy and clustering.
- Key Classes/Functions: classes=`FailureCategory`, `FailureCluster`, `FailureContext`, `FailureRecord`, `FailureSeverity`, `FailureSource`, `FailureTaxonomy`, `NetworkContext` | functions=`add_failure`, `compute_signature`, `get_top_clusters`, `get_unresolved` | enums=`FailureCategory`, `FailureSeverity`, `FailureSource`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: failure, limit, category. | outputs=Typed schemas/models used for validation and contracts.
- Dependencies: external=`__future__`, `datetime`, `enum`, `hashlib`, `pydantic`, `re`, `typing`, `uuid`
- Used By (Across Repo): `Docs/Persian/phases/phase-14-artifacts.md` (string-path-ref); `Docs/Persian/phases/phase-19-failure-taxonomy.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/artifacts/schemas/__init__.py` (from-import,string-module-ref); `src/aria/failures/analyzer.py` (from-import,string-module-ref); `src/aria/failures/classifier.py` (from-import,string-module-ref); `src/aria/failures/clusterer.py` (from-import,string-module-ref); `src/aria/failures/patterns.py` (from-import,string-module-ref); `src/aria/failures/store.py` (from-import,string-module-ref); `src/aria/ownership/resolver.py` (from-import,string-module-ref); ... (+3 more)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-artifacts-schemas-trace-py"></a>
### File `src/aria/core/artifacts/schemas/trace.py`
- File Path: `src/aria/core/artifacts/schemas/trace.py`
- Role Summary: Execution trace schema for deterministic replay.
- Key Classes/Functions: classes=`ExecutionTrace`, `ObservationSnapshot`, `ReplayConfiguration`, `StepInput`, `StepOutcome`, `StepOutput`, `StepRecord`, `TraceVersion` | functions=`add_step`, `complete`, `get_failed_steps`, `get_step_by_capability` | enums=`StepOutcome`, `TraceVersion`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: step, outcome, error, capability. | outputs=Typed schemas/models used for validation and contracts.
- Dependencies: external=`__future__`, `datetime`, `enum`, `hashlib`, `json`, `pydantic`, `typing`, `uuid`
- Used By (Across Repo): `Docs/Persian/QA/report/master-execution-context.md` (string-path-ref); `Docs/Persian/phases/phase-14-artifacts.md` (string-path-ref); `Docs/Persian/phases/phase-18-deterministic-replay.md` (string-module-ref); `Docs/Persian/phases/phase-20-teacher-feedback.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/artifacts/schemas/__init__.py` (from-import,string-module-ref); `src/aria/core/artifacts/schemas/trace_store.py` (from-import,string-module-ref); `src/aria/replay/engine.py` (from-import,string-module-ref); `src/aria/replay/mocker.py` (from-import,string-module-ref); `src/aria/teacher/analyzer.py` (from-import,string-module-ref); ... (+6 more)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-artifacts-schemas-trace-store-py"></a>
### File `src/aria/core/artifacts/schemas/trace_store.py`
- File Path: `src/aria/core/artifacts/schemas/trace_store.py`
- Role Summary: Persistent storage for execution traces.
- Key Classes/Functions: classes=`TraceStore` | functions=`__init__`, `_load_index`, `_save_index`, `find_similar`, `get_recent`, `load`, `save`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: base_path, trace, trace_id, domain, limit, goal_pattern. | outputs=Typed schemas/models used for validation and contracts.
- Dependencies: internal=`aria.core.artifacts.schemas.trace`, `aria.utils.logging` | external=`__future__`, `json`, `pathlib`, `re`, `typing`
- Used By (Across Repo): `Docs/Persian/QA/report/master-execution-context.md` (string-path-ref); `Docs/Persian/phases/phase-14-artifacts.md` (string-path-ref); `Docs/Persian/phases/phase-18-deterministic-replay.md` (string-module-ref); `Docs/Persian/phases/phase-20-teacher-feedback.md` (string-module-ref); `Docs/Persian/phases/phase-34-golden-traces-testing.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/artifacts/schemas/__init__.py` (from-import,string-module-ref); `src/aria/replay/engine.py` (from-import,string-module-ref); `src/aria/teacher/analyzer.py` (from-import,string-module-ref); `src/aria/testing/golden/repository.py` (from-import,string-module-ref); ... (+4 more)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-artifacts-store-py"></a>
### File `src/aria/core/artifacts/store.py`
- File Path: `src/aria/core/artifacts/store.py`
- Role Summary: Content-addressed artifact store with lifecycle management.
- Key Classes/Functions: classes=`ArtifactMetadata`, `ArtifactStatus`, `ArtifactStore`, `ArtifactType` | functions=`__init__`, `_generate_path`, `_load_index`, `_save_index`, `compute_hash`, `get_artifact_store`, `list_metadata`, `load`, `promote`, `record_use` | enums=`ArtifactStatus`, `ArtifactType`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: base_path, content, artifact_type, semantic_name, content_hash, scope, domain, artifact_id. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.utils.logging` | external=`__future__`, `datetime`, `enum`, `hashlib`, `json`, `pathlib`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-14-artifacts.md` (string-path-ref); `Docs/Persian/QA/report/master-execution-context.md` (string-path-ref); `Docs/Persian/phases/phase-14-artifacts.md` (string-path-ref); `Docs/Persian/phases/phase-15-trust-envelope.md` (string-module-ref); `Docs/Persian/phases/phase-17-why-not-inspector.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/artifacts/__init__.py` (from-import,string-module-ref); `src/aria/core/trust/signals.py` (from-import,string-module-ref); `src/aria/inspector/inspector.py` (from-import,string-module-ref); `tests/unit/core/test_artifact_store.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-brain-init-py"></a>
### File `src/aria/core/brain/__init__.py`
- File Path: `src/aria/core/brain/__init__.py`
- Role Summary: Brain orchestration package.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.brain.graph`, `aria.core.brain.nodes`, `aria.core.brain.state`
- Used By (Across Repo): `Docs/English/phases/phase-00-foundation.md` (string-module-ref); `Docs/English/phases/phase-03-brain.md` (string-path-ref); `Docs/English/phases/phase-04-eye.md` (string-module-ref); `Docs/English/phases/phase-05-hand.md` (string-module-ref); `Docs/English/phases/phase-06-job-apply.md` (string-module-ref); `Docs/English/phases/phase-07-learning.md` (string-module-ref); `Docs/English/phases/phase-09-testing.md` (string-module-ref); `Docs/English/phases/phase-10-safety.md` (string-module-ref); `Docs/English/phases/phase-12-completion.md` (string-module-ref); `Docs/English/phases/phase-15-ui-integration.md` (string-module-ref); ... (+25 more)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-brain-capability-specs-py"></a>
### File `src/aria/core/brain/capability_specs.py`
- File Path: `src/aria/core/brain/capability_specs.py`
- Role Summary: Schema-first capability specifications for Brain planning/execution.
- Key Classes/Functions: classes=`AgentParams`, `CapabilitySpec`, `CapabilitySpecRegistry`, `CapabilityValidationResult`, `ClickParams`, `ExtractParams`, `FillParams`, `MLCoverLetterParams` | functions=`__init__`, `_block_local_and_metadata_urls`, `_default_specs`, `_ensure_target`, `all_specs`, `coverage_rows`, `get`, `get_capability_spec_registry`, `has`, `register` | dataclasses=`CapabilitySpec`, `CapabilityValidationResult` | enums=`SideEffectLevel`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: raw, specs, spec, capability_id, raw_params. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.schemas.execution` | external=`__future__`, `dataclasses`, `enum`, `pydantic`, `typing`, `urllib`
- Used By (Across Repo): `BRAIN_REFACTOR_REPORT.md` (string-path-ref); `BRAIN_REFACTOR_REPORT_V2.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/brain/executor_core.py` (from-import,string-module-ref); `src/aria/core/brain/nodes/planner.py` (from-import,string-module-ref); `src/aria/core/brain/nodes/reasoner.py` (from-import,string-module-ref); `tests/unit/core/brain/test_capability_registry_coverage.py` (from-import,string-module-ref); `tests/unit/core/brain/test_schema_first_validation.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-brain-coordination-py"></a>
### File `src/aria/core/brain/coordination.py`
- File Path: `src/aria/core/brain/coordination.py`
- Role Summary: Coordination guardrails for Brain runtime.
- Key Classes/Functions: classes=`ActionProposal`, `DecisionPriority`, `FinalDecider`, `FinalDecision`, `LoopBudget`, `LoopGuard` | functions=`__init__`, `_budget_error`, `_latest_tool_signature`, `_state_signature`, `apply_guardrail_failure`, `decide`, `from_state`, `observe`, `signature`, `to_log_dict` | dataclasses=`ActionProposal`, `FinalDecision`, `LoopBudget` | enums=`DecisionPriority`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: state, violation, proposals, budget, name, actual, limit. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.brain.state` | external=`__future__`, `dataclasses`, `datetime`, `enum`, `json`, `time`, `typing`
- Used By (Across Repo): `Docs/Persian/QA/report/brain-architecture-map.md` (string-path-ref); `Docs/Persian/QA/report/brain-state-safety.md` (string-path-ref); `Docs/Persian/QA/report/fix-log.md` (string-path-ref); `Docs/Persian/QA/report/phase-05-e2e/fixes.md` (string-path-ref); `outputs/arch_hardening/changes_summary.md` (string-path-ref); `outputs/arch_hardening/coordination_audit.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/brain/graph.py` (from-import,string-module-ref); `src/aria/core/brain/nodes/executor.py` (from-import,string-module-ref); `tests/unit/core/brain/test_coordination_guardrails.py` (from-import,string-module-ref); ... (+1 more)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-brain-executor-core-py"></a>
### File `src/aria/core/brain/executor_core.py`
- File Path: `src/aria/core/brain/executor_core.py`
- Role Summary: Core execution utilities shared by Brain executor flows.
- Key Classes/Functions: classes=`DomainGuardResult`, `ExecutorCore` | functions=`__init__`, `_is_local_or_metadata_url`, `_is_user_approved_domain`, `coerce_execution_config`, `enforce_runtime_destination`, `extract_runtime_url`, `get_spec`, `resolve_execution_config`, `should_default_require_human`, `validate_step` | dataclasses=`DomainGuardResult`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: capability_id, parameters, raw, payload, url. | outputs=ExecutionResult-like outcomes with normalized errors.
- Dependencies: internal=`aria.core.brain.capability_specs`, `aria.core.safety`, `aria.core.schemas.execution` | external=`__future__`, `dataclasses`, `typing`, `urllib`
- Used By (Across Repo): `BRAIN_REFACTOR_REPORT.md` (string-path-ref); `BRAIN_REFACTOR_REPORT_V2.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/brain/nodes/executor.py` (from-import,string-module-ref); `src/aria/core/brain/nodes/planner.py` (from-import,string-module-ref); `tests/unit/core/brain/test_schema_first_validation.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: partial side-effect، retry غیرقطعی، silent failure.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Execution-critical; failure can cause partial side-effects.

<a id="file-src-aria-core-brain-extraction-offers-py"></a>
### File `src/aria/core/brain/extraction/offers.py`
- File Path: `src/aria/core/brain/extraction/offers.py`
- Role Summary: Core offer extraction/persistence helpers (domain-agnostic).
- Key Classes/Functions: classes=`OfferRow` | functions=`append_jsonl`, `build_excel_from_jsonl`, `coerce_offer_row`, `default_excel_path`, `domain_base_from_goal`, `iter_jsonl`, `key`, `partial_results_path`, `product_short_from_goal`, `to_excel_row` | dataclasses=`OfferRow`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: goal, path, row, raw. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.utils.net`, `aria.utils.numbers`, `aria.utils.paths` | external=`__future__`, `dataclasses`, `json`, `pandas`, `pathlib`, `re`, `typing`
- Used By (Across Repo): `Docs/Persian/QA/report/brain-architecture-map.md` (string-path-ref); `Docs/Persian/phases/phase-14-artifacts.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/brain/nodes/executor.py` (from-import,string-module-ref); `src/aria/core/brain/playbooks/web_extraction.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-brain-graph-py"></a>
### File `src/aria/core/brain/graph.py`
- File Path: `src/aria/core/brain/graph.py`
- Role Summary: LangGraph assembly for ARIA Brain.
- Key Classes/Functions: classes=`Brain`, `BrainHandle` | functions=`__await__`, `__init__`, `_cleanup_run_memory`, `_consume_graph`, `_emit_terminal_once`, `_enforce_completion_postconditions`, `_get`, `_get_default_checkpointer`, `_get_or_create_async_checkpointer`, `_guarded_after_reasoner`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: route, state, checkpointer, goal, domain, session_id, user_id, user_preferences. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.adapters.redis.state_store`, `aria.core.brain.coordination`, `aria.core.brain.nodes.executor`, `aria.core.brain.nodes.hitl`, `aria.core.brain.nodes.observer`, `aria.core.brain.nodes.planner`, `aria.core.brain.nodes.reasoner`, `aria.core.brain.postconditions` | external=`__future__`, `asyncio`, `datetime`, `langgraph`, `pathlib`, `typing`, `uuid`
- Used By (Across Repo): `Docs/English/phases/phase-03-brain.md` (string-path-ref); `Docs/Persian/QA/report/brain-architecture-map.md` (string-path-ref); `Docs/Persian/QA/report/brain-graph-refactor.md` (string-path-ref); `Docs/Persian/QA/report/brain-state-safety.md` (string-path-ref); `Docs/Persian/QA/report/fix-log.md` (string-path-ref); `Docs/Persian/QA/report/master-execution-context.md` (string-path-ref); `Docs/Persian/QA/report/phase-01-context-understanding.md` (string-path-ref); `Docs/Persian/QA/report/phase-02-context-understanding.md` (string-path-ref); `Docs/Persian/QA/report/phase-02-emit-integrity.md` (string-path-ref); `Docs/Persian/QA/report/phase-02-fixes.md` (string-path-ref); ... (+20 more)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: تصمیم ناپایدار، terminal state نامعتبر، loop ناخواسته.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Lifecycle-critical; terminal transition risk exists.

<a id="file-src-aria-core-brain-nodes-init-py"></a>
### File `src/aria/core/brain/nodes/__init__.py`
- File Path: `src/aria/core/brain/nodes/__init__.py`
- Role Summary: Brain nodes exports.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.brain.nodes.executor`, `aria.core.brain.nodes.hitl`, `aria.core.brain.nodes.observer`, `aria.core.brain.nodes.planner`
- Used By (Across Repo): `Docs/English/phases/phase-03-brain.md` (string-path-ref); `Docs/Persian/phases/phase-03-brain.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/brain/__init__.py` (from-import,string-module-ref); `tests/unit/core/brain/test_observe_before_act.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-brain-nodes-executor-py"></a>
### File `src/aria/core/brain/nodes/executor.py`
- File Path: `src/aria/core/brain/nodes/executor.py`
- Role Summary: Executor node for ARIA Brain.
- Key Classes/Functions: classes=`ExecutorNode` | functions=`__call__`, `__init__`, `_apply_policy_actions`, `_attempt_first_action_fingerprints`, `_attempt_first_actions`, `_brain_discover_seller_area`, `_brain_extract_and_persist_offers`, `_brain_validate_offers`, `_brain_verify_learning_pipeline`, `_brain_verify_product_page`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: attempt, state, error_text, params, capability, text, event_type, payload. | outputs=ExecutionResult-like outcomes with normalized errors.
- Dependencies: internal=`aria.core.brain.coordination`, `aria.core.brain.executor_core`, `aria.core.brain.extraction.offers`, `aria.core.brain.playbooks.web_extraction`, `aria.core.brain.policy_evaluator`, `aria.core.brain.state`, `aria.core.eye`, `aria.core.hand` | external=`__future__`, `asyncio`, `datetime`, `hashlib`, `json`, `pathlib`, `re`, `time`
- Used By (Across Repo): `BRAIN_REFACTOR_REPORT.md` (string-path-ref); `BRAIN_REFACTOR_REPORT_V2.md` (string-path-ref); `Docs/English/phases/phase-03-brain.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-10-safety.md` (string-path-ref); `Docs/English/phases/phase-12-completion.md` (string-path-ref); `Docs/Persian/QA/report/brain-architecture-map.md` (string-path-ref); `Docs/Persian/QA/report/phase-02-context-understanding.md` (string-path-ref); `Docs/Persian/QA/report/phase-05-e2e/digikala-real-e2e-run-fix-4.txt` (string-module-ref); `Docs/Persian/phases/phase-03-brain.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-10-safety.md` (string-path-ref); ... (+15 more)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: partial side-effect، retry غیرقطعی، silent failure.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Execution-critical; failure can cause partial side-effects.

<a id="file-src-aria-core-brain-nodes-hitl-py"></a>
### File `src/aria/core/brain/nodes/hitl.py`
- File Path: `src/aria/core/brain/nodes/hitl.py`
- Role Summary: Human-in-the-loop node for ARIA Brain.
- Key Classes/Functions: classes=`HITLDecisionState`, `HITLNode` | functions=`__call__`, `__init__`, `_decision_state_for_action`, `_emit_event`, `_wait_for_response`, `submit_hitl_response` | enums=`HITLDecisionState`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: action, session_id, response, poll_interval, state, request_id, timeout_seconds, event_type. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.adapters.redis`, `aria.core.brain.state`, `aria.models.events`, `aria.utils.events`, `aria.utils.logging` | external=`__future__`, `asyncio`, `datetime`, `enum`
- Used By (Across Repo): `BRAIN_REFACTOR_REPORT_V2.md` (string-path-ref); `Docs/English/phases/phase-03-brain.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-11-vendor-integrations.md` (string-module-ref); `Docs/Persian/QA/report/brain-architecture-map.md` (string-path-ref); `Docs/Persian/QA/report/brain-hitl-hardening.md` (string-path-ref); `Docs/Persian/QA/report/brain-state-safety.md` (string-path-ref); `Docs/Persian/QA/report/fix-log.md` (string-path-ref); `Docs/Persian/QA/report/master-execution-context.md` (string-path-ref); `Docs/Persian/QA/report/phase-02-concurrency-audit.md` (string-path-ref); `Docs/Persian/QA/report/phase-02-context-understanding.md` (string-path-ref); ... (+19 more)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Human-approval critical path.

<a id="file-src-aria-core-brain-nodes-observer-py"></a>
### File `src/aria/core/brain/nodes/observer.py`
- File Path: `src/aria/core/brain/nodes/observer.py`
- Role Summary: Observer node for ARIA Brain.
- Key Classes/Functions: classes=`ObserverNode` | functions=`__call__`, `__init__`, `_build_fast_fallback_observation`, `_check_hitl_needed`, `_emit_event`, `_enrich_degraded_observation`, `_needs_human_for_login`, `_observe_timeout_seconds`, `_resolve_observer_timeout_seconds`, `_should_use_fast_fallback`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: state, observation, goal, event_type, payload. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.brain.observation_sanitizer`, `aria.core.brain.state`, `aria.core.eye`, `aria.models.events`, `aria.utils.events`, `aria.utils.logging` | external=`__future__`, `asyncio`, `datetime`, `json`, `os`, `typing`, `uuid`
- Used By (Across Repo): `BRAIN_REFACTOR_REPORT.md` (string-path-ref); `Docs/English/phases/phase-03-brain.md` (string-module-ref,string-path-ref); `Docs/Persian/QA/report/brain-architecture-map.md` (string-path-ref); `Docs/Persian/QA/report/brain-reasoning-stability.md` (string-path-ref); `Docs/Persian/QA/report/phase-05-e2e/digikala-real-e2e-run-fix-10-fast-fallback.txt` (string-module-ref); `Docs/Persian/QA/report/phase-05-e2e/digikala-real-e2e-run-fix-11-early-web-step-guard.txt` (string-module-ref); `Docs/Persian/phases/phase-03-brain.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/brain/graph.py` (from-import,string-module-ref); `src/aria/core/brain/nodes/__init__.py` (from-import,string-module-ref); ... (+5 more)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-brain-nodes-planner-py"></a>
### File `src/aria/core/brain/nodes/planner.py`
- File Path: `src/aria/core/brain/nodes/planner.py`
- Role Summary: Planner node for ARIA Brain.
- Key Classes/Functions: classes=`PlanOutput`, `PlannerNode`, `StepOutput` | functions=`__call__`, `__init__`, `_apply_domain_policy`, `_build_low_confidence_update`, `_build_prompt`, `_build_todo_list`, `_classify_task`, `_goal_allows_url`, `_heuristic_task_class`, `_normalize_capability`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: text, state, context, response, goal, domain, content, plan. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.brain.capability_specs`, `aria.core.brain.executor_core`, `aria.core.brain.planning.web_extraction`, `aria.core.brain.state`, `aria.core.learning.lessons`, `aria.core.llm`, `aria.core.llm.response_cache`, `aria.core.memory` | external=`__future__`, `datetime`, `json`, `pydantic`, `time`, `typing`, `urllib`, `uuid`
- Used By (Across Repo): `BRAIN_REFACTOR_REPORT.md` (string-path-ref); `Docs/English/phases/phase-03-brain.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-10-safety.md` (string-path-ref); `Docs/Persian/QA/report/brain-architecture-map.md` (string-path-ref); `Docs/Persian/QA/report/brain-reasoning-stability.md` (string-path-ref); `Docs/Persian/phases/phase-03-brain.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-10-safety.md` (string-path-ref); `Docs/Persian/phases/phase-37-adaptive-routing-and-continual-qlora.md` (string-path-ref); `outputs/arch_hardening/coordination_audit.md` (string-path-ref); `outputs/arch_hardening/latency_audit.md` (string-path-ref); ... (+12 more)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: تصمیم ناپایدار، terminal state نامعتبر، loop ناخواسته.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-brain-nodes-reasoner-py"></a>
### File `src/aria/core/brain/nodes/reasoner.py`
- File Path: `src/aria/core/brain/nodes/reasoner.py`
- Role Summary: Structured decision node for ARIA Brain.
- Key Classes/Functions: classes=`ReasonerNode` | functions=`__call__`, `_append_todo_note`, `_coerce_risk_flags`, `_current_attempt_execution_count`, `_format_observation`, `_format_rationale`, `_is_degraded_observation`, `_is_high_risk_capability`, `_is_low_context_observation`, `_needs_human_for_blockers`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: state, observation, todos, step_id, note, capability, goal, content. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.brain.capability_specs`, `aria.core.brain.state`, `aria.core.llm`, `aria.core.llm.base`, `aria.core.llm.response_cache`, `aria.models.events.envelope`, `aria.utils.events`, `aria.utils.logging` | external=`__future__`, `datetime`, `json`, `time`, `typing`, `uuid`
- Used By (Across Repo): `BRAIN_REFACTOR_REPORT.md` (string-path-ref); `BRAIN_REFACTOR_REPORT_V2.md` (string-path-ref); `Docs/Persian/QA/report/brain-architecture-map.md` (string-path-ref); `Docs/Persian/QA/report/brain-reasoning-stability.md` (string-path-ref); `Docs/Persian/phases/phase-37-adaptive-routing-and-continual-qlora.md` (string-path-ref); `outputs/arch_hardening/coordination_audit.md` (string-path-ref); `outputs/arch_hardening/latency_audit.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/brain/graph.py` (from-import,string-module-ref); `tests/e2e/test_full_workflow.py` (import,string-module-ref); ... (+5 more)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: تصمیم ناپایدار، terminal state نامعتبر، loop ناخواسته.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-brain-observation-sanitizer-py"></a>
### File `src/aria/core/brain/observation_sanitizer.py`
- File Path: `src/aria/core/brain/observation_sanitizer.py`
- Role Summary: Observation sanitization for trust boundaries and injection detection.
- Key Classes/Functions: classes=`ObservationSanitizer`, `SanitizationResult` | functions=`sanitize` | dataclasses=`SanitizationResult`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: raw_observation. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `dataclasses`, `re`, `typing`, `urllib`
- Used By (Across Repo): `BRAIN_REFACTOR_REPORT.md` (string-path-ref); `BRAIN_REFACTOR_REPORT_V2.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/brain/nodes/observer.py` (from-import,string-module-ref); `tests/unit/core/brain/test_injection_safety.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-brain-planning-web-extraction-py"></a>
### File `src/aria/core/brain/planning/web_extraction.py`
- File Path: `src/aria/core/brain/planning/web_extraction.py`
- Role Summary: Deterministic planning template for web extraction tasks.
- Key Classes/Functions: functions=`build_web_extraction_plan`, `is_web_extraction_goal`, `template_capabilities`, `template_debug_summary`, `verify_web_extraction_plan`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: goal, plan. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.brain.state`, `aria.utils.net` | external=`__future__`, `typing`, `uuid`
- Used By (Across Repo): `Docs/Persian/phases/phase-03-brain.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/brain/nodes/planner.py` (from-import,string-module-ref); `tests/unit/test_planner_web_extraction_template.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-brain-playbooks-init-py"></a>
### File `src/aria/core/brain/playbooks/__init__.py`
- File Path: `src/aria/core/brain/playbooks/__init__.py`
- Role Summary: Brain playbooks package.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.brain.playbooks.web_extraction`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-brain-playbooks-web-extraction-py"></a>
### File `src/aria/core/brain/playbooks/web_extraction.py`
- File Path: `src/aria/core/brain/playbooks/web_extraction.py`
- Role Summary: Deterministic web extraction playbook used by Brain executor.
- Key Classes/Functions: functions=`run_extract_and_persist_offers`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: state. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.brain.extraction.offers`, `aria.core.brain.state`, `aria.core.eye`, `aria.core.hand`, `aria.core.learning.lessons`, `aria.core.llm`, `aria.utils.net` | external=`__future__`, `asyncio`, `pathlib`, `typing`
- Used By (Across Repo): `BRAIN_REFACTOR_REPORT.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/brain/nodes/executor.py` (from-import,string-module-ref); `src/aria/core/brain/playbooks/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-brain-policy-evaluator-py"></a>
### File `src/aria/core/brain/policy_evaluator.py`
- File Path: `src/aria/core/brain/policy_evaluator.py`
- Role Summary: Active policy evaluation for ARIA Brain.
- Key Classes/Functions: classes=`PolicyActionType`, `PolicyDecision`, `PolicyEvaluator` | functions=`__init__`, `_apply`, `_check_condition`, `_evaluate_policy`, `_extract_context_value`, `_get_policies`, `_is_policy_applicable`, `clear_cache`, `evaluate`, `get_policy_evaluator` | dataclasses=`PolicyDecision` | enums=`PolicyActionType`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: context, path, capability, parameters, domain, policy, condition, result. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.memory`, `aria.utils.logging` | external=`__future__`, `dataclasses`, `datetime`, `enum`, `fnmatch`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-12-completion.md` (string-module-ref,string-path-ref); `Docs/Persian/QA/report/brain-architecture-map.md` (string-path-ref); `Docs/Persian/phases/phase-12-completion.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/brain/nodes/executor.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-brain-postconditions-py"></a>
### File `src/aria/core/brain/postconditions.py`
- File Path: `src/aria/core/brain/postconditions.py`
- Role Summary: Post-condition checks for Brain task completion.
- Key Classes/Functions: classes=`ArtifactVerificationResult` | functions=`_looks_like_supported_artifact`, `_normalize_artifact_token`, `_validate_docx`, `_validate_xlsx`, `infer_expected_artifacts`, `to_error_details`, `verify_expected_artifacts` | dataclasses=`ArtifactVerificationResult`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: goal, expected_artifacts, token, path. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.utils.paths` | external=`__future__`, `dataclasses`, `pathlib`, `re`, `typing`, `zipfile`
- Used By (Across Repo): `Docs/Persian/QA/report/brain-architecture-map.md` (string-path-ref); `outputs/codeonly_repair_summary.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/brain/graph.py` (from-import,string-module-ref); `tests/unit/core/brain/test_postconditions.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-brain-state-py"></a>
### File `src/aria/core/brain/state.py`
- File Path: `src/aria/core/brain/state.py`
- Role Summary: Agent state definitions for ARIA Brain.
- Key Classes/Functions: classes=`AgentState`, `ExecutionRecord`, `HITLRequest`, `Plan`, `Step`, `StepStatus`, `TaskClass`, `TaskStatus` | functions=`_message_to_dict`, `create_initial_state`, `current_step`, `deserialize_state`, `has_failed`, `is_complete`, `mark_completed`, `record_execution`, `serialize_state` | enums=`StepStatus`, `TaskClass`, `TaskStatus`, `TodoStatus`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: session_id, user_id, goal, domain, user_preferences, automation_mode, state, step_id. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.schemas.execution` | external=`__future__`, `collections`, `datetime`, `enum`, `langgraph`, `pydantic`, `typing`, `uuid`
- Used By (Across Repo): `Docs/English/phases/phase-03-brain.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-09-testing.md` (string-module-ref); `Docs/English/phases/phase-12-completion.md` (string-module-ref,string-path-ref); `Docs/Persian/QA/report/brain-architecture-map.md` (string-path-ref); `Docs/Persian/QA/report/brain-state-safety.md` (string-path-ref); `Docs/Persian/QA/report/master-execution-context.md` (string-path-ref); `Docs/Persian/phases/phase-03-brain.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-09-testing.md` (string-module-ref); `Docs/Persian/phases/phase-12-completion.md` (string-module-ref,string-path-ref); `outputs/arch_hardening/latency_audit.md` (string-path-ref); ... (+34 more)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-config-init-py"></a>
### File `src/aria/core/config/__init__.py`
- File Path: `src/aria/core/config/__init__.py`
- Role Summary: Runtime configuration helpers for ARIA core components.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.config.ab_testing`, `aria.core.config.feature_flags`
- Used By (Across Repo): `Docs/Persian/phases/phase-20-teacher-feedback.md` (string-module-ref); `Docs/Persian/phases/phase-34-golden-traces-testing.md` (string-module-ref); `Docs/Persian/phases/phase-35-e2e-prr.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/routes/features.py` (from-import,string-module-ref); `src/aria/cli/commands/config_cmd.py` (from-import,string-module-ref); `src/aria/cli/commands/feature.py` (from-import,string-module-ref); `src/aria/core/hand/executor.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-config-ab-testing-py"></a>
### File `src/aria/core/config/ab_testing.py`
- File Path: `src/aria/core/config/ab_testing.py`
- Role Summary: A/B testing primitives for controlled feature rollout.
- Key Classes/Functions: classes=`ABTestManager`, `Experiment`, `ExperimentResult`, `Variant`, `VariantStats` | functions=`__init__`, `_two_proportion_p_value`, `conversion_rate`, `create_experiment`, `end_experiment`, `get_ab_test_manager`, `get_variant`, `normalized_weights`, `record_conversion`, `record_exposure` | dataclasses=`Experiment`, `Variant`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: conversions_a, total_a, conversions_b, total_b, name, variants, experiment_name, subject_id. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.utils.logging` | external=`__future__`, `dataclasses`, `datetime`, `hashlib`, `math`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-20-cli-deployment-flags.md` (string-path-ref); `Docs/Persian/phases/phase-30-cli-deployment-flags.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/config/__init__.py` (from-import,string-module-ref); `tests/unit/core/test_ab_testing.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-config-feature-flags-py"></a>
### File `src/aria/core/config/feature_flags.py`
- File Path: `src/aria/core/config/feature_flags.py`
- Role Summary: Runtime feature flag management with Redis/file persistence.
- Key Classes/Functions: classes=`FeatureFlag`, `FeatureFlagManager` | functions=`__init__`, `_close_redis`, `_get_redis`, `_load_from_disk`, `_load_from_redis`, `_mark_redis_restored`, `_mark_redis_unavailable`, `_persist_and_close`, `_persist_async`, `_persist_disk`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: flag_name, name, subject_id. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.utils.logging` | external=`__future__`, `asyncio`, `datetime`, `hashlib`, `json`, `os`, `pathlib`, `pydantic`
- Used By (Across Repo): `Docs/English/phases/phase-20-cli-deployment-flags.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-30-cli-deployment-flags.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/config/__init__.py` (from-import,string-module-ref); `tests/unit/core/test_feature_flags.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-eval-init-py"></a>
### File `src/aria/core/eval/__init__.py`
- File Path: `src/aria/core/eval/__init__.py`
- Role Summary: Agent-OS evaluation metrics primitives.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.eval.metrics`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-eval-metrics-py"></a>
### File `src/aria/core/eval/metrics.py`
- File Path: `src/aria/core/eval/metrics.py`
- Role Summary: Structured Agent-OS metrics emission with idempotent keys.
- Key Classes/Functions: classes=`AgentMetricEvent`, `AgentOSMetric`, `AgentOSMetricsEmitter` | functions=`__init__`, `_normalize_user_id`, `emit_metric`, `intervention_rate`, `regret_rate`, `task_success_rate`, `time_to_first_success`, `why_why_not_helpfulness`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: user_id. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.events.keying` | external=`__future__`, `datetime`, `hashlib`, `pydantic`, `typing`
- Used By (Across Repo): `outputs/market_readiness/changes_summary.md` (string-path-ref); `outputs/market_readiness/eval_metrics.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/eval/__init__.py` (from-import,string-module-ref); `tests/unit/core/eval/test_metrics.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-events-init-py"></a>
### File `src/aria/core/events/__init__.py`
- File Path: `src/aria/core/events/__init__.py`
- Role Summary: Package initializer: تنظیم namespace/export و wiring اولیه.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: No explicit imports detected (or dynamic/runtime imports only).
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.
- Parse Notes: `syntax_error: invalid non-printable character U+FEFF line=1`

<a id="file-src-aria-core-events-keying-py"></a>
### File `src/aria/core/events/keying.py`
- File Path: `src/aria/core/events/keying.py`
- Role Summary: Event key/idempotency helpers for Kafka-ready ARIA events.
- Key Classes/Functions: functions=`_redact`, `build_error_hash`, `build_event_key`, `privacy_safe_payload`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: payload, value, key. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `hashlib`, `json`, `typing`
- Used By (Across Repo): `outputs/market_readiness/kafka_schema.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/eval/metrics.py` (from-import,string-module-ref); `src/aria/core/teacher_judge/learning.py` (from-import,string-module-ref); `src/aria/teacher/judge.py` (from-import,string-module-ref); `src/aria/utils/events.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-events-schemas-agent-os-metric-event-schema-json"></a>
### File `src/aria/core/events/schemas/agent_os_metric_event.schema.json`
- File Path: `src/aria/core/events/schemas/agent_os_metric_event.schema.json`
- Role Summary: Schema/model contract: typing/validation/data shape.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Structured key/value payload. | outputs=Config/data object consumed by runtime.
- Dependencies: N/A (non-Python asset).
- Used By (Across Repo): `outputs/market_readiness/eval_metrics.md` (string-path-ref); `outputs/market_readiness/kafka_schema.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `tests/unit/core/eval/test_metrics.py` (string-path-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-events-schemas-agent-runtime-event-schema-json"></a>
### File `src/aria/core/events/schemas/agent_runtime_event.schema.json`
- File Path: `src/aria/core/events/schemas/agent_runtime_event.schema.json`
- Role Summary: Schema/model contract: typing/validation/data shape.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Structured key/value payload. | outputs=Config/data object consumed by runtime.
- Dependencies: N/A (non-Python asset).
- Used By (Across Repo): `outputs/market_readiness/eval_metrics.md` (string-path-ref); `outputs/market_readiness/kafka_schema.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-events-validator-py"></a>
### File `src/aria/core/events/validator.py`
- File Path: `src/aria/core/events/validator.py`
- Role Summary: Support module for ARIA runtime behavior.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: No explicit imports detected (or dynamic/runtime imports only).
- Used By (Across Repo): `Docs/English/phases/phase-22-observability-completion.md` (string-path-ref); `Docs/English/phases/phase-23-component-tests.md` (string-module-ref); `Docs/Persian/phases/phase-32-observability-completion.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/events/__init__.py` (string-module-ref); `src/aria/utils/events.py` (from-import,string-module-ref); `tests/unit/events/test_validator.py` (string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.
- Parse Notes: `syntax_error: invalid non-printable character U+FEFF line=1`

<a id="file-src-aria-core-eye-init-py"></a>
### File `src/aria/core/eye/__init__.py`
- File Path: `src/aria/core/eye/__init__.py`
- Role Summary: Eye component exports.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.eye.eye`, `aria.core.eye.models`, `aria.core.eye.screenshot`, `aria.core.eye.uiref`, `aria.core.eye.vlm`
- Used By (Across Repo): `Docs/English/phases/phase-03-brain.md` (string-module-ref); `Docs/English/phases/phase-04-eye.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-05-hand.md` (string-module-ref); `Docs/English/phases/phase-06-job-apply.md` (string-module-ref); `Docs/English/phases/phase-07-learning.md` (string-module-ref); `Docs/English/phases/phase-09-testing.md` (string-module-ref); `Docs/English/phases/phase-11-vendor-integrations.md` (string-module-ref); `Docs/Persian/phases/phase-03-brain.md` (string-module-ref); `Docs/Persian/phases/phase-04-eye.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-05-hand.md` (string-module-ref); ... (+16 more)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-eye-eye-py"></a>
### File `src/aria/core/eye/eye.py`
- File Path: `src/aria/core/eye/eye.py`
- Role Summary: Eye service orchestrating perception.
- Key Classes/Functions: classes=`Eye` | functions=`__init__`, `_detect_blockers`, `_emit_observation_event`, `_extract_elements`, `_parse_blocker_type`, `_parse_element_type`, `extract_uiref`, `get_eye`, `locate_element`, `observe`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: value, page, domain, context, source, vlm_analysis, description, screenshot. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.eye.models`, `aria.core.eye.screenshot`, `aria.core.eye.uiref`, `aria.core.eye.vlm`, `aria.models.events`, `aria.utils.events`, `aria.utils.logging` | external=`__future__`, `typing`, `uuid`
- Used By (Across Repo): `Docs/English/phases/phase-04-eye.md` (string-path-ref); `Docs/Persian/phases/phase-04-eye.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/eye/__init__.py` (from-import,string-module-ref); `tests/integration/test_eye.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-eye-models-py"></a>
### File `src/aria/core/eye/models.py`
- File Path: `src/aria/core/eye/models.py`
- Role Summary: Models for Eye observations and UI elements.
- Key Classes/Functions: classes=`Blocker`, `BlockerType`, `Element`, `ElementType`, `Location`, `Observation`, `PageState` | functions=`center`, `get_element_by_text`, `get_element_by_type`, `is_blocked` | enums=`BlockerType`, `ElementType`, `PageState`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: element_type, text. | outputs=Typed schemas/models used for validation and contracts.
- Dependencies: external=`__future__`, `datetime`, `enum`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-04-eye.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-04-eye.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/eye/__init__.py` (from-import,string-module-ref); `src/aria/core/eye/eye.py` (from-import,string-module-ref); `tests/integration/test_eye.py` (from-import,string-module-ref); `tests/integration/test_form_filler.py` (from-import,string-module-ref); `tests/integration/test_vendor_integrations.py` (from-import,string-module-ref); `tests/unit/test_observer.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-eye-observation-diff-py"></a>
### File `src/aria/core/eye/observation_diff.py`
- File Path: `src/aria/core/eye/observation_diff.py`
- Role Summary: Observation Diffing for action verification.
- Key Classes/Functions: classes=`ObservationDiff` | functions=`_element_key`, `compute_screenshot_hash`, `diff_observations` | dataclasses=`ObservationDiff`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: image_base64, prev, current, element. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.utils.logging` | external=`__future__`, `dataclasses`, `hashlib`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-eye-screenshot-py"></a>
### File `src/aria/core/eye/screenshot.py`
- File Path: `src/aria/core/eye/screenshot.py`
- Role Summary: Screenshot capture utilities for Eye.
- Key Classes/Functions: classes=`Screenshot`, `ScreenshotService` | functions=`__init__`, `_enforce_storage_limit`, `_extension_for_format`, `_normalize_format`, `_persist`, `_pil_format`, `_resolve_dimensions`, `base64`, `capture`, `capture_browser`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: image_format, image_bytes, viewport, width, height, source, path, storage_dir. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.utils.logging` | external=`PIL`, `__future__`, `asyncio`, `base64`, `datetime`, `io`, `pathlib`, `pyautogui`
- Used By (Across Repo): `Docs/English/phases/phase-04-eye.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-04-eye.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/eye/__init__.py` (from-import,string-module-ref); `src/aria/core/eye/eye.py` (from-import,string-module-ref); `src/aria/core/eye/vlm.py` (from-import,string-module-ref); `tests/e2e/test_real_browser.py` (from-import,string-module-ref); `tests/integration/test_browser_adapter.py` (from-import,string-module-ref); `tests/integration/test_eye.py` (from-import,string-module-ref); `tests/unit/test_screenshot.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-eye-uiref-py"></a>
### File `src/aria/core/eye/uiref.py`
- File Path: `src/aria/core/eye/uiref.py`
- Role Summary: UI reference extraction and storage for Eye.
- Key Classes/Functions: classes=`BoundingBox`, `Locator`, `LocatorType`, `UIRef`, `UIRefExtractor` | functions=`__init__`, `_dedupe_locators`, `_slugify`, `add_vision_locator`, `area`, `center`, `contains_point`, `extract_from_element`, `find_uiref`, `get_best_locator` | enums=`LocatorType`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: text, locators, px, py, other, bbox, confidence, semantic_memory. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.core.memory`, `aria.utils.logging` | external=`__future__`, `datetime`, `enum`, `pydantic`, `re`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-04-eye.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-07-learning.md` (string-module-ref); `Docs/English/phases/phase-12-completion.md` (string-module-ref); `Docs/English/phases/phase-14-artifacts.md` (string-path-ref); `Docs/Persian/phases/phase-04-eye.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-07-learning.md` (string-module-ref); `Docs/Persian/phases/phase-12-completion.md` (string-module-ref); `Docs/Persian/phases/phase-14-artifacts.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/eye/__init__.py` (from-import,string-module-ref); ... (+6 more)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-eye-vlm-py"></a>
### File `src/aria/core/eye/vlm.py`
- File Path: `src/aria/core/eye/vlm.py`
- Role Summary: Vision-language model analyzer for Eye.
- Key Classes/Functions: classes=`VLMAnalyzer` | functions=`__init__`, `_get_ocr_model`, `_parse_json_response`, `analyze`, `extract_text`, `get_vlm_analyzer`, `locate_element`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: content, language, screenshot, context, description. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.core.eye.screenshot`, `aria.core.llm`, `aria.core.llm.base`, `aria.utils.logging` | external=`__future__`, `asyncio`, `json`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-04-eye.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-04-eye.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/eye/__init__.py` (from-import,string-module-ref); `src/aria/core/eye/eye.py` (from-import,string-module-ref); `tests/unit/test_vlm.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-hand-init-py"></a>
### File `src/aria/core/hand/__init__.py`
- File Path: `src/aria/core/hand/__init__.py`
- Role Summary: Hand component exports.
- Key Classes/Functions: functions=`__getattr__`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: name. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.adapters.browser`, `aria.adapters.desktop`, `aria.adapters.ml`, `aria.core.hand.capability`, `aria.core.hand.contracts`, `aria.core.hand.executor`, `aria.core.hand.hand`, `aria.core.hand.uiref_resolver` | external=`__future__`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-03-brain.md` (string-module-ref); `Docs/English/phases/phase-05-hand.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-06-job-apply.md` (string-module-ref); `Docs/English/phases/phase-07-learning.md` (string-module-ref); `Docs/English/phases/phase-09-testing.md` (string-module-ref); `Docs/English/phases/phase-10-safety.md` (string-module-ref); `Docs/English/phases/phase-12-completion.md` (string-module-ref); `Docs/English/phases/phase-15-ui-integration.md` (string-module-ref); `Docs/English/phases/phase-21-brain-hand-contract.md` (string-module-ref); `Docs/Persian/phases/phase-03-brain.md` (string-module-ref); ... (+20 more)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-hand-capability-py"></a>
### File `src/aria/core/hand/capability.py`
- File Path: `src/aria/core/hand/capability.py`
- Role Summary: Capability interfaces for Hand adapters.
- Key Classes/Functions: classes=`Capability`, `CapabilityAdapter`, `CapabilityCategory`, `CapabilityResult` | functions=`capabilities`, `category`, `cleanup`, `execute`, `fail`, `initialize`, `ok` | enums=`Capability`, `CapabilityCategory`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: data, error, capability, parameters, context. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.schemas.execution` | external=`__future__`, `abc`, `enum`, `pydantic`, `typing`
- Used By (Across Repo): `BRAIN_REFACTOR_REPORT.md` (string-path-ref); `Docs/English/phases/phase-05-hand.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-06-job-apply.md` (string-module-ref); `Docs/Persian/phases/phase-05-hand.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-06-job-apply.md` (string-module-ref); `HAND_HARDENING_REPORT.md` (string-path-ref); `scripts/e2e/run_resume_germany_apply_scenario.py` (from-import,string-module-ref); `scripts/e2e/run_windows_real_world_scenarios.py` (from-import,string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/adapters/browser/adapter.py` (from-import,string-module-ref); ... (+30 more)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-hand-contracts-py"></a>
### File `src/aria/core/hand/contracts.py`
- File Path: `src/aria/core/hand/contracts.py`
- Role Summary: Canonical execution contracts and Hand normalization helpers.
- Key Classes/Functions: functions=`build_execution_result_from_capability_result`, `categorize_error`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: error_message. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.hand.capability`, `aria.core.schemas.execution` | external=`__future__`, `datetime`, `typing`
- Used By (Across Repo): `HAND_HARDENING_REPORT.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/hand/__init__.py` (from-import,string-module-ref); `src/aria/core/hand/executor.py` (from-import,string-module-ref); `src/aria/core/hand/hand.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-hand-executor-py"></a>
### File `src/aria/core/hand/executor.py`
- File Path: `src/aria/core/hand/executor.py`
- Role Summary: Hand executor for Brain <-> Hand contract with deterministic safety wrappers.
- Key Classes/Functions: classes=`HandExecutor` | functions=`__init__`, `_apply_runtime_guards`, `_build_blocked_result`, `_build_execution_context_payload`, `_build_observation`, `_desktop_scope`, `_emit_completed`, `_emit_started`, `_execute_capability`, `_execute_once`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: call, result, parameters, idempotency_key, payload, hand, cap_result, error. | outputs=ExecutionResult-like outcomes with normalized errors.
- Dependencies: internal=`aria.core.config`, `aria.core.hand`, `aria.core.hand.contracts`, `aria.core.hand.guards`, `aria.core.hand.idempotency_store`, `aria.core.hand.observation_sanitizer`, `aria.core.hand.telemetry`, `aria.core.hand.windows` | external=`__future__`, `asyncio`, `datetime`, `typing`
- Used By (Across Repo): `BRAIN_REFACTOR_REPORT_V2.md` (string-path-ref); `Docs/Persian/phases/phase-31-brain-hand-contract.md` (string-path-ref); `HAND_HARDENING_REPORT.md` (string-path-ref); `outputs/market_readiness/changes_summary.md` (string-path-ref); `outputs/market_readiness/security_model.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/brain/nodes/executor.py` (from-import-symbol); `src/aria/core/hand/__init__.py` (from-import,string-module-ref); `tests/integration/test_hand_desktop_stabilization.py` (from-import,import,string-module-ref); `tests/integration/test_hand_executor_idempotency_shared.py` (from-import,import,string-module-ref); ... (+4 more)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: partial side-effect، retry غیرقطعی، silent failure.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Execution-critical; failure can cause partial side-effects.

<a id="file-src-aria-core-hand-guards-init-py"></a>
### File `src/aria/core/hand/guards/__init__.py`
- File Path: `src/aria/core/hand/guards/__init__.py`
- Role Summary: Hand runtime guard exports.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.hand.guards.desktop_guard`, `aria.core.hand.guards.domain_guard`, `aria.core.hand.guards.ssrf_guard`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/adapters/browser/adapter.py` (from-import,string-module-ref); `src/aria/core/hand/executor.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-hand-guards-desktop-guard-py"></a>
### File `src/aria/core/hand/guards/desktop_guard.py`
- File Path: `src/aria/core/hand/guards/desktop_guard.py`
- Role Summary: Desktop safety guardrails for dangerous actions and stabilization hints.
- Key Classes/Functions: classes=`DesktopGuard`, `DesktopGuardDecision` | functions=`evaluate` | dataclasses=`DesktopGuardDecision`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: capability, parameters. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `dataclasses`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/hand/guards/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: UI automation-sensitive; ambiguity/mis-click risk.

<a id="file-src-aria-core-hand-guards-domain-guard-py"></a>
### File `src/aria/core/hand/guards/domain_guard.py`
- File Path: `src/aria/core/hand/guards/domain_guard.py`
- Role Summary: Runtime domain policy enforcement using source-of-truth URLs.
- Key Classes/Functions: classes=`DomainDecision`, `RuntimeDomainGuard` | functions=`__init__`, `_is_user_approved_domain`, `evaluate` | dataclasses=`DomainDecision`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: url, approved_domains. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.hand.guards.ssrf_guard`, `aria.core.safety` | external=`__future__`, `dataclasses`, `typing`, `urllib`
- Used By (Across Repo): `HAND_HARDENING_REPORT.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/hand/guards/__init__.py` (from-import,string-module-ref); `tests/unit/core/hand/guards/test_domain_guard.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-hand-guards-ssrf-guard-py"></a>
### File `src/aria/core/hand/guards/ssrf_guard.py`
- File Path: `src/aria/core/hand/guards/ssrf_guard.py`
- Role Summary: Layered SSRF and local-resource destination guardrails.
- Key Classes/Functions: classes=`SSRFDecision`, `SSRFGuard` | functions=`evaluate` | dataclasses=`SSRFDecision`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: url. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `dataclasses`, `ipaddress`, `urllib`
- Used By (Across Repo): `HAND_HARDENING_REPORT.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/hand/guards/__init__.py` (from-import,string-module-ref); `src/aria/core/hand/guards/domain_guard.py` (from-import,string-module-ref); `tests/unit/core/hand/guards/test_ssrf_guard.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-hand-hand-py"></a>
### File `src/aria/core/hand/hand.py`
- File Path: `src/aria/core/hand/hand.py`
- Role Summary: Hand service for executing capabilities.
- Key Classes/Functions: classes=`Hand` | functions=`__init__`, `browser_adapter`, `cleanup`, `execute`, `execute_call`, `execute_with_retry`, `get_adapter`, `get_hand`, `get_web_current_url`, `initialize`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: adapter, capability, parameters, context, call, max_retries, retry_delay. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.adapters.browser`, `aria.adapters.cursor`, `aria.adapters.desktop`, `aria.adapters.ml`, `aria.config`, `aria.core.hand.capability`, `aria.core.hand.contracts`, `aria.core.safety` | external=`__future__`, `datetime`, `typing`
- Used By (Across Repo): `BRAIN_REFACTOR_REPORT_V2.md` (string-path-ref); `Docs/English/phases/phase-05-hand.md` (string-path-ref); `Docs/English/phases/phase-10-safety.md` (string-path-ref); `Docs/Persian/phases/phase-05-hand.md` (string-path-ref); `Docs/Persian/phases/phase-10-safety.md` (string-path-ref); `HAND_HARDENING_REPORT.md` (string-path-ref); `golden_traces/cursor/open_file.yaml` (string-path-ref); `outputs/vendor_research_usage_report.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/hand/__init__.py` (from-import,string-module-ref); ... (+1 more)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-hand-idempotency-init-py"></a>
### File `src/aria/core/hand/idempotency/__init__.py`
- File Path: `src/aria/core/hand/idempotency/__init__.py`
- Role Summary: Idempotency backend exports.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.hand.idempotency.memory_store`, `aria.core.hand.idempotency.redis_store`, `aria.core.hand.idempotency.store`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/hand/idempotency_store.py` (from-import,string-module-ref); `tests/unit/core/hand/idempotency/test_store_semantics.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-hand-idempotency-memory-store-py"></a>
### File `src/aria/core/hand/idempotency/memory_store.py`
- File Path: `src/aria/core/hand/idempotency/memory_store.py`
- Role Summary: Deterministic in-memory idempotency backend used by tests.
- Key Classes/Functions: classes=`MemoryIdempotencyBackend` | functions=`__init__`, `_copy`, `compare_and_set`, `get`, `set_if_absent`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: payload, key, record. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.hand.idempotency.store` | external=`__future__`, `asyncio`, `json`, `time`, `typing`
- Used By (Across Repo): `HAND_HARDENING_REPORT.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/hand/idempotency/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Context consistency-sensitive.

<a id="file-src-aria-core-hand-idempotency-redis-store-py"></a>
### File `src/aria/core/hand/idempotency/redis_store.py`
- File Path: `src/aria/core/hand/idempotency/redis_store.py`
- Role Summary: Redis-backed idempotency backend.
- Key Classes/Functions: classes=`RedisIdempotencyBackend` | functions=`compare_and_set`, `get`, `set_if_absent`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: key, record. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.adapters.redis.state_store`, `aria.core.hand.idempotency.store` | external=`__future__`, `typing`
- Used By (Across Repo): `HAND_HARDENING_REPORT.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/hand/idempotency/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state drift، lock conflict، mismatch after restart.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Coordination/storage-critical; race/consistency risk.

<a id="file-src-aria-core-hand-idempotency-store-py"></a>
### File `src/aria/core/hand/idempotency/store.py`
- File Path: `src/aria/core/hand/idempotency/store.py`
- Role Summary: Shared idempotency backend interfaces and primitives.
- Key Classes/Functions: classes=`IdempotencyBackend`, `IdempotencyRecord`, `IdempotencyState` | functions=`compare_and_set`, `get`, `set_if_absent` | dataclasses=`IdempotencyRecord` | enums=`IdempotencyState`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: key, record. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `dataclasses`, `enum`, `typing`
- Used By (Across Repo): `HAND_HARDENING_REPORT.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/hand/idempotency/__init__.py` (from-import,string-module-ref); `src/aria/core/hand/idempotency/memory_store.py` (from-import,string-module-ref); `src/aria/core/hand/idempotency/redis_store.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-hand-idempotency-store-py"></a>
### File `src/aria/core/hand/idempotency_store.py`
- File Path: `src/aria/core/hand/idempotency_store.py`
- Role Summary: Shared idempotency coordinator facade for Hand executor.
- Key Classes/Functions: classes=`IdempotencyReservation`, `SharedIdempotencyStore` | functions=`__init__`, `_read_result`, `complete`, `reserve` | dataclasses=`IdempotencyReservation`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: idempotency_key. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.hand.idempotency`, `aria.core.schemas.execution`, `aria.utils.logging` | external=`__future__`, `asyncio`, `dataclasses`, `datetime`, `typing`, `uuid`
- Used By (Across Repo): `BRAIN_REFACTOR_REPORT_V2.md` (string-path-ref); `HAND_HARDENING_REPORT.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/hand/executor.py` (from-import,string-module-ref); `tests/unit/core/hand/idempotency/test_store_semantics.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-hand-observation-sanitizer-py"></a>
### File `src/aria/core/hand/observation_sanitizer.py`
- File Path: `src/aria/core/hand/observation_sanitizer.py`
- Role Summary: Untrusted observation sanitizer for Hand boundary hardening.
- Key Classes/Functions: classes=`ObservationSanitization`, `ObservationSanitizer` | functions=`_extract_strings`, `sanitize` | dataclasses=`ObservationSanitization`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: value. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `dataclasses`, `typing`
- Used By (Across Repo): `HAND_HARDENING_REPORT.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/hand/executor.py` (from-import,string-module-ref); `tests/unit/core/hand/test_untrusted_content_guard.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-hand-telemetry-py"></a>
### File `src/aria/core/hand/telemetry.py`
- File Path: `src/aria/core/hand/telemetry.py`
- Role Summary: Structured telemetry helpers for Hand execution boundary.
- Key Classes/Functions: classes=`HandTelemetry` | functions=`emit_info`, `emit_security`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.schemas.execution`, `aria.models.events`, `aria.utils.events`, `aria.utils.logging` | external=`__future__`, `typing`
- Used By (Across Repo): `HAND_HARDENING_REPORT.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/hand/executor.py` (from-import,string-module-ref); `tests/unit/core/hand/test_telemetry.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-hand-uiref-resolver-py"></a>
### File `src/aria/core/hand/uiref_resolver.py`
- File Path: `src/aria/core/hand/uiref_resolver.py`
- Role Summary: UIRef resolver for ARIA Hand.
- Key Classes/Functions: classes=`ResolveResult`, `UIRefResolver` | functions=`__init__`, `_elapsed_ms`, `_emit_failure_event`, `_get_sorted_locators`, `_try_locator`, `_update_confidence`, `effective_confidence`, `get_uiref_resolver`, `resolve`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: confidence_decay_days, min_confidence, uiref, browser_page, timeout_ms, page, locator, success. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.eye.uiref`, `aria.core.memory`, `aria.models.events`, `aria.utils.events`, `aria.utils.logging` | external=`__future__`, `datetime`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-12-completion.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-12-completion.md` (string-module-ref,string-path-ref); `outputs/vendor_research_usage_report.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/adapters/browser/adapter.py` (from-import,string-module-ref); `src/aria/core/hand/__init__.py` (from-import,string-module-ref); `tests/unit/core/test_uiref_resolver.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-hand-windows-init-py"></a>
### File `src/aria/core/hand/windows/__init__.py`
- File Path: `src/aria/core/hand/windows/__init__.py`
- Role Summary: Windows interaction reliability helpers.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.hand.windows.action_executor`, `aria.core.hand.windows.reliability`, `aria.core.hand.windows.state_manager`, `aria.core.hand.windows.uiref_resolver`
- Used By (Across Repo): `Docs/Persian/phases/phase-31-brain-hand-contract.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/hand/executor.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-hand-windows-action-executor-py"></a>
### File `src/aria/core/hand/windows/action_executor.py`
- File Path: `src/aria/core/hand/windows/action_executor.py`
- Role Summary: Reliable Windows action execution helpers.
- Key Classes/Functions: classes=`WindowsActionExecutor` | functions=`__init__`, `_read_element_text`, `click`, `scroll`, `type_text`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: max_attempts, element, text, amount. | outputs=ExecutionResult-like outcomes with normalized errors.
- Dependencies: internal=`aria.observability.windows.signals` | external=`__future__`, `asyncio`, `typing`
- Used By (Across Repo): `HAND_HARDENING_REPORT.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/hand/windows/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: partial side-effect، retry غیرقطعی، silent failure.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Execution-critical; failure can cause partial side-effects.

<a id="file-src-aria-core-hand-windows-reliability-py"></a>
### File `src/aria/core/hand/windows/reliability.py`
- File Path: `src/aria/core/hand/windows/reliability.py`
- Role Summary: Windows reliability guard with trust and failure integration.
- Key Classes/Functions: classes=`WindowsReliabilityAmbiguityError`, `WindowsReliabilityGuard` | functions=`__init__`, `get_reliability_guard`, `initialize`, `reliable_action`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: message, action_name. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.hand.windows.state_manager`, `aria.core.hand.windows.uiref_resolver`, `aria.core.trust.envelope`, `aria.core.trust.integration`, `aria.failures`, `aria.utils.logging` | external=`__future__`, `contextlib`, `datetime`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-31-brain-hand-contract.md` (string-path-ref); `HAND_HARDENING_REPORT.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/hand/windows/__init__.py` (from-import,string-module-ref); `tests/unit/core/hand/windows/test_reliability_guard_params.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-hand-windows-state-manager-py"></a>
### File `src/aria/core/hand/windows/state_manager.py`
- File Path: `src/aria/core/hand/windows/state_manager.py`
- Role Summary: Window state management helpers for reliable desktop automation.
- Key Classes/Functions: classes=`WindowStateManager` | functions=`ensure_foreground`, `handle_known_dialog`, `wait_for_idle`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: window, timeout_ms, dialog_title. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.observability.windows.signals` | external=`__future__`, `asyncio`, `typing`
- Used By (Across Repo): `HAND_HARDENING_REPORT.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/hand/windows/__init__.py` (from-import,string-module-ref); `src/aria/core/hand/windows/reliability.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-hand-windows-uiref-resolver-py"></a>
### File `src/aria/core/hand/windows/uiref_resolver.py`
- File Path: `src/aria/core/hand/windows/uiref_resolver.py`
- Role Summary: Windows UIRef resolution with scoped ambiguity handling.
- Key Classes/Functions: classes=`ResolutionResult`, `ResolutionStrategy`, `UIRefResolver` | functions=`__init__`, `_base_confidence`, `_query_candidates`, `_safe_window_text`, `_scope_criteria`, `_strategy_criteria`, `_try_strategy`, `_update_confidence`, `_validate_element`, `initialize` | enums=`ResolutionStrategy`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: max_retries, retry_delay_ms, cache_ttl_seconds, uiref, strategy, criteria, scope, element. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.observability.windows.metrics`, `aria.observability.windows.signals`, `aria.utils.logging` | external=`__future__`, `asyncio`, `enum`, `pydantic`, `pywinauto`, `time`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-31-brain-hand-contract.md` (string-path-ref); `HAND_HARDENING_REPORT.md` (string-path-ref); `outputs/vendor_research_usage_report.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/hand/windows/__init__.py` (from-import,string-module-ref); `src/aria/core/hand/windows/reliability.py` (from-import,string-module-ref); `tests/unit/core/hand/windows/test_uiref_ambiguity.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-learning-init-py"></a>
### File `src/aria/core/learning/__init__.py`
- File Path: `src/aria/core/learning/__init__.py`
- Role Summary: ARIA Learning System.
- Key Classes/Functions: functions=`setup_learning`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.learning.engine`, `aria.core.learning.guardrails`, `aria.core.learning.policy_learner`, `aria.core.learning.skill_extractor`, `aria.core.learning.uiref_refiner`, `aria.models.events`, `aria.utils.logging` | external=`__future__`
- Used By (Across Repo): `Docs/English/phases/phase-07-learning.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-09-testing.md` (string-module-ref); `Docs/English/phases/phase-12-completion.md` (string-module-ref); `Docs/Persian/phases/phase-07-learning.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-09-testing.md` (string-module-ref); `Docs/Persian/phases/phase-12-completion.md` (string-module-ref); `Docs/Persian/phases/phase-21-failure-ownership.md` (string-module-ref); `Docs/Persian/phases/phase-22-knowledge-decay-forgetting.md` (string-module-ref); `Docs/Persian/phases/phase-35-e2e-prr.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); ... (+2 more)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-learning-engine-py"></a>
### File `src/aria/core/learning/engine.py`
- File Path: `src/aria/core/learning/engine.py`
- Role Summary: Learning engine for ARIA.
- Key Classes/Functions: classes=`LearningEngine` | functions=`__init__`, `_consume_loop`, `_handle_event`, `get_learning_engine`, `process_single_event`, `register_handler`, `start`, `stop`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: topics, consumer_group, event_type, handler, event. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.adapters.kafka.topics`, `aria.config`, `aria.events.bus`, `aria.models.events`, `aria.utils.logging` | external=`__future__`, `asyncio`, `collections`, `contextlib`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-07-learning.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-07-learning.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/learning/__init__.py` (from-import,string-module-ref); `tests/integration/test_learning.py` (import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-learning-guardrails-py"></a>
### File `src/aria/core/learning/guardrails.py`
- File Path: `src/aria/core/learning/guardrails.py`
- Role Summary: Learning Guardrails for ARIA.
- Key Classes/Functions: classes=`LearnedItem`, `LearningGuardrails`, `LearningSource`, `LearningState`, `_FailureAnalyzerLike`, `_ReplayEngineLike`, `_ReplayResultLike`, `_TeacherAnalyzerLike` | functions=`__init__`, `_collect_routing_record_ids`, `_get_learning_constraints`, `_initial_confidence_for_level`, `_is_learning_allowed`, `_record_learning_failure`, `_request_teacher_review`, `_required_validations_for`, `_review_for_promotion`, `_verify_with_replay` | enums=`LearningSource`, `LearningState`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: trace_id, task_description, error_message, error_type, stack_trace, context, component, item_type. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.trust`, `aria.core.trust.constraints`, `aria.failures`, `aria.replay`, `aria.replay.result`, `aria.routing`, `aria.teacher`, `aria.utils.logging` | external=`__future__`, `datetime`, `enum`, `pydantic`, `typing`, `uuid`
- Used By (Across Repo): `Docs/Persian/phases/phase-29-mcp-plugins-learning-guardrails.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/learning/__init__.py` (from-import,string-module-ref); `tests/unit/learning/test_guardrails.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-learning-lessons-py"></a>
### File `src/aria/core/learning/lessons.py`
- File Path: `src/aria/core/learning/lessons.py`
- Role Summary: Learning artifacts and verification helpers (Redis + Kafka + Qdrant).
- Key Classes/Functions: functions=`_count`, `_ensure_collection`, `_hash_vector`, `_load_redis_runtime_lessons`, `_search`, `_search_qdrant_run_summaries`, `_stable_lesson_id`, `_tokenize`, `_upsert`, `append_learning_event`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: text, payload. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.adapters.kafka.topics`, `aria.adapters.qdrant`, `aria.adapters.redis.state_store`, `aria.config`, `aria.models.events`, `aria.utils.events`, `aria.utils.logging` | external=`__future__`, `aiokafka`, `asyncio`, `hashlib`, `json`, `pathlib`, `qdrant_client`, `time`
- Used By (Across Repo): `Docs/Persian/phases/phase-07-learning.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/brain/nodes/executor.py` (from-import,string-module-ref); `src/aria/core/brain/nodes/planner.py` (from-import,string-module-ref); `src/aria/core/brain/playbooks/web_extraction.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-learning-policy-learner-py"></a>
### File `src/aria/core/learning/policy_learner.py`
- File Path: `src/aria/core/learning/policy_learner.py`
- Role Summary: Policy learning from human feedback.
- Key Classes/Functions: classes=`Policy`, `PolicyLearner` | functions=`__init__`, `_action_name`, `_check_condition`, `_extract_condition`, `_process_approval`, `_process_correction`, `_process_rejection`, `_save_policy`, `create_domain_block_policy`, `create_high_risk_policy` | dataclasses=`Policy`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: domain, capability, reason, blocked_domain, context, cond, semantic_memory, settings. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.config.learning`, `aria.core.memory`, `aria.models.events`, `aria.utils.logging` | external=`__future__`, `dataclasses`, `datetime`, `json`, `re`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-07-learning.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-14-artifacts.md` (string-path-ref); `Docs/Persian/phases/phase-07-learning.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-14-artifacts.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/learning/__init__.py` (from-import,string-module-ref); `tests/integration/test_learning.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-learning-skill-extractor-py"></a>
### File `src/aria/core/learning/skill_extractor.py`
- File Path: `src/aria/core/learning/skill_extractor.py`
- Role Summary: Skill extraction from execution traces.
- Key Classes/Functions: classes=`ErrorHandler`, `Skill`, `SkillExtractor` | functions=`__init__`, `_analyze_trace`, `_build_trace_summary`, `_collect_capability_instances`, `_compute_trace_signature`, `_detect_parameters`, `_emit_event`, `_ensure_action`, `_extract_from_similar_traces`, `_extract_from_trace` | dataclasses=`ErrorHandler`, `Skill`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: error_pattern, action, max_retries, fallback_skill_id, message, error, semantic_memory, llm_client. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.config.learning`, `aria.core.llm`, `aria.core.memory`, `aria.models.events`, `aria.utils.events`, `aria.utils.logging` | external=`__future__`, `dataclasses`, `datetime`, `hashlib`, `json`, `pathlib`, `re`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-07-learning.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-11-vendor-integrations.md` (string-path-ref); `Docs/English/phases/phase-12-completion.md` (string-path-ref); `Docs/English/phases/phase-14-artifacts.md` (string-path-ref); `Docs/Persian/phases/phase-07-learning.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-11-vendor-integrations.md` (string-path-ref); `Docs/Persian/phases/phase-12-completion.md` (string-path-ref); `Docs/Persian/phases/phase-14-artifacts.md` (string-path-ref); `outputs/vendor_research_usage_report.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); ... (+3 more)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-learning-trace-store-py"></a>
### File `src/aria/core/learning/trace_store.py`
- File Path: `src/aria/core/learning/trace_store.py`
- Role Summary: Persistent Trace Storage for SkillExtractor.
- Key Classes/Functions: classes=`TraceStore` | functions=`__init__`, `_get_redis`, `_init_redis`, `cleanup_old`, `clear_signature`, `get_traces`, `store_trace`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: ttl_days, signature, trace. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.adapters.redis.state_store`, `aria.utils.logging` | external=`__future__`, `datetime`, `json`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-learning-uiref-refiner-py"></a>
### File `src/aria/core/learning/uiref_refiner.py`
- File Path: `src/aria/core/learning/uiref_refiner.py`
- Role Summary: UIRef refinement based on execution outcomes.
- Key Classes/Functions: classes=`UIRefRefiner` | functions=`__init__`, `_learn_new_locator`, `_update_confidence`, `cleanup_low_confidence`, `on_execution_result`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: semantic_memory, settings, event, uiref_id, locator_type, element_info, threshold. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.config.learning`, `aria.core.eye.uiref`, `aria.core.memory`, `aria.models.events`, `aria.utils.logging` | external=`__future__`, `datetime`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-07-learning.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-07-learning.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/learning/__init__.py` (from-import,string-module-ref); `tests/integration/test_learning.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-llm-init-py"></a>
### File `src/aria/core/llm/__init__.py`
- File Path: `src/aria/core/llm/__init__.py`
- Role Summary: LLM client exports and factory.
- Key Classes/Functions: functions=`close_llm_client`, `get_llm_client`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.core.llm.base`, `aria.core.llm.cache`, `aria.core.llm.ollama`, `aria.core.llm.openai`, `aria.core.llm.router`, `aria.core.llm.speculative`, `aria.utils.logging` | external=`__future__`, `inspect`
- Used By (Across Repo): `BRAIN_REFACTOR_REPORT.md` (string-path-ref); `Docs/English/phases/phase-03-brain.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-04-eye.md` (string-module-ref); `Docs/English/phases/phase-05-hand.md` (string-module-ref); `Docs/English/phases/phase-06-job-apply.md` (string-module-ref); `Docs/English/phases/phase-07-learning.md` (string-module-ref); `Docs/English/phases/phase-11-vendor-integrations.md` (string-module-ref); `Docs/English/phases/phase-13-observability.md` (string-module-ref); `Docs/English/phases/phase-18-matching.md` (string-module-ref); `Docs/English/phases/phase-24-e2e-testing.md` (string-module-ref); ... (+31 more)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: Model decision-sensitive path.

<a id="file-src-aria-core-llm-adaptive-selector-py"></a>
### File `src/aria/core/llm/adaptive_selector.py`
- File Path: `src/aria/core/llm/adaptive_selector.py`
- Role Summary: Adaptive model selection based on quality/latency feedback.
- Key Classes/Functions: classes=`AdaptiveModelSelector`, `CandidateStats` | functions=`__init__`, `_keyed_stats`, `_load`, `_save`, `avg_latency_ms`, `avg_quality`, `enabled`, `observe`, `select`, `success_rate` | dataclasses=`CandidateStats`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: model, task_key, lang_key. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.utils.logging` | external=`__future__`, `dataclasses`, `json`, `math`, `pathlib`, `random`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-37-adaptive-routing-and-continual-qlora.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/llm/router.py` (from-import,string-module-ref); `tests/unit/core/test_adaptive_selector.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: Model decision-sensitive path.

<a id="file-src-aria-core-llm-base-py"></a>
### File `src/aria/core/llm/base.py`
- File Path: `src/aria/core/llm/base.py`
- Role Summary: LLM client interfaces for ARIA.
- Key Classes/Functions: classes=`LLMClient`, `LLMResponse`, `Message`, `ModelRole` | functions=`aclose`, `embed`, `generate`, `generate_stream`, `generate_text` | enums=`ModelRole`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: messages, role, temperature, max_tokens, text, prompt. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `abc`, `collections`, `enum`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-03-brain.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-03-brain.md` (string-module-ref,string-path-ref); `scripts/e2e/run_windows_real_world_scenarios.py` (from-import,string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/adapters/browser/adapter.py` (from-import,string-module-ref); `src/aria/core/brain/nodes/reasoner.py` (from-import,string-module-ref); `src/aria/core/eye/vlm.py` (from-import,string-module-ref); `src/aria/core/llm/__init__.py` (from-import,string-module-ref); `src/aria/core/llm/ollama.py` (from-import,string-module-ref); `src/aria/core/llm/openai.py` (from-import,string-module-ref); ... (+21 more)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: Model decision-sensitive path.

<a id="file-src-aria-core-llm-cache-py"></a>
### File `src/aria/core/llm/cache.py`
- File Path: `src/aria/core/llm/cache.py`
- Role Summary: Support module for ARIA runtime behavior.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: No explicit imports detected (or dynamic/runtime imports only).
- Used By (Across Repo): `Docs/Persian/phases/phase-31-brain-hand-contract.md` (string-path-ref); `outputs/arch_hardening/latency_audit.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/llm/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: Model decision-sensitive path.
- Parse Notes: `syntax_error: invalid non-printable character U+FEFF line=1`

<a id="file-src-aria-core-llm-ollama-py"></a>
### File `src/aria/core/llm/ollama.py`
- File Path: `src/aria/core/llm/ollama.py`
- Role Summary: Ollama LLM client implementation.
- Key Classes/Functions: classes=`OllamaClient`, `OllamaConfigError`, `OllamaError`, `OllamaResponseError`, `OllamaTransientError` | functions=`__init__`, `_breaker_name`, `_chat_http`, `_dedupe_models`, `_generate_for_model`, `_get_fallback_models`, `_get_model`, `_http_fallback_allowed`, `_is_retryable_exception`, `_normalize_chat_response`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: base_url, exc, response, role, temperature, max_tokens, model_override, fallback_models. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.core.llm.base`, `aria.core.memory`, `aria.core.resilience.circuit_breaker`, `aria.utils.logging` | external=`__future__`, `asyncio`, `collections`, `httpx`, `json`, `ollama`, `os`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-03-brain.md` (string-path-ref); `Docs/Persian/QA/report/fix-log.md` (string-path-ref); `Docs/Persian/QA/report/phase-05-e2e/digikala-real-e2e-run-fix-5.txt` (string-module-ref); `Docs/Persian/QA/report/phase-05-e2e/fixes.md` (string-path-ref); `Docs/Persian/phases/phase-03-brain.md` (string-path-ref); `outputs/codeonly_repair_summary.md` (string-path-ref); `outputs/ollama_chatresponse_compat_fix.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/llm/__init__.py` (from-import,string-module-ref); `tests/unit/test_llm_client.py` (from-import,string-module-ref); ... (+2 more)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: Model decision-sensitive path.

<a id="file-src-aria-core-llm-openai-py"></a>
### File `src/aria/core/llm/openai.py`
- File Path: `src/aria/core/llm/openai.py`
- Role Summary: OpenAI LLM client implementation.
- Key Classes/Functions: classes=`OpenAIClient` | functions=`__init__`, `_build_message_payload`, `_get_model`, `aclose`, `embed`, `generate`, `generate_stream`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: role, msg, messages, temperature, max_tokens, text. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.core.llm.base`, `aria.utils.logging` | external=`__future__`, `asyncio`, `collections`, `openai`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-03-brain.md` (string-path-ref); `Docs/Persian/phases/phase-03-brain.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/llm/__init__.py` (from-import,string-module-ref); `tests/unit/test_llm_client.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: Model decision-sensitive path.

<a id="file-src-aria-core-llm-response-cache-py"></a>
### File `src/aria/core/llm/response_cache.py`
- File Path: `src/aria/core/llm/response_cache.py`
- Role Summary: Scoped response cache for repeated LLM requests.
- Key Classes/Functions: functions=`_cache_key`, `_normalize_messages`, `generate_with_scoped_cache`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: messages. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.adapters.redis.state_store`, `aria.core.llm.base`, `aria.utils.logging` | external=`__future__`, `hashlib`, `json`, `typing`
- Used By (Across Repo): `BRAIN_REFACTOR_REPORT.md` (string-path-ref); `outputs/arch_hardening/changes_summary.md` (string-path-ref); `outputs/arch_hardening/latency_audit.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/brain/nodes/planner.py` (from-import,string-module-ref); `src/aria/core/brain/nodes/reasoner.py` (from-import,string-module-ref); `tests/unit/core/brain/test_latency_guardrails.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: Model decision-sensitive path.

<a id="file-src-aria-core-llm-router-py"></a>
### File `src/aria/core/llm/router.py`
- File Path: `src/aria/core/llm/router.py`
- Role Summary: Task and language-aware LLM routing helpers.
- Key Classes/Functions: classes=`ComplexityClassifier`, `LLMRouter`, `Language`, `ModelTier`, `ReliabilityMode`, `RoutingDecision`, `TaskComplexity`, `TaskType` | functions=`__init__`, `_build_candidate_models`, `_build_selector`, `_load_config_overrides`, `_load_llm_model_overrides`, `_resolve_fallbacks`, `_resolve_model`, `_select_role`, `classify_complexity`, `detect_language` | enums=`Language`, `ModelTier`, `ReliabilityMode`, `TaskComplexity`, `TaskType`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: task, task_type, context, allow_cloud, reliability_mode, language, tier, role. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.core.llm.adaptive_selector`, `aria.core.llm.base`, `aria.utils.logging` | external=`__future__`, `enum`, `pathlib`, `pydantic`, `re`, `typing`, `yaml`
- Used By (Across Repo): `BRAIN_REFACTOR_REPORT.md` (string-path-ref); `Docs/Persian/phases/phase-31-brain-hand-contract.md` (string-path-ref); `Docs/Persian/phases/phase-36-hybrid-llm-runtime-model-selection.md` (string-path-ref); `Docs/Persian/phases/phase-37-adaptive-routing-and-continual-qlora.md` (string-path-ref); `scripts/llm/apply_benchmark_feedback.py` (from-import,string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/llm/__init__.py` (from-import,string-module-ref); `tests/integration/test_brain_hardening_mini_loop.py` (from-import,string-module-ref); `tests/unit/core/brain/test_injection_safety.py` (from-import,string-module-ref); `tests/unit/core/test_adaptive_selector.py` (from-import,string-module-ref); ... (+2 more)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: Model decision-sensitive path.

<a id="file-src-aria-core-llm-speculative-py"></a>
### File `src/aria/core/llm/speculative.py`
- File Path: `src/aria/core/llm/speculative.py`
- Role Summary: Support module for ARIA runtime behavior.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: No explicit imports detected (or dynamic/runtime imports only).
- Used By (Across Repo): `Docs/Persian/phases/phase-31-brain-hand-contract.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/llm/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: Model decision-sensitive path.
- Parse Notes: `syntax_error: invalid non-printable character U+FEFF line=1`

<a id="file-src-aria-core-llm-warmup-py"></a>
### File `src/aria/core/llm/warmup.py`
- File Path: `src/aria/core/llm/warmup.py`
- Role Summary: LLM Model Warmup Service - Preload ALL models to eliminate cold start.
- Key Classes/Functions: functions=`check_model_loaded`, `ensure_model_loaded`, `warmup_all_models`, `warmup_embedding_model`, `warmup_model`, `warmup_stt_model`, `warmup_sync`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: model, timeout, ollama_models. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.memory`, `aria.core.voice.stt`, `aria.utils.logging` | external=`__future__`, `asyncio`, `httpx`, `sys`, `time`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: Model decision-sensitive path.; Executable module with __main__ guard.

<a id="file-src-aria-core-matching-init-py"></a>
### File `src/aria/core/matching/__init__.py`
- File Path: `src/aria/core/matching/__init__.py`
- Role Summary: Matching package exports.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.matching.calibration`, `aria.core.matching.cover_letter`, `aria.core.matching.hard_filters`, `aria.core.matching.job_ranker`, `aria.core.matching.llm_justification`, `aria.core.matching.matcher`, `aria.core.matching.overlap_scoring`, `aria.core.matching.schema`
- Used By (Across Repo): `Docs/English/phases/phase-18-matching.md` (string-path-ref); `Docs/English/phases/phase-24-e2e-testing.md` (string-module-ref); `Docs/Persian/phases/phase-28-matching.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/adapters/ml/adapter.py` (from-import,string-module-ref); `src/aria/api/routes/jobs.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-matching-calibration-py"></a>
### File `src/aria/core/matching/calibration.py`
- File Path: `src/aria/core/matching/calibration.py`
- Role Summary: Calibration utilities for matching thresholds.
- Key Classes/Functions: classes=`CalibrationReport` | functions=`_normalize_naive_utc`, `_utcnow_naive`, `calibrate_thresholds` | dataclasses=`CalibrationReport`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: value. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.core.outcomes.analyzer`, `aria.core.outcomes.tracker`, `aria.utils.logging` | external=`__future__`, `dataclasses`, `datetime`
- Used By (Across Repo): `Docs/English/phases/phase-18-matching.md` (string-path-ref); `Docs/Persian/phases/phase-28-matching.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/matching/__init__.py` (from-import,string-module-ref); `tests/unit/matching/test_calibration.py` (from-import,import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-matching-cover-letter-py"></a>
### File `src/aria/core/matching/cover_letter.py`
- File Path: `src/aria/core/matching/cover_letter.py`
- Role Summary: Cover letter generator for ARIA.
- Key Classes/Functions: classes=`CoverLetterGenerator` | functions=`__init__`, `generate`, `generate_cover_letter`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: profile, jd, evidence, language. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.llm`, `aria.core.matching.schema`, `aria.core.user_context.schema`, `aria.utils.logging` | external=`__future__`
- Used By (Across Repo): `Docs/English/phases/phase-18-matching.md` (string-path-ref); `Docs/Persian/phases/phase-28-matching.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/matching/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-matching-hard-filters-py"></a>
### File `src/aria/core/matching/hard_filters.py`
- File Path: `src/aria/core/matching/hard_filters.py`
- Role Summary: Hard filters for ARIA matching.
- Key Classes/Functions: classes=`HardFilterChecker` | functions=`__init__`, `_maybe_run`, `check_all`, `check_exclude_keywords`, `check_hard_filters`, `check_location`, `check_must_have_skills`, `check_seniority`, `check_visa`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: profile, jd, enabled, func, name. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.core.matching.schema`, `aria.core.user_context.schema` | external=`__future__`
- Used By (Across Repo): `Docs/English/phases/phase-18-matching.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-23-component-tests.md` (string-module-ref); `Docs/Persian/phases/phase-28-matching.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/matching/__init__.py` (from-import,string-module-ref); `src/aria/core/matching/matcher.py` (from-import,string-module-ref); `tests/unit/matching/test_hard_filters.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-matching-job-ranker-py"></a>
### File `src/aria/core/matching/job_ranker.py`
- File Path: `src/aria/core/matching/job_ranker.py`
- Role Summary: Job ranking utilities.
- Key Classes/Functions: classes=`JobRanker`, `RankedJob` | functions=`__init__`, `rank`, `rank_jobs` | dataclasses=`RankedJob`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: profile, jobs. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.matching.matcher`, `aria.core.matching.schema`, `aria.core.user_context.schema` | external=`__future__`, `dataclasses`
- Used By (Across Repo): `Docs/English/phases/phase-18-matching.md` (string-path-ref); `Docs/Persian/phases/phase-28-matching.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/matching/__init__.py` (from-import,string-module-ref); `tests/unit/matching/test_job_ranker.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-matching-llm-justification-py"></a>
### File `src/aria/core/matching/llm_justification.py`
- File Path: `src/aria/core/matching/llm_justification.py`
- Role Summary: LLM justification layer for matching.
- Key Classes/Functions: classes=`LLMJustifier` | functions=`__init__`, `get_llm_justification`, `justify`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: profile, jd, scores. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.llm`, `aria.core.matching.schema`, `aria.core.user_context.schema`, `aria.utils.logging` | external=`__future__`, `json`
- Used By (Across Repo): `Docs/English/phases/phase-18-matching.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-28-matching.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/matching/__init__.py` (from-import,string-module-ref); `src/aria/core/matching/matcher.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: Model decision-sensitive path.

<a id="file-src-aria-core-matching-matcher-py"></a>
### File `src/aria/core/matching/matcher.py`
- File Path: `src/aria/core/matching/matcher.py`
- Role Summary: Main matcher for ARIA.
- Key Classes/Functions: classes=`JobMatcher` | functions=`__init__`, `_store_evidence`, `_to_result`, `match`, `match_job`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: profile, jd, use_llm, evidence, red_flags. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.core.artifacts`, `aria.core.matching.hard_filters`, `aria.core.matching.llm_justification`, `aria.core.matching.overlap_scoring`, `aria.core.matching.schema`, `aria.core.user_context.schema`, `aria.utils.logging` | external=`__future__`, `time`, `uuid`
- Used By (Across Repo): `Docs/English/phases/phase-18-matching.md` (string-path-ref); `Docs/Persian/phases/phase-28-matching.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/matching/__init__.py` (from-import,string-module-ref); `src/aria/core/matching/job_ranker.py` (from-import,string-module-ref); `tests/integration/test_full_matching.py` (from-import,string-module-ref); `tests/unit/matching/test_matcher.py` (import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-matching-overlap-scoring-py"></a>
### File `src/aria/core/matching/overlap_scoring.py`
- File Path: `src/aria/core/matching/overlap_scoring.py`
- Role Summary: Overlap scoring for ARIA matching.
- Key Classes/Functions: classes=`OverlapScorer` | functions=`__init__`, `_best_field`, `_candidate_domains`, `_domain_score`, `_education_score`, `_experience_score`, `_highest_education_level`, `_normalize_skills`, `_semantic_match`, `_skills_score`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: skills, education, profile, jd, job_skills, candidate_skills. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.core.matching.schema`, `aria.core.memory.embedder`, `aria.core.user_context.schema`, `aria.utils.logging` | external=`__future__`
- Used By (Across Repo): `Docs/English/phases/phase-18-matching.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-28-matching.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/matching/__init__.py` (from-import,string-module-ref); `src/aria/core/matching/matcher.py` (from-import,string-module-ref); `tests/unit/matching/test_matcher.py` (from-import,string-module-ref); `tests/unit/matching/test_overlap_scoring.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-matching-schema-py"></a>
### File `src/aria/core/matching/schema.py`
- File Path: `src/aria/core/matching/schema.py`
- Role Summary: Matching schemas for ARIA.
- Key Classes/Functions: classes=`DomainEvidence`, `EducationEvidence`, `ExperienceEvidence`, `HardFilterResult`, `HardFiltersResult`, `JDExtraction`, `LLMJustification`, `MatchDecision` | functions=`_utcnow_naive`, `get_decision_for_score`, `get_failure_reasons`, `get_label_for_score` | enums=`MatchDecision`, `MatchLabel`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: score, hard_filters_passed, min_score, auto_apply_score, review_min, review_max. | outputs=Typed schemas/models used for validation and contracts.
- Dependencies: external=`__future__`, `datetime`, `enum`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-18-matching.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-23-component-tests.md` (string-module-ref); `Docs/English/phases/phase-24-e2e-testing.md` (string-module-ref); `Docs/Persian/phases/phase-28-matching.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/matching/__init__.py` (from-import,string-module-ref); `src/aria/core/matching/cover_letter.py` (from-import,string-module-ref); `src/aria/core/matching/hard_filters.py` (from-import,string-module-ref); `src/aria/core/matching/job_ranker.py` (from-import,string-module-ref); `src/aria/core/matching/llm_justification.py` (from-import,string-module-ref); ... (+7 more)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-mcp-init-py"></a>
### File `src/aria/core/mcp/__init__.py`
- File Path: `src/aria/core/mcp/__init__.py`
- Role Summary: MCP client package for ARIA.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.mcp.client`
- Used By (Across Repo): `Docs/English/phases/phase-19-mcp-plugins-safeguards.md` (string-path-ref); `Docs/Persian/phases/phase-29-mcp-plugins-learning-guardrails.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/plugins/cursor/plugin.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-mcp-client-py"></a>
### File `src/aria/core/mcp/client.py`
- File Path: `src/aria/core/mcp/client.py`
- Role Summary: ARIA MCP Client for dynamic tool discovery and invocation.
- Key Classes/Functions: classes=`ARIAMCPClient`, `MCPToolError`, `_MCPRuntime` | functions=`__init__`, `_apply_resolved_endpoint`, `_bounded_timeout`, `_classify_connect_error`, `_classify_tool_error`, `_clear_health_error`, `_collect_redacted_flags`, `_create_http_runtime`, `_create_runtime`, `_create_stdio_runtime` | dataclasses=`_MCPRuntime`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: command, url, session, server_name, endpoint, tool_name, arguments, resolved. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.core.mcp.endpoint`, `aria.routing`, `aria.utils.logging` | external=`__future__`, `asyncio`, `contextlib`, `dataclasses`, `datetime`, `importlib`, `inspect`, `json`
- Used By (Across Repo): `Docs/English/phases/phase-19-mcp-plugins-safeguards.md` (string-path-ref); `Docs/Persian/QA/report/master-execution-context.md` (string-path-ref); `Docs/Persian/QA/report/phase-01-context-understanding.md` (string-path-ref); `Docs/Persian/phases/phase-29-mcp-plugins-learning-guardrails.md` (string-path-ref); `outputs/mcp_browser_timeout_fix_summary.md` (string-path-ref); `outputs/report.md` (string-path-ref); `outputs/ws_mcp_stability_summary.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/adapters/cursor/adapter.py` (from-import,string-module-ref); `src/aria/api/routes/mcp.py` (from-import,string-module-ref); ... (+9 more)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-mcp-endpoint-py"></a>
### File `src/aria/core/mcp/endpoint.py`
- File Path: `src/aria/core/mcp/endpoint.py`
- Role Summary: MCP endpoint resolution and fallback discovery.
- Key Classes/Functions: classes=`MCPResolveError`, `MCPResolvedEndpoint` | functions=`__init__`, `_build_explicit_command`, `_discover_default_stdio_command`, `_join_command`, `_project_root`, `_resolve_script_path`, `_resolve_stdio_command`, `resolve_mcp_endpoint` | dataclasses=`MCPResolvedEndpoint`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: script, command. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config` | external=`__future__`, `dataclasses`, `os`, `pathlib`, `shlex`, `typing`
- Used By (Across Repo): `outputs/vendor_research_usage_report.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/routes/mcp.py` (from-import,string-module-ref); `src/aria/api/routes/metrics.py` (from-import,string-module-ref); `src/aria/core/mcp/client.py` (from-import,string-module-ref); `tests/unit/mcp/test_endpoint_resolution.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-memory-init-py"></a>
### File `src/aria/core/memory/__init__.py`
- File Path: `src/aria/core/memory/__init__.py`
- Role Summary: Memory component for storing and retrieving context.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.memory.embedder`, `aria.core.memory.episodic`, `aria.core.memory.manager`, `aria.core.memory.semantic`, `aria.core.memory.working`
- Used By (Across Repo): `Docs/English/phases/phase-02-memory.md` (string-path-ref); `Docs/English/phases/phase-03-brain.md` (string-module-ref); `Docs/English/phases/phase-04-eye.md` (string-module-ref); `Docs/English/phases/phase-06-job-apply.md` (string-module-ref); `Docs/English/phases/phase-07-learning.md` (string-module-ref); `Docs/English/phases/phase-09-testing.md` (string-module-ref); `Docs/English/phases/phase-10-safety.md` (string-module-ref); `Docs/English/phases/phase-12-completion.md` (string-module-ref); `Docs/English/phases/phase-14-artifacts.md` (string-module-ref); `Docs/English/phases/phase-17-user-context.md` (string-module-ref); ... (+25 more)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: Context consistency-sensitive.

<a id="file-src-aria-core-memory-consolidation-py"></a>
### File `src/aria/core/memory/consolidation.py`
- File Path: `src/aria/core/memory/consolidation.py`
- Role Summary: Memory Consolidation Worker for ARIA.
- Key Classes/Functions: classes=`ConsolidationWorker` | functions=`__init__`, `_consolidate`, `_detect_skill_patterns`, `_promote_working_to_episodic`, `_run_loop`, `get_consolidation_worker`, `start`, `stop`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: memory_manager, check_interval. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.learning.skill_extractor`, `aria.core.memory.manager`, `aria.utils.logging` | external=`__future__`, `asyncio`, `datetime`, `typing`
- Used By (Across Repo): `BRAIN_REFACTOR_REPORT.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: Context consistency-sensitive.

<a id="file-src-aria-core-memory-context-assembler-py"></a>
### File `src/aria/core/memory/context_assembler.py`
- File Path: `src/aria/core/memory/context_assembler.py`
- Role Summary: Deterministic context budgeting and pruning helpers.
- Key Classes/Functions: classes=`ContextAssembler`, `ContextBudget` | functions=`__init__`, `_enforce_total_budget`, `_estimate_chars`, `_join_lines`, `_trim_items`, `_trim_text`, `assemble` | dataclasses=`ContextBudget`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: budget, text, limit, items, budget_chars, context, lines, payload. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `dataclasses`, `json`, `typing`
- Used By (Across Repo): `outputs/arch_hardening/changes_summary.md` (string-path-ref); `outputs/arch_hardening/memory_audit.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/memory/manager.py` (from-import,string-module-ref); `tests/unit/core/test_memory_guardrails.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: Context consistency-sensitive.

<a id="file-src-aria-core-memory-embedder-py"></a>
### File `src/aria/core/memory/embedder.py`
- File Path: `src/aria/core/memory/embedder.py`
- Role Summary: Persian embedding utilities for ARIA memory.
- Key Classes/Functions: classes=`PersianEmbedder` | functions=`__init__`, `embed`, `embed_single`, `find_most_similar`, `get_embedder`, `load`, `similarity`, `unload`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: model_name, fallback_model, dimensions, texts, text, text1, text2, query. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.utils.logging` | external=`__future__`, `functools`, `hashlib`, `numpy`, `sentence_transformers`, `torch`, `typing`
- Used By (Across Repo): `CODEX_MASTER_PROMPT.md` (string-path-ref); `Docs/English/phases/phase-02-memory.md` (string-path-ref); `Docs/Persian/phases/phase-02-memory.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/matching/overlap_scoring.py` (from-import,string-module-ref); `src/aria/core/memory/__init__.py` (from-import,string-module-ref); `tests/unit/test_embedder.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: Context consistency-sensitive.

<a id="file-src-aria-core-memory-episodic-py"></a>
### File `src/aria/core/memory/episodic.py`
- File Path: `src/aria/core/memory/episodic.py`
- Role Summary: Episodic memory implementation using Mem0.
- Key Classes/Functions: classes=`EpisodicMemory` | functions=`__init__`, `_build_mem0_config`, `_get_mem0`, `add_experience`, `get_all`, `get_failure_patterns`, `get_success_patterns`, `recall_for_goal`, `recall_similar`, `update_experience`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: user_id, mem0_client, experience, metadata, query, limit, filters, goal. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.memory.mem0_config`, `aria.utils.logging` | external=`__future__`, `asyncio`, `datetime`, `json`, `mem0`, `typing`
- Used By (Across Repo): `BRAIN_REFACTOR_REPORT.md` (string-path-ref); `Docs/English/phases/phase-02-memory.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-02-memory.md` (string-module-ref,string-path-ref); `outputs/arch_hardening/memory_audit.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/memory/__init__.py` (from-import,string-module-ref); `src/aria/core/memory/manager.py` (from-import,string-module-ref); `tests/unit/test_episodic_memory.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: Context consistency-sensitive.

<a id="file-src-aria-core-memory-manager-py"></a>
### File `src/aria/core/memory/manager.py`
- File Path: `src/aria/core/memory/manager.py`
- Role Summary: Unified memory manager for ARIA.
- Key Classes/Functions: classes=`MemoryManager` | functions=`__init__`, `_compress_text`, `_critical_constraints`, `_normalize_retrieval_payloads`, `build_context`, `clear_run_memory`, `create_memory_manager`, `end_session`, `get_skill_for_action`, `learn_skill`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: items, session_id, user_id, goal, domain, max_tokens, content, source. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.core.memory.context_assembler`, `aria.core.memory.episodic`, `aria.core.memory.scope`, `aria.core.memory.semantic`, `aria.core.memory.working`, `aria.models.events`, `aria.utils.events` | external=`__future__`, `json`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-02-memory.md` (string-path-ref); `Docs/Persian/phases/phase-02-memory.md` (string-path-ref); `outputs/arch_hardening/memory_audit.md` (string-path-ref); `outputs/respond_only_lifecycle_fix_summary.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/memory/__init__.py` (from-import,string-module-ref); `src/aria/core/memory/consolidation.py` (from-import,string-module-ref); `tests/integration/test_memory_manager.py` (from-import,string-module-ref); `tests/unit/core/test_memory_guardrails.py` (from-import,string-module-ref); `tests/unit/core/test_stability_bugfixes.py` (from-import,string-module-ref); ... (+1 more)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: Context consistency-sensitive.

<a id="file-src-aria-core-memory-mem0-config-py"></a>
### File `src/aria/core/memory/mem0_config.py`
- File Path: `src/aria/core/memory/mem0_config.py`
- Role Summary: Helpers for building Mem0 runtime configuration from ARIA settings.
- Key Classes/Functions: functions=`_build_embedder_settings`, `_normalize_embedder_provider`, `build_mem0_runtime_config`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: provider. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.utils.logging` | external=`__future__`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/memory/episodic.py` (from-import,string-module-ref); `src/aria/core/memory/semantic.py` (from-import,string-module-ref); `tests/unit/test_mem0_config.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: Context consistency-sensitive.

<a id="file-src-aria-core-memory-scope-py"></a>
### File `src/aria/core/memory/scope.py`
- File Path: `src/aria/core/memory/scope.py`
- Role Summary: Scoped memory keys for tenant/user/run isolation.
- Key Classes/Functions: classes=`MemoryScope` | functions=`_sanitize`, `create`, `metadata`, `scoped_session_id`, `scoped_user_id` | dataclasses=`MemoryScope`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: value, namespace. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `dataclasses`
- Used By (Across Repo): `outputs/arch_hardening/changes_summary.md` (string-path-ref); `outputs/arch_hardening/memory_audit.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/memory/manager.py` (from-import,string-module-ref); `tests/unit/core/test_memory_guardrails.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: Context consistency-sensitive.

<a id="file-src-aria-core-memory-semantic-py"></a>
### File `src/aria/core/memory/semantic.py`
- File Path: `src/aria/core/memory/semantic.py`
- Role Summary: Semantic memory implementation using Mem0 and artifact storage.
- Key Classes/Functions: classes=`Handler`, `SemanticMemory`, `_ArtifactWatcher` | functions=`__init__`, `_artifact_path`, `_build_mem0_config`, `_default_artifacts_dir`, `_get_mem0`, `_invalidate_cache`, `_project_root`, `_refresh_cache_if_needed`, `_sanitize_scope_id`, `_update_cache`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: root, on_change, artifacts_dir, mem0_client, value, category, item_id, data. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.core.memory.mem0_config`, `aria.utils.logging` | external=`__future__`, `asyncio`, `collections`, `json`, `mem0`, `os`, `pathlib`, `threading`
- Used By (Across Repo): `Docs/English/phases/phase-02-memory.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-02-memory.md` (string-module-ref,string-path-ref); `outputs/arch_hardening/memory_audit.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/cli/commands/memory.py` (from-import,string-module-ref); `src/aria/core/memory/__init__.py` (from-import,string-module-ref); `src/aria/core/memory/manager.py` (from-import,string-module-ref); `tests/unit/test_semantic_memory.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: Context consistency-sensitive.

<a id="file-src-aria-core-memory-working-py"></a>
### File `src/aria/core/memory/working.py`
- File Path: `src/aria/core/memory/working.py`
- Role Summary: Working memory implementation backed by Redis.
- Key Classes/Functions: classes=`LLMClient`, `MemoryItem`, `MemoryStore`, `WorkingMemory` | functions=`__init__`, `_get_store`, `_json_safe`, `add`, `clear`, `clear_memory`, `from_dict`, `generate`, `get_by_source`, `get_context_window` | dataclasses=`MemoryItem`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: value, prompt, session_id, item, max_items, limit, data, content. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.adapters.redis`, `aria.utils.logging` | external=`__future__`, `dataclasses`, `datetime`, `json`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-02-memory.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-02-memory.md` (string-module-ref,string-path-ref); `outputs/arch_hardening/memory_audit.md` (string-path-ref); `outputs/respond_only_lifecycle_fix_summary.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/memory/__init__.py` (from-import,string-module-ref); `src/aria/core/memory/manager.py` (from-import,string-module-ref); `tests/integration/test_memory_manager.py` (from-import,import,string-module-ref); `tests/unit/core/test_memory_guardrails.py` (from-import,string-module-ref); `tests/unit/test_memory_advanced.py` (from-import,string-module-ref); ... (+1 more)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: Context consistency-sensitive.

<a id="file-src-aria-core-onboarding-init-py"></a>
### File `src/aria/core/onboarding/__init__.py`
- File Path: `src/aria/core/onboarding/__init__.py`
- Role Summary: Onboarding module.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.onboarding.manager`, `aria.core.onboarding.steps`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-onboarding-manager-py"></a>
### File `src/aria/core/onboarding/manager.py`
- File Path: `src/aria/core/onboarding/manager.py`
- Role Summary: Onboarding state manager.
- Key Classes/Functions: classes=`OnboardingManager`, `OnboardingState` | functions=`__init__`, `complete_step`, `get_current_step`, `get_onboarding_manager`, `get_or_create`, `is_first_run`, `reset`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: user_id, step_id, skipped. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.onboarding.steps`, `aria.utils.logging` | external=`__future__`, `datetime`, `pydantic`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/onboarding/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-onboarding-steps-py"></a>
### File `src/aria/core/onboarding/steps.py`
- File Path: `src/aria/core/onboarding/steps.py`
- Role Summary: Onboarding step definitions.
- Key Classes/Functions: classes=`OnboardingStep` | functions=`get_ordered_steps`, `get_step`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: step_id. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `pydantic`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/onboarding/__init__.py` (from-import,string-module-ref); `src/aria/core/onboarding/manager.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-outcomes-init-py"></a>
### File `src/aria/core/outcomes/__init__.py`
- File Path: `src/aria/core/outcomes/__init__.py`
- Role Summary: Outcome Tracking for ARIA - tracks job application results from apply to offer.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.outcomes.schema`
- Used By (Across Repo): `Docs/English/phases/phase-16-outcome-tracking.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-18-matching.md` (string-module-ref); `Docs/English/phases/phase-24-e2e-testing.md` (string-module-ref); `Docs/Persian/phases/phase-26-outcome-tracking.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-28-matching.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-outcomes-analyzer-py"></a>
### File `src/aria/core/outcomes/analyzer.py`
- File Path: `src/aria/core/outcomes/analyzer.py`
- Role Summary: Outcome Analyzer for ARIA.
- Key Classes/Functions: classes=`CalibrationRecommendation`, `FunnelMetrics`, `OutcomeAnalyzer`, `ScoreBucket` | functions=`__init__`, `acceptance_rate`, `analyze_feature_importance`, `analyze_funnel`, `analyze_score_effectiveness`, `compare_periods`, `get_analyzer`, `interview_rate`, `offer_rate`, `pct` | dataclasses=`CalibrationRecommendation`, `FunnelMetrics`, `ScoreBucket`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: tracker, start_date, end_date, buckets, target_interview_rate, min_samples, current_threshold, p1_start. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.outcomes.schema`, `aria.core.outcomes.tracker` | external=`__future__`, `dataclasses`, `datetime`, `logging`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-16-outcome-tracking.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-26-outcome-tracking.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/routes/outcomes.py` (from-import,string-module-ref); `src/aria/core/matching/calibration.py` (from-import,string-module-ref); `src/aria/core/outcomes/reports.py` (from-import,string-module-ref); `tests/unit/outcomes/test_analyzer.py` (from-import,string-module-ref); `tests/unit/outcomes/test_reports.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-outcomes-bi-analytics-py"></a>
### File `src/aria/core/outcomes/bi_analytics.py`
- File Path: `src/aria/core/outcomes/bi_analytics.py`
- Role Summary: Business Intelligence and Analytics for ARIA.
- Key Classes/Functions: classes=`BIAnalytics`, `FunnelMetrics`, `FunnelStage`, `Insight`, `InsightSeverity`, `MetricPeriod`, `ROIMetrics`, `TrendDirection` | functions=`__init__`, `_outcomes_in_range`, `_period_start`, `calculate_funnel`, `calculate_roi`, `detect_trends`, `generate_insights`, `get_bi_analytics`, `get_dashboard`, `get_platform_roi` | enums=`FunnelStage`, `InsightSeverity`, `MetricPeriod`, `TrendDirection`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: tracker, end, period, start. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config.settings`, `aria.core.outcomes.schema`, `aria.core.outcomes.tracker` | external=`__future__`, `collections`, `datetime`, `enum`, `logging`, `pydantic`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/routes/analytics.py` (from-import,string-module-ref); `tests/unit/outcomes/test_analytics.py` (from-import,import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-outcomes-email-parser-py"></a>
### File `src/aria/core/outcomes/email_parser.py`
- File Path: `src/aria/core/outcomes/email_parser.py`
- Role Summary: Email Parser for ARIA Outcome Tracking.
- Key Classes/Functions: classes=`EmailParser`, `IMAPEmailClient`, `ParsedEmail` | functions=`__init__`, `check_emails_for_outcomes`, `connect`, `disconnect`, `extract_company_from_email`, `fetch_unread`, `parse_email` | dataclasses=`ParsedEmail`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: subject, body, sender, server, port, email_addr, password, folder. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config.settings`, `aria.core.outcomes.schema`, `aria.core.outcomes.tracker` | external=`__future__`, `dataclasses`, `datetime`, `email`, `imapclient`, `logging`, `re`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-16-outcome-tracking.md` (string-path-ref); `Docs/Persian/phases/phase-26-outcome-tracking.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-outcomes-narratives-py"></a>
### File `src/aria/core/outcomes/narratives.py`
- File Path: `src/aria/core/outcomes/narratives.py`
- Role Summary: Value Narratives for ARIA.
- Key Classes/Functions: classes=`NarrativeGenerator`, `NarrativePeriod`, `NarrativeSection`, `ValueNarrative` | functions=`__init__`, `_one_liner`, `_utcnow_naive`, `_what_changed`, `_what_learned`, `_what_next`, `_what_was_done`, `generate_narrative`, `generate_session_narrative` | enums=`NarrativePeriod`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: tracker, session_start, learned_skills, taxonomy_tracker, period, period_start, period_end, suggestions. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.outcomes.taxonomy` | external=`__future__`, `datetime`, `enum`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-26-outcome-tracking.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-outcomes-prediction-py"></a>
### File `src/aria/core/outcomes/prediction.py`
- File Path: `src/aria/core/outcomes/prediction.py`
- Role Summary: Success Prediction Model for ARIA.
- Key Classes/Functions: classes=`CompetitionLevel`, `PredictionFeatures`, `PredictionResult`, `Recommendation`, `SuccessPredictionModel` | functions=`__init__`, `_calc_confidence`, `_explain`, `_recommend`, `_rule_based_predict`, `_top_factors`, `feature_names`, `get_success_predictor`, `interview_percent`, `load_model` | dataclasses=`PredictionResult` | enums=`CompetitionLevel`, `Recommendation`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: features_list, outcomes, features, path, new_outcomes, f, prob, conf. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `dataclasses`, `datetime`, `enum`, `joblib`, `logging`, `numpy`, `pathlib`
- Used By (Across Repo): `Docs/Persian/phases/phase-26-outcome-tracking.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `tests/unit/outcomes/test_prediction.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-outcomes-reports-py"></a>
### File `src/aria/core/outcomes/reports.py`
- File Path: `src/aria/core/outcomes/reports.py`
- Role Summary: Report Generator for ARIA Outcome Tracking.
- Key Classes/Functions: classes=`ReportGenerator` | functions=`__init__`, `_render_text`, `_utcnow_naive`, `generate_and_save_monthly`, `generate_and_save_weekly`, `generate_monthly_report`, `generate_weekly_report`, `save_report`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: analyzer, end_date, format, data, report_type, report, filename. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config.settings`, `aria.core.outcomes.analyzer` | external=`__future__`, `datetime`, `json`, `logging`, `pathlib`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-16-outcome-tracking.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-26-outcome-tracking.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/routes/outcomes.py` (from-import,string-module-ref); `tests/unit/outcomes/test_reports.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-outcomes-salary-py"></a>
### File `src/aria/core/outcomes/salary.py`
- File Path: `src/aria/core/outcomes/salary.py`
- Role Summary: Market Salary Data for ARIA.
- Key Classes/Functions: classes=`LocalSalaryProvider`, `MarketPosition`, `SalaryInsight`, `SalaryPeriod`, `SalaryQuery`, `SalaryRange`, `SalaryService`, `SalaryTrend` | functions=`__init__`, `_comparison_text`, `_create_default`, `_exp_mult`, `_find_role`, `_loc_mult`, `_position`, `_segment_percentile`, `_size_mult`, `evaluate_offer` | dataclasses=`SalaryInsight` | enums=`MarketPosition`, `SalaryPeriod`, `SalaryTrend`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: data_path, query, skills, base_role, role, years, curve, loc. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `dataclasses`, `datetime`, `enum`, `json`, `logging`, `pathlib`, `pydantic`
- Used By (Across Repo): `Docs/Persian/phases/phase-26-outcome-tracking.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `tests/unit/outcomes/test_salary.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-outcomes-schema-py"></a>
### File `src/aria/core/outcomes/schema.py`
- File Path: `src/aria/core/outcomes/schema.py`
- Role Summary: Application Outcome Schema for ARIA.
- Key Classes/Functions: classes=`ApplicationOutcome`, `FeedbackData`, `MatchingDataSnapshot`, `OutcomeStatus`, `StatusHistoryEntry`, `StatusSource`, `TimelineData` | functions=`_utcnow_naive`, `create_outcome`, `days_to_first_response`, `days_to_interview`, `is_interview`, `is_offer`, `is_resolved`, `is_success`, `is_terminal`, `update_status` | enums=`OutcomeStatus`, `StatusSource`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: application_id, job_url, company_name, job_title, platform, matching_score, matching_label, matching_decision. | outputs=Typed schemas/models used for validation and contracts.
- Dependencies: external=`__future__`, `datetime`, `enum`, `pydantic`, `typing`, `uuid`
- Used By (Across Repo): `Docs/English/phases/phase-16-outcome-tracking.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-26-outcome-tracking.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/routes/outcomes.py` (from-import,string-module-ref); `src/aria/cli/commands/outcome.py` (from-import,string-module-ref); `src/aria/core/outcomes/__init__.py` (from-import,string-module-ref); `src/aria/core/outcomes/analyzer.py` (from-import,string-module-ref); `src/aria/core/outcomes/bi_analytics.py` (from-import,string-module-ref); `src/aria/core/outcomes/email_parser.py` (from-import,string-module-ref); `src/aria/core/outcomes/tracker.py` (from-import,string-module-ref); ... (+5 more)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-outcomes-taxonomy-py"></a>
### File `src/aria/core/outcomes/taxonomy.py`
- File Path: `src/aria/core/outcomes/taxonomy.py`
- Role Summary: Outcome Taxonomy for ARIA.
- Key Classes/Functions: classes=`ActionRecord`, `ImpactRecord`, `OutcomeLayer`, `OutcomeRecord`, `OutcomeTaxonomyTracker`, `OutputRecord` | functions=`__init__`, `_utcnow_naive`, `get_attribution_chain`, `get_value_summary`, `record_action`, `record_impact`, `record_outcome`, `record_output` | enums=`OutcomeLayer`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: action_type, task_id, capability_used, completed, error, action_id, output_type, quantity. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `datetime`, `enum`, `pydantic`, `typing`, `uuid`
- Used By (Across Repo): `Docs/Persian/phases/phase-26-outcome-tracking.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/outcomes/narratives.py` (from-import,string-module-ref); `tests/unit/outcomes/test_taxonomy.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-outcomes-tracker-py"></a>
### File `src/aria/core/outcomes/tracker.py`
- File Path: `src/aria/core/outcomes/tracker.py`
- Role Summary: Outcome Tracker for ARIA.
- Key Classes/Functions: classes=`OutcomeTracker` | functions=`__init__`, `_load_index`, `_normalize_naive_utc`, `_outcome_path`, `_rebuild_index`, `_save`, `_save_index`, `_utcnow_naive`, `check_no_reply`, `count`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: value, storage_path, outcome_id, application_id, job_url, company_name, job_title, platform. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config.settings`, `aria.core.outcomes.schema` | external=`__future__`, `datetime`, `json`, `logging`, `pathlib`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-16-outcome-tracking.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-26-outcome-tracking.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/routes/outcomes.py` (from-import,string-module-ref); `src/aria/cli/commands/outcome.py` (from-import,string-module-ref); `src/aria/core/matching/calibration.py` (from-import,string-module-ref); `src/aria/core/outcomes/analyzer.py` (from-import,string-module-ref); `src/aria/core/outcomes/bi_analytics.py` (from-import,string-module-ref); `src/aria/core/outcomes/email_parser.py` (from-import,string-module-ref); `tests/integration/test_outcomes_api.py` (import,string-module-ref); ... (+4 more)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-resilience-init-py"></a>
### File `src/aria/core/resilience/__init__.py`
- File Path: `src/aria/core/resilience/__init__.py`
- Role Summary: Resilience utilities for ARIA.
- Key Classes/Functions: functions=`_project_root`, `get_resilience_config`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.utils.logging` | external=`__future__`, `functools`, `pathlib`, `typing`, `yaml`
- Used By (Across Repo): `Docs/Persian/phases/phase-12-completion.md` (string-path-ref); `Docs/Persian/phases/phase-21-failure-ownership.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/brain/graph.py` (from-import,string-module-ref); `src/aria/core/resilience/checkpoint.py` (from-import,string-module-ref); `src/aria/core/resilience/circuit_breaker.py` (from-import,string-module-ref); `src/aria/core/resilience/offline_queue.py` (from-import,string-module-ref); `src/aria/core/resilience/watchdog.py` (from-import,string-module-ref); `tests/unit/core/test_infra_preflight.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-resilience-checkpoint-py"></a>
### File `src/aria/core/resilience/checkpoint.py`
- File Path: `src/aria/core/resilience/checkpoint.py`
- Role Summary: State checkpointing utilities.
- Key Classes/Functions: classes=`Checkpoint`, `CheckpointManager` | functions=`__init__`, `_load_latest_from_disk`, `_save_to_disk`, `get_checkpoint_manager`, `load_latest`, `save` | dataclasses=`Checkpoint`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: payload, checkpoint. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.resilience`, `aria.utils.logging` | external=`__future__`, `dataclasses`, `datetime`, `json`, `pathlib`, `typing`, `uuid`
- Used By (Across Repo): `Docs/Persian/phases/phase-12-completion.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/core/brain/graph.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-resilience-checks-py"></a>
### File `src/aria/core/resilience/checks.py`
- File Path: `src/aria/core/resilience/checks.py`
- Role Summary: Built-in health checks.
- Key Classes/Functions: functions=`_check`, `_fetch_tags`, `_is_registered`, `_normalize_model_name`, `_probe`, `_probe_model`, `check_disk`, `check_kafka`, `check_memory`, `check_ollama`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: name, tags, timeout_seconds, model_name, path. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.adapters.redis.state_store`, `aria.config`, `aria.core.resilience.health` | external=`__future__`, `asyncio`, `datetime`, `json`, `shutil`, `socket`, `time`, `tracemalloc`
- Used By (Across Repo): `Docs/Persian/phases/phase-00-foundation.md` (string-path-ref); `Docs/Persian/phases/phase-12-completion.md` (string-path-ref); `Docs/Persian/phases/phase-36-hybrid-llm-runtime-model-selection.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/routes/health.py` (from-import,string-module-ref); `src/aria/api/routes/metrics.py` (from-import,string-module-ref); `src/aria/core/resilience/preflight.py` (from-import,string-module-ref); `src/aria/core/warmup/manager.py` (from-import,string-module-ref); `tests/unit/core/test_health_checks.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-resilience-circuit-breaker-py"></a>
### File `src/aria/core/resilience/circuit_breaker.py`
- File Path: `src/aria/core/resilience/circuit_breaker.py`
- Role Summary: Circuit breaker pattern for resilience.
- Key Classes/Functions: classes=`CircuitBreaker`, `CircuitBreakerConfig`, `CircuitState` | functions=`__init__`, `_load_config`, `allow_request`, `call`, `get_circuit_breaker`, `record_failure`, `record_success` | dataclasses=`CircuitBreakerConfig` | enums=`CircuitState`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: name, config, func. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.resilience`, `aria.utils.logging` | external=`__future__`, `dataclasses`, `enum`, `threading`, `time`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-12-completion.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/adapters/redis/state_store.py` (from-import,string-module-ref); `src/aria/core/llm/ollama.py` (from-import,string-module-ref); `tests/unit/core/resilience/test_circuit_breaker.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-resilience-fallback-py"></a>
### File `src/aria/core/resilience/fallback.py`
- File Path: `src/aria/core/resilience/fallback.py`
- Role Summary: Fallback registry for resilience.
- Key Classes/Functions: classes=`FallbackRegistry` | functions=`__init__`, `execute`, `get`, `get_fallback_registry`, `register`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: name, handler. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.utils.logging` | external=`__future__`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-12-completion.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-resilience-gpu-manager-py"></a>
### File `src/aria/core/resilience/gpu_manager.py`
- File Path: `src/aria/core/resilience/gpu_manager.py`
- Role Summary: GPU monitoring and OOM recovery.
- Key Classes/Functions: classes=`GPUInfo`, `GPUMonitor`, `OOMEvent`, `OOMHandler`, `OOMRecoveryConfig`, `RecoveryAction`, `VRAMManager`, `VRAMReservation` | functions=`__init__`, `_attempt_recovery`, `_has_cuda`, `_is_oom_error`, `_run_on_cpu`, `can_allocate`, `get_available_memory`, `get_gpu_info`, `get_gpu_monitor`, `get_oom_handler` | dataclasses=`GPUInfo`, `OOMEvent`, `VRAMReservation` | enums=`RecoveryAction`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: required_mb, purpose, device_id, size_mb, reservation, max_retries, context_reduction_percent, batch_reduction_factor. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.utils.logging` | external=`__future__`, `contextlib`, `dataclasses`, `datetime`, `enum`, `functools`, `threading`, `torch`
- Used By (Across Repo): `Docs/Persian/phases/phase-12-completion.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-resilience-health-py"></a>
### File `src/aria/core/resilience/health.py`
- File Path: `src/aria/core/resilience/health.py`
- Role Summary: Health monitoring and self-healing.
- Key Classes/Functions: classes=`ComponentType`, `HealthCheckResult`, `HealthMonitor`, `HealthStatus`, `RecoveryAction`, `RecoveryAttempt`, `RecoveryPlan` | functions=`__init__`, `_escalate`, `_execute_recovery`, `_monitor_loop`, `_process_result`, `_run_all_checks`, `_run_check`, `_trigger_recovery`, `get_health_monitor`, `get_overall_status` | enums=`ComponentType`, `HealthStatus`, `RecoveryAction`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: check_interval_seconds, name, component_type, check_func, recovery_plan, action, handler, result. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.utils.logging` | external=`__future__`, `asyncio`, `datetime`, `enum`, `pydantic`, `typing`, `uuid`
- Used By (Across Repo): `Docs/Persian/phases/phase-12-completion.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/routes/health.py` (from-import,string-module-ref); `src/aria/core/resilience/checks.py` (from-import,string-module-ref); `src/aria/core/resilience/preflight.py` (from-import,string-module-ref); `tests/unit/core/test_health_checks.py` (from-import,string-module-ref); `tests/unit/core/test_infra_preflight.py` (from-import,string-module-ref); `tests/unit/core/test_warmup.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-resilience-infra-autostart-py"></a>
### File `src/aria/core/resilience/infra_autostart.py`
- File Path: `src/aria/core/resilience/infra_autostart.py`
- Role Summary: Best-effort Docker infrastructure auto-start for local development runtime.
- Key Classes/Functions: functions=`_cooldown_seconds`, `_ensure_infra_services_sync`, `_is_enabled`, `_normalize_services`, `_run_command`, `_wait_for_port`, `ensure_infra_services`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: services, port, timeout_seconds, command. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.utils.logging` | external=`__future__`, `asyncio`, `os`, `pathlib`, `shutil`, `socket`, `subprocess`, `threading`
- Used By (Across Repo): `Docs/Persian/phases/phase-00-foundation.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/adapters/kafka/event_bus.py` (from-import,string-module-ref); `src/aria/adapters/redis/state_store.py` (from-import,string-module-ref); `src/aria/core/resilience/preflight.py` (from-import,string-module-ref); `src/aria/events/bus/factory.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-resilience-memory-monitor-py"></a>
### File `src/aria/core/resilience/memory_monitor.py`
- File Path: `src/aria/core/resilience/memory_monitor.py`
- Role Summary: Memory monitoring and leak detection.
- Key Classes/Functions: classes=`LeakDetector`, `MemoryMonitor`, `MemorySnapshot` | functions=`__init__`, `check`, `is_leaking`, `on_critical`, `on_warning`, `take_snapshot` | dataclasses=`MemorySnapshot`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: growth_threshold_percent, snapshot, callback, warning_threshold_bytes, critical_threshold_bytes. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.utils.logging` | external=`__future__`, `dataclasses`, `datetime`, `gc`, `tracemalloc`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-12-completion.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: Context consistency-sensitive.

<a id="file-src-aria-core-resilience-offline-queue-py"></a>
### File `src/aria/core/resilience/offline_queue.py`
- File Path: `src/aria/core/resilience/offline_queue.py`
- Role Summary: Offline queue for durable actions.
- Key Classes/Functions: classes=`OfflineAction`, `OfflineQueue`, `QueuePriority` | functions=`__init__`, `_cleanup_expired`, `_init_db`, `dequeue`, `enqueue`, `get_offline_queue`, `json_dump`, `json_load`, `process` | dataclasses=`OfflineAction` | enums=`QueuePriority`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: payload, action_id, action_type, priority, ttl_hours, handler, max_batch, delay_seconds. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.resilience`, `aria.utils.logging` | external=`__future__`, `dataclasses`, `datetime`, `enum`, `json`, `pathlib`, `sqlite3`, `time`
- Used By (Across Repo): `Docs/Persian/phases/phase-12-completion.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-resilience-preflight-py"></a>
### File `src/aria/core/resilience/preflight.py`
- File Path: `src/aria/core/resilience/preflight.py`
- Role Summary: Strict infrastructure preflight for Brain runs.
- Key Classes/Functions: functions=`ensure_infrastructure_ready`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.resilience.checks`, `aria.core.resilience.health`, `aria.core.resilience.infra_autostart`, `aria.utils.logging` | external=`__future__`, `asyncio`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-00-foundation.md` (string-path-ref); `Docs/Persian/phases/phase-03-brain.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/core/brain/graph.py` (from-import,string-module-ref); `tests/unit/core/test_infra_preflight.py` (from-import-symbol)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-resilience-watchdog-py"></a>
### File `src/aria/core/resilience/watchdog.py`
- File Path: `src/aria/core/resilience/watchdog.py`
- Role Summary: Watchdog process and heartbeat utilities.
- Key Classes/Functions: classes=`HangDetector`, `HeartbeatSender`, `ProcessSupervisor`, `SharedHeartbeat`, `WatchdogConfig`, `WatchdogDaemon` | functions=`__init__`, `can_restart`, `is_hung`, `monitor`, `read`, `restart`, `send_heartbeat_signal`, `start`, `stop`, `tick` | dataclasses=`WatchdogConfig`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: pid, path, heartbeat, interval_seconds, timeout_seconds, command, config, heartbeat_path. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.resilience`, `aria.utils.logging` | external=`__future__`, `dataclasses`, `datetime`, `os`, `pathlib`, `signal`, `subprocess`, `time`
- Used By (Across Repo): `Docs/Persian/phases/phase-12-completion.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-router-init-py"></a>
### File `src/aria/core/router/__init__.py`
- File Path: `src/aria/core/router/__init__.py`
- Role Summary: Task routing package.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.router.task_router`
- Used By (Across Repo): `Docs/English/phases/phase-19-mcp-plugins-safeguards.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/core/brain/graph.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-router-capability-registry-py"></a>
### File `src/aria/core/router/capability_registry.py`
- File Path: `src/aria/core/router/capability_registry.py`
- Role Summary: Capability registry for task routing (configurable, no hardcoded tool names).
- Key Classes/Functions: functions=`_default_registry`, `_load_registry_config`, `get_capability_registry`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.utils.logging` | external=`__future__`, `pathlib`, `typing`, `yaml`
- Used By (Across Repo): `outputs/router_summary.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/router/task_router.py` (from-import,string-module-ref); `tests/unit/core/test_router.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-router-task-router-py"></a>
### File `src/aria/core/router/task_router.py`
- File Path: `src/aria/core/router/task_router.py`
- Role Summary: Task Router for ARIA domain-level routing with ETAC context.
- Key Classes/Functions: classes=`Domain`, `TaskRouter`, `TaskRoutingResult` | functions=`__init__`, `_build_domain_keywords`, `_build_intent`, `_detect_domain`, `_detect_intent_type`, `get_plugin_for_domain`, `get_task_router`, `is_respond_only`, `route`, `route_task` | enums=`Domain`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: goal, task_description, context, domain, intent_type. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.router.capability_registry`, `aria.plugins.cursor`, `aria.plugins.desktop`, `aria.plugins.job_apply`, `aria.routing`, `aria.utils.logging` | external=`__future__`, `enum`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-19-mcp-plugins-safeguards.md` (string-path-ref); `Docs/Persian/phases/phase-29-mcp-plugins-learning-guardrails.md` (string-path-ref); `outputs/respond_only_lifecycle_fix_summary.md` (string-path-ref); `scripts/e2e/run_windows_real_world_scenarios.py` (from-import,string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/routes/tasks.py` (from-import,string-module-ref); `src/aria/api/websocket/server.py` (from-import,string-module-ref); `src/aria/core/brain/graph.py` (from-import,string-module-ref); `src/aria/core/router/__init__.py` (from-import,string-module-ref); `tests/unit/core/test_router.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-safety-init-py"></a>
### File `src/aria/core/safety/__init__.py`
- File Path: `src/aria/core/safety/__init__.py`
- Role Summary: Package initializer: تنظیم namespace/export و wiring اولیه.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: No explicit imports detected (or dynamic/runtime imports only).
- Used By (Across Repo): `Docs/English/phases/phase-10-safety.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-11-vendor-integrations.md` (string-module-ref); `Docs/English/phases/phase-12-completion.md` (string-module-ref); `Docs/Persian/phases/phase-10-safety.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-11-vendor-integrations.md` (string-module-ref); `Docs/Persian/phases/phase-12-completion.md` (string-module-ref); `Docs/Persian/phases/phase-16-etac.md` (string-module-ref); `Docs/Persian/phases/phase-17-why-not-inspector.md` (string-module-ref); `Docs/Persian/phases/phase-33-ci-governance-enforcement.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); ... (+9 more)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.
- Parse Notes: `syntax_error: invalid non-printable character U+FEFF line=1`

<a id="file-src-aria-core-safety-captcha-handler-py"></a>
### File `src/aria/core/safety/captcha_handler.py`
- File Path: `src/aria/core/safety/captcha_handler.py`
- Role Summary: Support module for ARIA runtime behavior.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: No explicit imports detected (or dynamic/runtime imports only).
- Used By (Across Repo): `Docs/English/phases/phase-10-safety.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-10-safety.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/safety/__init__.py` (string-module-ref); `src/aria/core/safety/safety_gate.py` (from-import,string-module-ref); `tests/governance/test_governance.py` (from-import,string-module-ref); `tests/unit/test_captcha_handler.py` (from-import,string-module-ref); `tests/unit/test_safety_gate.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.
- Parse Notes: `syntax_error: invalid non-printable character U+FEFF line=1`

<a id="file-src-aria-core-safety-domain-policy-py"></a>
### File `src/aria/core/safety/domain_policy.py`
- File Path: `src/aria/core/safety/domain_policy.py`
- Role Summary: Domain Policy Engine for ARIA Safety.
- Key Classes/Functions: classes=`DomainAction`, `DomainCheckResult`, `DomainPolicy` | functions=`__init__`, `_load_policies`, `_matches`, `add_to_allowlist`, `add_to_denylist`, `check`, `get_domain_policy` | enums=`DomainAction`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: allowlist_path, denylist_path, default_action, mode, url, domain_context, value, pattern. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.utils.logging` | external=`__future__`, `enum`, `fnmatch`, `pathlib`, `typing`, `urllib`, `yaml`
- Used By (Across Repo): `Docs/English/phases/phase-10-safety.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-23-component-tests.md` (string-module-ref); `Docs/Persian/QA/report/master-execution-context.md` (string-path-ref); `Docs/Persian/phases/phase-10-safety.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/safety/__init__.py` (string-module-ref); `src/aria/core/safety/safety_gate.py` (from-import,string-module-ref); `tests/governance/test_governance.py` (from-import,string-module-ref); `tests/unit/test_domain_policy.py` (string-module-ref); `tests/unit/test_safety_gate.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-safety-pii-handler-py"></a>
### File `src/aria/core/safety/pii_handler.py`
- File Path: `src/aria/core/safety/pii_handler.py`
- Role Summary: PII Handler for ARIA Safety.
- Key Classes/Functions: classes=`PIIHandler`, `PIIMatch`, `PIIType` | functions=`__init__`, `_detect_passwords`, `_detect_with_presidio`, `_redact_value`, `detect`, `get_pii_handler`, `mask_dict`, `mask_sensitive_data`, `mask_value`, `redact` | enums=`PIIType`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: text, data, redact_char, enabled_types, pii_types, value, pii_type, sensitive_keys. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.utils.logging` | external=`__future__`, `enum`, `presidio_analyzer`, `re`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-10-safety.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-10-safety.md` (string-module-ref,string-path-ref); `outputs/market_readiness/qlora_data_hygiene.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/safety/__init__.py` (string-module-ref); `src/aria/core/safety/safety_gate.py` (from-import,string-module-ref); `tests/governance/test_governance.py` (from-import,string-module-ref); `tests/unit/test_pii_handler.py` (from-import,string-module-ref); `tests/unit/test_safety_gate.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-safety-rate-limiter-py"></a>
### File `src/aria/core/safety/rate_limiter.py`
- File Path: `src/aria/core/safety/rate_limiter.py`
- Role Summary: Rate Limiter for ARIA Safety.
- Key Classes/Functions: classes=`RateLimitConfig`, `RateLimitResult`, `RateLimiter` | functions=`__init__`, `_check_local`, `_consume_local`, `_get_config`, `_get_count`, `_get_store`, `_make_key`, `check`, `configure`, `consume`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: limit, window_seconds, name, spec, action, limit_spec, user_id, cost. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.adapters.redis`, `aria.config`, `aria.utils.logging` | external=`__future__`, `datetime`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-10-safety.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-10-safety.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/safety/__init__.py` (string-module-ref); `src/aria/core/safety/safety_gate.py` (from-import,string-module-ref); `tests/governance/test_governance.py` (from-import,string-module-ref); `tests/integration/test_safety_integration.py` (from-import,string-module-ref); `tests/unit/test_rate_limiter.py` (from-import,string-module-ref); `tests/unit/test_safety_gate.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-safety-risk-detector-py"></a>
### File `src/aria/core/safety/risk_detector.py`
- File Path: `src/aria/core/safety/risk_detector.py`
- Role Summary: Risk Detector for ARIA Safety.
- Key Classes/Functions: classes=`RiskAction`, `RiskAssessment`, `RiskDetector`, `RiskLevel` | functions=`__init__`, `_adjust_for_context`, `_build_reason`, `_contains_pii`, `_determine_action`, `_get_base_level`, `_is_rapid_succession`, `assess`, `check_value`, `get_risk_detector` | enums=`RiskAction`, `RiskLevel`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: high_risk, medium_risk, low_risk, capability, context, base_level, level, params. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.utils.logging` | external=`__future__`, `datetime`, `enum`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-10-safety.md` (string-module-ref,string-path-ref); `Docs/Persian/QA/report/phase-04-auto-expire-policy.md` (string-path-ref); `Docs/Persian/QA/report/phase-04-fixes.md` (string-path-ref); `Docs/Persian/QA/report/phase-04-risk-level-audit.md` (string-path-ref); `Docs/Persian/phases/phase-10-safety.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/safety/__init__.py` (string-module-ref); `src/aria/core/safety/safety_gate.py` (from-import,string-module-ref); `tests/governance/test_governance.py` (from-import,string-module-ref); `tests/unit/test_risk_detector.py` (from-import,string-module-ref); ... (+1 more)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-safety-safety-gate-py"></a>
### File `src/aria/core/safety/safety_gate.py`
- File Path: `src/aria/core/safety/safety_gate.py`
- Role Summary: Safety Gate for ARIA.
- Key Classes/Functions: classes=`SafetyCheckResult`, `SafetyDecision`, `SafetyGate` | functions=`__init__`, `_can_auto_confirm`, `_context_bool`, `_context_user_preferences`, `_get_rate_action`, `_is_user_approved_domain`, `_normalize_host`, `disable`, `enable`, `get_safety_gate` | enums=`SafetyDecision`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: context, key, value, url, capability, parameters, result. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.core.safety.captcha_handler`, `aria.core.safety.domain_policy`, `aria.core.safety.pii_handler`, `aria.core.safety.rate_limiter`, `aria.core.safety.risk_detector`, `aria.utils.logging` | external=`__future__`, `enum`, `typing`, `urllib`
- Used By (Across Repo): `Docs/English/phases/phase-10-safety.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-10-safety.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `src/aria/core/safety/__init__.py` (string-module-ref); `tests/governance/test_governance.py` (from-import,import,string-module-ref); `tests/integration/test_hand.py` (from-import,string-module-ref); `tests/integration/test_safety_integration.py` (from-import,string-module-ref); `tests/unit/test_safety_gate.py` (from-import,import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-schemas-init-py"></a>
### File `src/aria/core/schemas/__init__.py`
- File Path: `src/aria/core/schemas/__init__.py`
- Role Summary: Core schemas shared across brain/hand boundaries.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Typed schemas/models used for validation and contracts.
- Dependencies: internal=`aria.core.schemas.execution`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-schemas-execution-py"></a>
### File `src/aria/core/schemas/execution.py`
- File Path: `src/aria/core/schemas/execution.py`
- Role Summary: Execution schemas for Brain <-> Hand contract.
- Key Classes/Functions: classes=`CapabilityCall`, `ErrorCategory`, `EvidenceLevel`, `ExecutionConfig`, `ExecutionContext`, `ExecutionError`, `ExecutionResult`, `Observation` | functions=`ensure_idempotency_key`, `mark_completed` | enums=`ErrorCategory`, `EvidenceLevel`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Typed schemas/models used for validation and contracts.
- Dependencies: external=`__future__`, `datetime`, `enum`, `hashlib`, `json`, `pydantic`, `typing`, `uuid`
- Used By (Across Repo): `BRAIN_REFACTOR_REPORT.md` (string-path-ref); `BRAIN_REFACTOR_REPORT_V2.md` (string-path-ref); `Docs/English/phases/phase-21-brain-hand-contract.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-23-component-tests.md` (string-module-ref); `Docs/English/project-structure.md` (string-module-ref); `Docs/Persian/QA/report/brain-executor-hardening.md` (string-path-ref); `Docs/Persian/QA/report/fix-log.md` (string-path-ref); `Docs/Persian/phases/phase-31-brain-hand-contract.md` (string-module-ref,string-path-ref); `Docs/Persian/project-structure.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); ... (+21 more)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-security-init-py"></a>
### File `src/aria/core/security/__init__.py`
- File Path: `src/aria/core/security/__init__.py`
- Role Summary: Security hardening primitives for ARIA runtime.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.security.audit`, `aria.core.security.auth`, `aria.core.security.encryption`, `aria.core.security.injection`, `aria.core.security.oauth2`, `aria.core.security.permissions`, `aria.core.security.secrets`, `aria.core.security.secrets_rotation`
- Used By (Across Repo): `Docs/Persian/phases/phase-30-cli-deployment-flags.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: unauthorized pass/block یا policy inconsistency.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Security-sensitive; auth/permission flow must be checked.

<a id="file-src-aria-core-security-audit-py"></a>
### File `src/aria/core/security/audit.py`
- File Path: `src/aria/core/security/audit.py`
- Role Summary: Security audit logging utilities.
- Key Classes/Functions: classes=`SecurityAuditEntry`, `SecurityAuditLog` | functions=`__init__`, `get_security_audit_log`, `log`, `write`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: path, entry, event_type. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.utils.logging` | external=`__future__`, `datetime`, `json`, `pathlib`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-30-cli-deployment-flags.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/security/__init__.py` (from-import,string-module-ref); `src/aria/core/security/auth.py` (from-import,string-module-ref); `src/aria/core/security/secrets.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: unauthorized pass/block یا policy inconsistency.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Security-sensitive; auth/permission flow must be checked.

<a id="file-src-aria-core-security-auth-py"></a>
### File `src/aria/core/security/auth.py`
- File Path: `src/aria/core/security/auth.py`
- Role Summary: Lightweight JWT-compatible authentication helpers.
- Key Classes/Functions: classes=`AuthClaims`, `JWTAuthService` | functions=`__init__`, `_b64url`, `_b64url_decode`, `_decode`, `_encode`, `get_jwt_auth_service`, `issue_token`, `verify_token`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: data, value, secret, subject, token, payload. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.security.audit` | external=`__future__`, `base64`, `datetime`, `hashlib`, `hmac`, `json`, `os`, `pydantic`
- Used By (Across Repo): `Docs/Persian/phases/phase-30-cli-deployment-flags.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/security/__init__.py` (from-import,string-module-ref); `tests/unit/core/test_security_auth.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: unauthorized pass/block یا policy inconsistency.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Security-sensitive; auth/permission flow must be checked.

<a id="file-src-aria-core-security-encryption-py"></a>
### File `src/aria/core/security/encryption.py`
- File Path: `src/aria/core/security/encryption.py`
- Role Summary: Encryption-at-rest helper for sensitive payloads.
- Key Classes/Functions: classes=`EncryptionService` | functions=`__init__`, `_init_fernet`, `_xor_decrypt`, `_xor_encrypt`, `decrypt`, `encrypt`, `get_encryption_service`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: key_material, plain_text, cipher_text, data, token. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.utils.logging` | external=`__future__`, `base64`, `cryptography`, `hashlib`, `itertools`, `os`
- Used By (Across Repo): `Docs/Persian/phases/phase-30-cli-deployment-flags.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/security/__init__.py` (from-import,string-module-ref); `src/aria/core/security/secrets.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: unauthorized pass/block یا policy inconsistency.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Security-sensitive; auth/permission flow must be checked.

<a id="file-src-aria-core-security-injection-py"></a>
### File `src/aria/core/security/injection.py`
- File Path: `src/aria/core/security/injection.py`
- Role Summary: Prompt injection and unsafe instruction detection.
- Key Classes/Functions: classes=`InjectionVerdict`, `PromptInjectionDetector` | functions=`__init__`, `evaluate` | dataclasses=`InjectionVerdict`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: block_threshold, text. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `dataclasses`, `re`
- Used By (Across Repo): `Docs/Persian/phases/phase-30-cli-deployment-flags.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/security/__init__.py` (from-import,string-module-ref); `tests/unit/core/test_security_secrets.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: unauthorized pass/block یا policy inconsistency.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Security-sensitive; auth/permission flow must be checked.

<a id="file-src-aria-core-security-oauth2-py"></a>
### File `src/aria/core/security/oauth2.py`
- File Path: `src/aria/core/security/oauth2.py`
- Role Summary: OAuth2 provider registry and authorization URL helpers.
- Key Classes/Functions: classes=`OAuth2Provider`, `OAuth2Registry` | functions=`__init__`, `build_authorize_url`, `consume_state`, `get`, `get_oauth2_registry`, `issue_state`, `list_names`, `register` | dataclasses=`OAuth2Provider`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: redirect_uri, state, provider, provider_name, token. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `dataclasses`, `secrets`, `urllib`
- Used By (Across Repo): `Docs/Persian/phases/phase-30-cli-deployment-flags.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/security/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: unauthorized pass/block یا policy inconsistency.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Security-sensitive; auth/permission flow must be checked.

<a id="file-src-aria-core-security-permissions-py"></a>
### File `src/aria/core/security/permissions.py`
- File Path: `src/aria/core/security/permissions.py`
- Role Summary: Permission tiers, scoped execution checks, and rollback helpers.
- Key Classes/Functions: classes=`ActionPreview`, `AppScope`, `FileSystemScope`, `PermissionPreflightChecker`, `PermissionProfile`, `PermissionRegistry`, `PermissionTier`, `PreflightDecision` | functions=`__init__`, `_as_int`, `_budget_violation_reason`, `_build_preview`, `_check_scope_violation`, `_host_from_value`, `_is_read_only`, `_is_under`, `_normalize_host`, `_normalize_tier` | dataclasses=`ActionPreview`, `AppScope`, `FileSystemScope`, `PermissionProfile`, `PreflightDecision`, `RollbackToken`, `ToolScope`, `WebScope`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: raw, metadata, target_domain, app_name, target, roots, user_id, profile. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.schemas.execution`, `aria.utils.logging` | external=`__future__`, `dataclasses`, `datetime`, `json`, `pathlib`, `shutil`, `typing`, `urllib`
- Used By (Across Repo): `outputs/market_readiness/changes_summary.md` (string-path-ref); `outputs/market_readiness/security_model.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/hand/executor.py` (from-import,string-module-ref); `src/aria/core/security/__init__.py` (from-import,string-module-ref); `tests/unit/core/security/test_permissions.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: unauthorized pass/block یا policy inconsistency.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Security-sensitive; auth/permission flow must be checked.; Permission gatepoint; wrong behavior may cause bypass/false-block.

<a id="file-src-aria-core-security-secrets-py"></a>
### File `src/aria/core/security/secrets.py`
- File Path: `src/aria/core/security/secrets.py`
- Role Summary: Dynamic secrets management for runtime credentials.
- Key Classes/Functions: classes=`SecretRecord`, `SecretState`, `SecretsManager` | functions=`__init__`, `_load`, `_resolve`, `_save`, `create_secret`, `expire_overdue`, `get_secret_value`, `get_secrets_manager`, `is_active`, `leak_suspected` | enums=`SecretState`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: path, name, value, name_or_id, new_value, details. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.security.audit`, `aria.core.security.encryption`, `aria.utils.logging` | external=`__future__`, `datetime`, `enum`, `json`, `pathlib`, `pydantic`, `typing`, `uuid`
- Used By (Across Repo): `Docs/Persian/phases/phase-30-cli-deployment-flags.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/routes/data_governance.py` (from-import,string-module-ref); `src/aria/core/security/__init__.py` (from-import,string-module-ref); `src/aria/core/security/secrets_rotation.py` (from-import,string-module-ref); `tests/unit/core/test_security_secrets.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: unauthorized pass/block یا policy inconsistency.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Security-sensitive; auth/permission flow must be checked.

<a id="file-src-aria-core-security-secrets-rotation-py"></a>
### File `src/aria/core/security/secrets_rotation.py`
- File Path: `src/aria/core/security/secrets_rotation.py`
- Role Summary: Runtime secrets rotation scheduler.
- Key Classes/Functions: classes=`RotationRule`, `SecretRotationScheduler` | functions=`__init__`, `due`, `get_secret_rotation_scheduler`, `register`, `rotate_due` | dataclasses=`RotationRule`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: now, secrets, secret_name, fetch_new_value. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.security.secrets` | external=`__future__`, `dataclasses`, `datetime`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-30-cli-deployment-flags.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/security/__init__.py` (from-import,string-module-ref); `tests/unit/core/test_security_secrets.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: unauthorized pass/block یا policy inconsistency.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Security-sensitive; auth/permission flow must be checked.

<a id="file-src-aria-core-teacher-judge-init-py"></a>
### File `src/aria/core/teacher_judge/__init__.py`
- File Path: `src/aria/core/teacher_judge/__init__.py`
- Role Summary: Teacher-Judge loop (on-demand, cost-aware, Kafka-first).
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.teacher_judge.interfaces`, `aria.core.teacher_judge.kafka_contracts`, `aria.core.teacher_judge.ladder`, `aria.core.teacher_judge.learning`, `aria.core.teacher_judge.message_models`, `aria.core.teacher_judge.modes`, `aria.core.teacher_judge.triggers`, `aria.core.teacher_judge.trust_registry`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-teacher-judge-adapters-py"></a>
### File `src/aria/core/teacher_judge/adapters.py`
- File Path: `src/aria/core/teacher_judge/adapters.py`
- Role Summary: Teacher/Judge adapters and outbound request builders.
- Key Classes/Functions: classes=`AdapterError`, `AdapterResponseError`, `AdapterUnavailableError`, `StubTeacherAdapter`, `TogetherJudgeAdapter` | functions=`__init__`, `_build_prompt`, `_call_with_retry`, `_create_client`, `_normalize_recent_steps`, `_parse_json_object`, `_parse_verdict`, `_sync_call`, `build_judge_request`, `build_teacher_request`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: raw, payload, raw_steps, request, prompt, critique_payload. | outputs=Normalized adapter responses/errors.
- Dependencies: internal=`aria.core.teacher_judge.learning`, `aria.core.teacher_judge.message_models`, `aria.core.teacher_judge.redaction` | external=`__future__`, `asyncio`, `json`, `os`, `pydantic`, `together`, `typing`, `uuid`
- Used By (Across Repo): `outputs/pre_e2e_light/adapters_status.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/teacher_judge/pipeline.py` (from-import,string-module-ref); `tests/unit/teacher_judge/test_adapters_redaction.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-teacher-judge-counters-py"></a>
### File `src/aria/core/teacher_judge/counters.py`
- File Path: `src/aria/core/teacher_judge/counters.py`
- Role Summary: Dashboard-ready counters for teacher/judge pre-E2E hardening.
- Key Classes/Functions: classes=`CounterSnapshot`, `TeacherJudgeCounterRegistry` | functions=`__init__`, `_append_eval`, `_emit_counter_event`, `_inc`, `_mutate_judge`, `_record_counter`, `record_eval_result`, `record_judge_call`, `record_rollback`, `record_teacher_call` | dataclasses=`CounterSnapshot`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: run_id, store. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.teacher_judge.kafka_contracts`, `aria.core.teacher_judge.learning` | external=`__future__`, `collections`, `dataclasses`, `datetime`, `statistics`, `typing`, `uuid`
- Used By (Across Repo): `outputs/pre_e2e_light/metrics_counters.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/teacher_judge/pipeline.py` (from-import,string-module-ref); `tests/unit/teacher_judge/test_counters.py` (from-import,string-module-ref); `tests/unit/teacher_judge/test_teacher_judge_pipeline_integration.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-teacher-judge-interfaces-py"></a>
### File `src/aria/core/teacher_judge/interfaces.py`
- File Path: `src/aria/core/teacher_judge/interfaces.py`
- Role Summary: Hard role separation interfaces for Teacher-Judge loop.
- Key Classes/Functions: classes=`BrainPlannerInterface`, `EyesVisionInterface`, `HandsExecutorInterface`, `JudgeInterface`, `TeacherInterface` | functions=`assert_no_execution_api_access`, `critique`, `decide`, `execute_action`, `observe`, `verdict`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: module, action, request. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `typing`
- Used By (Across Repo): `outputs/market_readiness/spec_compliance_report.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/teacher_judge/__init__.py` (from-import,string-module-ref); `tests/unit/teacher_judge/test_interfaces.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-teacher-judge-kafka-contracts-py"></a>
### File `src/aria/core/teacher_judge/kafka_contracts.py`
- File Path: `src/aria/core/teacher_judge/kafka_contracts.py`
- Role Summary: Kafka topics, keys, and idempotent producer for Teacher-Judge loop.
- Key Classes/Functions: classes=`KafkaTopicMap`, `TeacherJudgeKafkaProducer` | functions=`__init__`, `all_topics`, `deterministic_error_hash`, `event_key_for`, `history`, `is_schema_compatible`, `produce`, `seen_keys`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: payload, current, candidate. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `collections`, `hashlib`, `json`, `typing`
- Used By (Across Repo): `Docs/Persian/QA/report/master-execution-context.md` (string-path-ref); `outputs/market_readiness/kafka_schema.md` (string-path-ref); `outputs/market_readiness/spec_compliance_report.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/teacher_judge/__init__.py` (from-import,string-module-ref); `src/aria/core/teacher_judge/counters.py` (from-import,string-module-ref); `src/aria/core/teacher_judge/learning.py` (from-import,string-module-ref); `src/aria/core/teacher_judge/pipeline.py` (from-import,string-module-ref); `src/aria/core/teacher_judge/policy_flags.py` (from-import,string-module-ref); `tests/unit/teacher_judge/test_counters.py` (from-import,string-module-ref); ... (+4 more)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: Event-integrity-sensitive; ordering/loss risks.

<a id="file-src-aria-core-teacher-judge-ladder-py"></a>
### File `src/aria/core/teacher_judge/ladder.py`
- File Path: `src/aria/core/teacher_judge/ladder.py`
- Role Summary: On-demand, cost-aware decision ladder for teacher/judge escalation.
- Key Classes/Functions: classes=`DecisionLadder`, `LadderAction`, `LadderDecision`, `LadderInput`, `LadderState` | functions=`_judge_decision`, `_local_check_failure_decision`, `_teacher_decision`, `next_action`, `record_judge_call`, `record_teacher_call` | dataclasses=`LadderDecision`, `LadderInput`, `LadderState` | enums=`LadderAction`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: context, state. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `dataclasses`, `enum`, `typing`
- Used By (Across Repo): `outputs/market_readiness/spec_compliance_report.md` (string-path-ref); `outputs/market_readiness/teacher_judge_contracts.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/teacher_judge/__init__.py` (from-import,string-module-ref); `tests/unit/teacher_judge/test_ladder.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-teacher-judge-learning-py"></a>
### File `src/aria/core/teacher_judge/learning.py`
- File Path: `src/aria/core/teacher_judge/learning.py`
- Role Summary: Judge-gated learning artifacts for policy, memory, and eval cases.
- Key Classes/Functions: classes=`EvalCaseArtifact`, `JudgeGate`, `JudgeGatedLearningPipeline`, `MemoryNoteArtifact`, `PolicyPatchArtifact`, `ProducerProtocol`, `RollbackSignal`, `RunIdentity` | functions=`__init__`, `_build_eval_case`, `_build_memory_note`, `_build_policy_patch`, `_emit_rollout_event`, `_load_index`, `_save_index`, `_stable_id`, `apply`, `emit_rollback_if_needed` | dataclasses=`JudgeGate`, `RollbackSignal`, `RunIdentity`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: index. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.events.keying`, `aria.core.teacher_judge.kafka_contracts` | external=`__future__`, `dataclasses`, `datetime`, `hashlib`, `json`, `pathlib`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/Persian/QA/report/master-execution-context.md` (string-path-ref); `outputs/market_readiness/spec_compliance_report.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/teacher_judge/__init__.py` (from-import,string-module-ref); `src/aria/core/teacher_judge/adapters.py` (from-import,string-module-ref); `src/aria/core/teacher_judge/counters.py` (from-import,string-module-ref); `src/aria/core/teacher_judge/pipeline.py` (from-import,string-module-ref); `src/aria/core/teacher_judge/policy_flags.py` (from-import,string-module-ref); `tests/unit/teacher_judge/test_adapters_redaction.py` (from-import,string-module-ref); `tests/unit/teacher_judge/test_counters.py` (from-import,string-module-ref); ... (+3 more)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-teacher-judge-message-models-py"></a>
### File `src/aria/core/teacher_judge/message_models.py`
- File Path: `src/aria/core/teacher_judge/message_models.py`
- Role Summary: Contract-first message models for Teacher-Judge Kafka loop.
- Key Classes/Functions: classes=`BaseMessage`, `CritiqueErrorType`, `CritiqueVerdict`, `JudgeRequestMessage`, `JudgeVerdictMessage`, `RequestedDecision`, `Severity`, `TeacherConstraints` | functions=`_assert_no_pii`, `_counterfactual_no_pii`, `_decision_context_no_pii`, `_enforce_expected_schema`, `_no_raw_pii`, `_summary_no_pii`, `_task_summary_guardrails`, `json_schema_for`, `validate_message` | enums=`CritiqueErrorType`, `CritiqueVerdict`, `RequestedDecision`, `Severity`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: value, message_type, payload, info. | outputs=Typed schemas/models used for validation and contracts.
- Dependencies: external=`__future__`, `datetime`, `enum`, `pydantic`, `re`, `typing`, `uuid`
- Used By (Across Repo): `outputs/market_readiness/spec_compliance_report.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/teacher_judge/__init__.py` (from-import,string-module-ref); `src/aria/core/teacher_judge/adapters.py` (from-import,string-module-ref); `src/aria/core/teacher_judge/pipeline.py` (from-import,string-module-ref); `tests/unit/teacher_judge/test_adapters_redaction.py` (from-import,string-module-ref); `tests/unit/teacher_judge/test_message_models.py` (from-import,string-module-ref); `tests/unit/teacher_judge/test_teacher_judge_pipeline_integration.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-teacher-judge-modes-py"></a>
### File `src/aria/core/teacher_judge/modes.py`
- File Path: `src/aria/core/teacher_judge/modes.py`
- Role Summary: Operating modes for teacher-judge loop behavior.
- Key Classes/Functions: classes=`OperatingMode`, `OperatingModeConfig` | functions=`get_mode_config` | dataclasses=`OperatingModeConfig` | enums=`OperatingMode`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: mode. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `dataclasses`, `enum`
- Used By (Across Repo): `outputs/market_readiness/spec_compliance_report.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/teacher_judge/__init__.py` (from-import,string-module-ref); `tests/unit/teacher_judge/test_modes.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-teacher-judge-pipeline-py"></a>
### File `src/aria/core/teacher_judge/pipeline.py`
- File Path: `src/aria/core/teacher_judge/pipeline.py`
- Role Summary: Mini teacher->judge->learning pipeline for non-UI integration testing.
- Key Classes/Functions: classes=`JudgeAdapterProtocol`, `MiniPipelineResult`, `TeacherAdapterProtocol`, `TeacherJudgeMiniPipeline` | functions=`__init__`, `_emit_message`, `_resolve_high_impact_trigger`, `critique`, `run_high_impact`, `verdict_safe` | dataclasses=`MiniPipelineResult`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: request, identity. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.teacher_judge.adapters`, `aria.core.teacher_judge.counters`, `aria.core.teacher_judge.kafka_contracts`, `aria.core.teacher_judge.learning`, `aria.core.teacher_judge.message_models`, `aria.core.teacher_judge.policy_flags`, `aria.core.teacher_judge.redaction`, `aria.core.teacher_judge.triggers` | external=`__future__`, `dataclasses`, `typing`
- Used By (Across Repo): `Docs/Persian/QA/report/master-execution-context.md` (string-path-ref); `outputs/pre_e2e_light/adapters_status.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `tests/unit/teacher_judge/test_teacher_judge_pipeline_integration.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-teacher-judge-policy-flags-py"></a>
### File `src/aria/core/teacher_judge/policy_flags.py`
- File Path: `src/aria/core/teacher_judge/policy_flags.py`
- Role Summary: Feature-flag rollout plumbing for policy patch activation and rollback.
- Key Classes/Functions: classes=`PatchFlagContext`, `PatchScopeType`, `PolicyPatchFeatureFlag`, `PolicyPatchFlagRegistry` | functions=`__init__`, `_emit_rollout_event`, `_validate_rollout_percent`, `bucket_allows`, `create_flag`, `get_flag`, `is_enabled_for`, `is_patch_enabled`, `matches_scope`, `rollback_patch` | dataclasses=`PatchFlagContext`, `PolicyPatchFeatureFlag` | enums=`PatchScopeType`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: rollout_percent, context, patch_id. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.teacher_judge.kafka_contracts`, `aria.core.teacher_judge.learning` | external=`__future__`, `dataclasses`, `datetime`, `enum`, `hashlib`, `typing`, `uuid`
- Used By (Across Repo): `outputs/pre_e2e_light/feature_flags_rollout.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/teacher_judge/pipeline.py` (from-import,string-module-ref); `tests/unit/teacher_judge/test_policy_flags.py` (from-import,string-module-ref); `tests/unit/teacher_judge/test_teacher_judge_pipeline_integration.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-teacher-judge-redaction-py"></a>
### File `src/aria/core/teacher_judge/redaction.py`
- File Path: `src/aria/core/teacher_judge/redaction.py`
- Role Summary: Redaction and outbound payload minimization for teacher/judge adapters.
- Key Classes/Functions: classes=`OutboundRedactionPolicy`, `OutboundRedactor` | functions=`__init__`, `_enforce_max_size`, `_redact_value`, `contains_forbidden_raw`, `redact_payload`, `sanitize_text` | dataclasses=`OutboundRedactionPolicy`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: policy, payload, value. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `dataclasses`, `hashlib`, `json`, `re`, `typing`
- Used By (Across Repo): `Docs/Persian/QA/report/master-execution-context.md` (string-path-ref); `outputs/pre_e2e_light/redaction_policy.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/teacher_judge/adapters.py` (from-import,string-module-ref); `src/aria/core/teacher_judge/pipeline.py` (from-import,string-module-ref); `tests/unit/teacher_judge/test_adapters_redaction.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-teacher-judge-triggers-py"></a>
### File `src/aria/core/teacher_judge/triggers.py`
- File Path: `src/aria/core/teacher_judge/triggers.py`
- Role Summary: Teacher on-demand triggers with severity and evidence refs.
- Key Classes/Functions: classes=`TriggerCategory`, `TriggerEngine`, `TriggerEvent`, `TriggerName`, `TriggerSeverity`, `TriggerSnapshot` | functions=`__init__`, `_event`, `_evidence`, `_execution_events`, `_perception_events`, `_planner_events`, `_safety_events`, `evaluate` | dataclasses=`TriggerEvent`, `TriggerSnapshot` | enums=`TriggerCategory`, `TriggerName`, `TriggerSeverity`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: snapshot, evidence, trigger_name, severity, category, evidence_refs. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `dataclasses`, `enum`, `typing`
- Used By (Across Repo): `outputs/market_readiness/spec_compliance_report.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/teacher_judge/__init__.py` (from-import,string-module-ref); `src/aria/core/teacher_judge/pipeline.py` (from-import,string-module-ref); `tests/unit/teacher_judge/test_triggers.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-teacher-judge-trust-registry-py"></a>
### File `src/aria/core/teacher_judge/trust_registry.py`
- File Path: `src/aria/core/teacher_judge/trust_registry.py`
- Role Summary: Trust scores for MCP/tools and enforcement helpers.
- Key Classes/Functions: classes=`ToolTrustRegistry`, `TrustLevel`, `TrustResolution` | functions=`__init__`, `get_score`, `resolve`, `set_score` | dataclasses=`TrustResolution` | enums=`TrustLevel`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `dataclasses`, `enum`
- Used By (Across Repo): `outputs/market_readiness/spec_compliance_report.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/teacher_judge/__init__.py` (from-import,string-module-ref); `tests/unit/teacher_judge/test_trust_registry.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-trust-init-py"></a>
### File `src/aria/core/trust/__init__.py`
- File Path: `src/aria/core/trust/__init__.py`
- Role Summary: Trust Envelope — runtime confidence control and RBAC.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.trust.constraints`, `aria.core.trust.envelope`, `aria.core.trust.signals` | external=`__future__`
- Used By (Across Repo): `Docs/Persian/phases/phase-15-trust-envelope.md` (string-path-ref); `Docs/Persian/phases/phase-16-etac.md` (string-module-ref); `Docs/Persian/phases/phase-17-why-not-inspector.md` (string-module-ref); `Docs/Persian/phases/phase-25-ui-integration.md` (string-path-ref); `Docs/Persian/phases/phase-29-mcp-plugins-learning-guardrails.md` (string-module-ref); `Docs/Persian/phases/phase-31-brain-hand-contract.md` (string-module-ref); `Docs/Persian/phases/phase-35-e2e-prr.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/learning/guardrails.py` (from-import,string-module-ref); `src/aria/ownership/recovery.py` (from-import,string-module-ref); ... (+4 more)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-trust-calibration-py"></a>
### File `src/aria/core/trust/calibration.py`
- File Path: `src/aria/core/trust/calibration.py`
- Role Summary: Per-capability trust calibration with erosion and repair.
- Key Classes/Functions: classes=`CalibrationLevel`, `CapabilityTrust`, `TrustCalibrationManager` | functions=`__init__`, `_score_to_level`, `erode`, `get_all`, `get_trust`, `get_trust_calibration_manager`, `override`, `repair` | enums=`CalibrationLevel`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: capability, reason, severity, level, score, min_level, max_level. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.utils.logging` | external=`__future__`, `datetime`, `enum`, `pydantic`, `typing`, `uuid`
- Used By (Across Repo): `Docs/Persian/phases/phase-25-ui-integration.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `tests/unit/core/test_phase25.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-trust-constraints-py"></a>
### File `src/aria/core/trust/constraints.py`
- File Path: `src/aria/core/trust/constraints.py`
- Role Summary: Execution and learning constraints driven by trust level.
- Key Classes/Functions: classes=`ActionCategory`, `ExecutionConstraints`, `LearningConstraints` | functions=`get_constraints_for_level`, `get_learning_constraints_for_level`, `is_allowed`, `is_capability_blocked`, `should_ask_human` | enums=`ActionCategory`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: level, category, action_type, capability. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.trust.envelope` | external=`__future__`, `enum`, `pydantic`
- Used By (Across Repo): `Docs/Persian/phases/phase-15-trust-envelope.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-29-mcp-plugins-learning-guardrails.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/learning/guardrails.py` (from-import,string-module-ref); `src/aria/core/trust/__init__.py` (from-import,string-module-ref); `src/aria/core/trust/envelope.py` (from-import,string-module-ref); `src/aria/core/trust/integration.py` (from-import,string-module-ref); `tests/unit/core/test_trust_constraints.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-trust-envelope-py"></a>
### File `src/aria/core/trust/envelope.py`
- File Path: `src/aria/core/trust/envelope.py`
- Role Summary: Trust Envelope — runtime confidence control for ARIA.
- Key Classes/Functions: classes=`TrustEnvelope`, `TrustLevel`, `TrustState` | functions=`__init__`, `_apply_decay`, `_collect_all_signals`, `_determine_level`, `_emit_level_change`, `_load_config`, `_notify_callbacks`, `adjust_confidence`, `enter_domain`, `evaluate` | enums=`TrustLevel`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: new_level, severity, dimension, value, reason, domain, familiarity, collector. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.trust.constraints`, `aria.models.events`, `aria.utils.events`, `aria.utils.logging` | external=`__future__`, `datetime`, `enum`, `pathlib`, `pydantic`, `typing`, `yaml`
- Used By (Across Repo): `Docs/Persian/phases/phase-15-trust-envelope.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/hand/windows/reliability.py` (from-import,string-module-ref); `src/aria/core/trust/__init__.py` (from-import,string-module-ref); `src/aria/core/trust/constraints.py` (from-import,string-module-ref); `src/aria/core/trust/integration.py` (from-import,string-module-ref); `src/aria/core/trust/rbac/policy.py` (from-import,string-module-ref); `src/aria/inspector/inspector.py` (from-import,string-module-ref); `src/aria/routing/constraints.py` (from-import,string-module-ref); `tests/unit/core/test_etac.py` (from-import,import,string-module-ref); ... (+4 more)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-trust-integration-py"></a>
### File `src/aria/core/trust/integration.py`
- File Path: `src/aria/core/trust/integration.py`
- Role Summary: Trust integration hooks for Brain and Hand.
- Key Classes/Functions: classes=`RBACGate`, `TrustAwareExecution`, `TrustGate` | functions=`__aenter__`, `__aexit__`, `__init__`, `check_execution`, `check_learning`, `check_permission`, `create_task_context`, `get_hitl_required_actions`, `get_rbac_gate`, `get_trust_gate`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: capability, parameters, context, artifact_type, source_trace_id, exc_type, exc_val, exc_tb. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.trust.constraints`, `aria.core.trust.envelope`, `aria.core.trust.rbac.audit`, `aria.core.trust.rbac.context`, `aria.core.trust.rbac.policy`, `aria.utils.logging` | external=`__future__`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-15-trust-envelope.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/brain/nodes/executor.py` (from-import,string-module-ref); `src/aria/core/hand/executor.py` (from-import,string-module-ref); `src/aria/core/hand/windows/reliability.py` (from-import,string-module-ref); `tests/unit/core/brain/test_executor_hardening.py` (from-import,string-module-ref); `tests/unit/core/brain/test_observe_before_act.py` (from-import,string-module-ref); `tests/unit/test_executor.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-trust-rbac-init-py"></a>
### File `src/aria/core/trust/rbac/__init__.py`
- File Path: `src/aria/core/trust/rbac/__init__.py`
- Role Summary: RBAC (Role-Based Access Control) for ARIA AI Agent.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.trust.rbac.audit`, `aria.core.trust.rbac.context`, `aria.core.trust.rbac.policy`, `aria.core.trust.rbac.roles` | external=`__future__`
- Used By (Across Repo): `Docs/Persian/phases/phase-15-trust-envelope.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-trust-rbac-audit-py"></a>
### File `src/aria/core/trust/rbac/audit.py`
- File Path: `src/aria/core/trust/rbac/audit.py`
- Role Summary: Access audit log for RBAC decisions.
- Key Classes/Functions: classes=`AccessAuditLog`, `AuditDecision`, `AuditEntry` | functions=`__init__`, `get_audit_log`, `get_denials`, `get_for_context`, `get_recent`, `get_summary`, `log` | enums=`AuditDecision`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: max_entries, entry, count, context_id. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.utils.logging` | external=`__future__`, `collections`, `datetime`, `enum`, `pydantic`, `typing`, `uuid`
- Used By (Across Repo): `Docs/Persian/phases/phase-15-trust-envelope.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/trust/integration.py` (from-import,string-module-ref); `src/aria/core/trust/rbac/__init__.py` (from-import,string-module-ref); `src/aria/core/trust/rbac/policy.py` (from-import,string-module-ref); `tests/unit/core/test_rbac.py` (from-import,import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-trust-rbac-context-py"></a>
### File `src/aria/core/trust/rbac/context.py`
- File Path: `src/aria/core/trust/rbac/context.py`
- Role Summary: Task context for RBAC permission decisions.
- Key Classes/Functions: classes=`ContextManager`, `DataSourceTrust`, `PermissionScope`, `TaskContext` | functions=`__init__`, `cleanup_expired`, `create_context`, `extend`, `get_context`, `get_context_for_task`, `get_context_manager`, `has_permission`, `is_expired`, `model_post_init` | enums=`DataSourceTrust`, `PermissionScope`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: __context, permission, reason, minutes, user_id, session_id, task_id, task_intent. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `datetime`, `enum`, `pydantic`, `typing`, `uuid`
- Used By (Across Repo): `Docs/Persian/phases/phase-15-trust-envelope.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/trust/integration.py` (from-import,string-module-ref); `src/aria/core/trust/rbac/__init__.py` (from-import,string-module-ref); `src/aria/core/trust/rbac/policy.py` (from-import,string-module-ref); `tests/unit/core/test_rbac.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-trust-rbac-policy-py"></a>
### File `src/aria/core/trust/rbac/policy.py`
- File Path: `src/aria/core/trust/rbac/policy.py`
- Role Summary: Permission policy engine — combines role + trust + source + rules.
- Key Classes/Functions: classes=`PermissionPolicy`, `PolicyDecision`, `PolicyEngine` | functions=`__init__`, `_action_in_list`, `_decide`, `_infer_role`, `_load_rules`, `_matches`, `evaluate`, `get_policy_engine` | enums=`PolicyDecision`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: context, resource, action, role, capability, ctx, trust, decision. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.trust.envelope`, `aria.core.trust.rbac.audit`, `aria.core.trust.rbac.context`, `aria.core.trust.rbac.roles`, `aria.utils.logging` | external=`__future__`, `datetime`, `enum`, `pydantic`, `typing`, `uuid`
- Used By (Across Repo): `Docs/Persian/QA/report/master-execution-context.md` (string-path-ref); `Docs/Persian/phases/phase-15-trust-envelope.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/trust/integration.py` (from-import,string-module-ref); `src/aria/core/trust/rbac/__init__.py` (from-import,string-module-ref); `tests/unit/core/test_rbac.py` (from-import,import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-trust-rbac-roles-py"></a>
### File `src/aria/core/trust/rbac/roles.py`
- File Path: `src/aria/core/trust/rbac/roles.py`
- Role Summary: Agent roles and base permissions.
- Key Classes/Functions: classes=`ActionType`, `AgentRole`, `ResourceCategory`, `RolePermissions` | functions=`can_perform`, `get_role_permissions` | enums=`ActionType`, `AgentRole`, `ResourceCategory`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: role, resource, action. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `enum`, `pydantic`
- Used By (Across Repo): `Docs/Persian/phases/phase-15-trust-envelope.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/trust/rbac/__init__.py` (from-import,string-module-ref); `src/aria/core/trust/rbac/policy.py` (from-import,string-module-ref); `tests/unit/core/test_rbac.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-trust-signals-py"></a>
### File `src/aria/core/trust/signals.py`
- File Path: `src/aria/core/trust/signals.py`
- Role Summary: Trust signal collectors.
- Key Classes/Functions: classes=`SignalType`, `TrustSignal` | functions=`collect_environment_signals`, `collect_execution_signals`, `collect_signals`, `collect_skill_signals`, `pattern_matches` | enums=`SignalType`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: domain, page_url, capability, session_id, window_minutes, url, pattern. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.adapters.redis.state_store`, `aria.core.artifacts.store`, `aria.core.memory`, `aria.utils.logging` | external=`__future__`, `datetime`, `enum`, `pydantic`, `re`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-15-trust-envelope.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/trust/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-user-context-init-py"></a>
### File `src/aria/core/user_context/__init__.py`
- File Path: `src/aria/core/user_context/__init__.py`
- Role Summary: User Context Management for ARIA.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: No explicit imports detected (or dynamic/runtime imports only).
- Used By (Across Repo): `Docs/English/phases/phase-17-user-context.md` (string-path-ref); `Docs/English/phases/phase-18-matching.md` (string-module-ref); `Docs/English/phases/phase-20-cli-deployment-flags.md` (string-module-ref); `Docs/English/phases/phase-24-e2e-testing.md` (string-module-ref); `Docs/Persian/phases/phase-27-user-context.md` (string-path-ref); `Docs/Persian/phases/phase-28-matching.md` (string-module-ref); `Docs/Persian/phases/phase-30-cli-deployment-flags.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-user-context-feedback-collector-py"></a>
### File `src/aria/core/user_context/feedback_collector.py`
- File Path: `src/aria/core/user_context/feedback_collector.py`
- Role Summary: Feedback Collector for ARIA.
- Key Classes/Functions: classes=`FeedbackCollector`, `FeedbackEntry` | functions=`__init__`, `_save_feedback`, `_utcnow_naive`, `collect`, `detect_implicit_feedback`, `get_average_rating`, `get_feedback_collector`, `get_recent_feedback`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: user_id, rating, text, category, session_id, interaction_id, domain, task_type. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.user_context.storage` | external=`__future__`, `datetime`, `json`, `logging`, `pydantic`, `typing`, `uuid`
- Used By (Across Repo): `Docs/English/phases/phase-17-user-context.md` (string-path-ref); `Docs/Persian/phases/phase-27-user-context.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/routes/user_context.py` (from-import,string-module-ref); `tests/unit/user_context/test_feedback.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-user-context-manager-py"></a>
### File `src/aria/core/user_context/manager.py`
- File Path: `src/aria/core/user_context/manager.py`
- Role Summary: User Context Manager for ARIA.
- Key Classes/Functions: classes=`ContextNotLoadedError`, `UserContextManager` | functions=`__init__`, `_resolve_default_user_id`, `_utcnow_naive`, `end_session`, `get_context_for_prompt`, `get_domain_preference`, `get_loaded_context`, `get_or_create_session`, `get_recent_interactions`, `get_resume_text`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: user_id, storage, name, email, profile, key, value, domain. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config.settings`, `aria.core.user_context.schema`, `aria.core.user_context.storage` | external=`__future__`, `datetime`, `logging`, `typing`, `uuid`
- Used By (Across Repo): `Docs/English/phases/phase-17-user-context.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-27-user-context.md` (string-module-ref,string-path-ref); `scripts/e2e/run_resume_germany_apply_scenario.py` (from-import,string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/routes/jobs.py` (from-import,string-module-ref); `src/aria/api/routes/user_context.py` (from-import,string-module-ref); `src/aria/core/user_context/preference_learner.py` (from-import,string-module-ref); `src/aria/plugins/job_apply/service.py` (from-import,string-module-ref); `tests/integration/test_user_context_api.py` (import,string-module-ref); `tests/unit/user_context/test_manager.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-user-context-preference-learner-py"></a>
### File `src/aria/core/user_context/preference_learner.py`
- File Path: `src/aria/core/user_context/preference_learner.py`
- Role Summary: Preference Learner for ARIA.
- Key Classes/Functions: classes=`PreferenceLearner` | functions=`__init__`, `_analyze_domain_patterns`, `_analyze_response_preference`, `_analyze_score_threshold`, `analyze_and_suggest`, `apply_suggestions`, `learn_preferences`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: user_id, interactions, suggestions. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.user_context.manager`, `aria.core.user_context.storage` | external=`__future__`, `collections`, `logging`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-17-user-context.md` (string-path-ref); `Docs/Persian/phases/phase-27-user-context.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `tests/unit/user_context/test_preference_learner.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-user-context-profile-builder-py"></a>
### File `src/aria/core/user_context/profile_builder.py`
- File Path: `src/aria/core/user_context/profile_builder.py`
- Role Summary: Profile Builder for ARIA.
- Key Classes/Functions: classes=`ProfileBuilder` | functions=`__init__`, `_detect_section_header`, `_extract_contact`, `_extract_docx`, `_extract_education`, `_extract_experience`, `_extract_name`, `_extract_pdf`, `_extract_skills`, `_guess_headline`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: user_id, file_path, data, path, text, line, sections, full_text. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.user_context.schema` | external=`PyPDF2`, `__future__`, `docx`, `logging`, `pathlib`, `pypdfium2`, `re`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-17-user-context.md` (string-path-ref); `Docs/Persian/phases/phase-27-user-context.md` (string-path-ref); `scripts/e2e/run_resume_germany_apply_scenario.py` (from-import,string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/routes/user_context.py` (from-import,string-module-ref); `tests/unit/user_context/test_profile_builder.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-user-context-schema-py"></a>
### File `src/aria/core/user_context/schema.py`
- File Path: `src/aria/core/user_context/schema.py`
- Role Summary: User Context Schemas for ARIA.
- Key Classes/Functions: classes=`Certification`, `Education`, `Experience`, `InteractionRecord`, `JobPreferences`, `LanguageCode`, `LanguageSkill`, `Location` | functions=`__eq__`, `__hash__`, `_normalize_naive_utc`, `_utcnow_naive`, `add_message`, `defaults`, `duration_years`, `get_current_position`, `get_domain_pref`, `get_recent_messages` | enums=`LanguageCode`, `ProfileSource`, `RemotePreference`, `ResponseStyle`, `SkillLevel`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: value, other, n, user_id, domain, key, default, role. | outputs=Typed schemas/models used for validation and contracts.
- Dependencies: external=`__future__`, `datetime`, `dateutil`, `enum`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-17-user-context.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-18-matching.md` (string-module-ref); `Docs/English/phases/phase-23-component-tests.md` (string-module-ref); `Docs/Persian/phases/phase-27-user-context.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-28-matching.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/adapters/ml/adapter.py` (from-import,string-module-ref); `src/aria/api/routes/jobs.py` (from-import,string-module-ref); `src/aria/api/routes/user_context.py` (from-import,string-module-ref); `src/aria/core/matching/cover_letter.py` (from-import,string-module-ref); ... (+21 more)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-user-context-storage-py"></a>
### File `src/aria/core/user_context/storage.py`
- File Path: `src/aria/core/user_context/storage.py`
- Role Summary: Context Storage for ARIA.
- Key Classes/Functions: classes=`ContextStorage` | functions=`__init__`, `_get_lock`, `_read_json`, `_utcnow_naive`, `_write_json`, `cleanup_old_history`, `get_context_storage`, `load_identity`, `load_interactions`, `load_preferences`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: base_path, key, path, data, user_id, identity, profile, prefs. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config.settings`, `aria.core.user_context.schema` | external=`__future__`, `datetime`, `json`, `logging`, `pathlib`, `threading`
- Used By (Across Repo): `Docs/English/phases/phase-17-user-context.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-27-user-context.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/user_context/feedback_collector.py` (from-import,string-module-ref); `src/aria/core/user_context/manager.py` (from-import,string-module-ref); `src/aria/core/user_context/preference_learner.py` (from-import,string-module-ref); `tests/integration/test_user_context_api.py` (import,string-module-ref); `tests/unit/user_context/test_feedback.py` (from-import,import,string-module-ref); `tests/unit/user_context/test_manager.py` (from-import,string-module-ref); `tests/unit/user_context/test_preference_learner.py` (from-import,import,string-module-ref); ... (+1 more)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-voice-init-py"></a>
### File `src/aria/core/voice/__init__.py`
- File Path: `src/aria/core/voice/__init__.py`
- Role Summary: Package initializer: تنظیم namespace/export و wiring اولیه.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: No explicit imports detected (or dynamic/runtime imports only).
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.
- Parse Notes: `syntax_error: invalid non-printable character U+FEFF line=1`

<a id="file-src-aria-core-voice-stt-py"></a>
### File `src/aria/core/voice/stt.py`
- File Path: `src/aria/core/voice/stt.py`
- Role Summary: Persian Speech-to-Text using whisper-persian-v4.
- Key Classes/Functions: classes=`FastPersianSTT`, `PersianSTT` | functions=`__init__`, `get_stt`, `load`, `transcribe`, `transcribe_stream`, `unload`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: model_name, device, audio_path, audio_data, model_size. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `faster_whisper`, `librosa`, `logging`, `numpy`, `pathlib`, `torch`, `transformers`
- Used By (Across Repo): `CODEX_MASTER_PROMPT.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/routes/stt.py` (from-import,string-module-ref); `src/aria/core/llm/warmup.py` (from-import,string-module-ref); `src/aria/core/voice/__init__.py` (string-module-ref); `src/aria/ui/components/voice_input.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-warmup-init-py"></a>
### File `src/aria/core/warmup/__init__.py`
- File Path: `src/aria/core/warmup/__init__.py`
- Role Summary: Warm-up and readiness management for ARIA.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.warmup.manager`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/routes/warmup.py` (from-import,string-module-ref); `tests/unit/core/test_warmup.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-core-warmup-manager-py"></a>
### File `src/aria/core/warmup/manager.py`
- File Path: `src/aria/core/warmup/manager.py`
- Role Summary: Warm-up manager for ARIA backend readiness.
- Key Classes/Functions: classes=`WarmUpManager` | functions=`__init__`, `get_status`, `get_warmup_manager`, `run`, `set_ws_ready`, `start_run`, `state`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: ready, run_id. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.mcp.client`, `aria.core.resilience.checks`, `aria.observability.prometheus`, `aria.utils.logging` | external=`__future__`, `asyncio`, `datetime`, `time`, `typing`, `uuid`
- Used By (Across Repo): `Docs/Persian/QA/report/phase-01-context-understanding.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/warmup/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-decay-init-py"></a>
### File `src/aria/decay/__init__.py`
- File Path: `src/aria/decay/__init__.py`
- Role Summary: Knowledge Decay & Forgetting System for ARIA.
- Key Classes/Functions: classes=`KnowledgeDecayManager` | functions=`__init__`, `get_knowledge_decay_manager`, `process_decay_signal`, `process_forgetting_trigger`, `process_relearning`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: unit, signal, context, trigger. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.decay.decay`, `aria.decay.forgetting`, `aria.decay.quarantine`, `aria.decay.relearning`, `aria.decay.schema`, `aria.utils.logging` | external=`__future__`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `tests/unit/core/test_knowledge_decay.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-decay-decay-py"></a>
### File `src/aria/decay/decay.py`
- File Path: `src/aria/decay/decay.py`
- Role Summary: Decay engine — applies confidence decay to knowledge units.
- Key Classes/Functions: classes=`DecayEngine` | functions=`apply_decay`, `check_time_decay`, `get_decay_engine`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: unit, signal, context, max_age_days. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.decay.schema`, `aria.utils.logging` | external=`__future__`, `datetime`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/decay/__init__.py` (from-import,string-module-ref); `tests/unit/core/test_knowledge_decay.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-decay-forgetting-py"></a>
### File `src/aria/decay/forgetting.py`
- File Path: `src/aria/decay/forgetting.py`
- Role Summary: Forgetting engine — executes forgetting actions for deprecated knowledge.
- Key Classes/Functions: classes=`ForgettingEngine` | functions=`_log_forgetting`, `check_trigger`, `compute_forgetting_completeness`, `forget`, `get_forgetting_engine`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: unit, trigger, context, units, forgotten_ids. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.decay.schema`, `aria.utils.audit`, `aria.utils.logging` | external=`__future__`, `datetime`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/decay/__init__.py` (from-import,string-module-ref); `tests/unit/core/test_knowledge_decay.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-decay-quarantine-py"></a>
### File `src/aria/decay/quarantine.py`
- File Path: `src/aria/decay/quarantine.py`
- Role Summary: Quarantine manager — blocks auto-execution of low-confidence knowledge.
- Key Classes/Functions: classes=`QuarantineManager` | functions=`allow_hitl_execution`, `check_quarantine`, `get_quarantine_manager`, `is_auto_executable`, `quarantine`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: unit. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.decay.schema` | external=`__future__`, `datetime`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/decay/__init__.py` (from-import,string-module-ref); `tests/governance/test_governance.py` (from-import,string-module-ref); `tests/unit/core/test_knowledge_decay.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-decay-relearning-py"></a>
### File `src/aria/decay/relearning.py`
- File Path: `src/aria/decay/relearning.py`
- Role Summary: Re-learning gate — checks eligibility and starts re-learning.
- Key Classes/Functions: classes=`RelearningGate` | functions=`check_eligibility`, `get_relearning_gate`, `start_relearning`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: unit, context. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.decay.schema` | external=`__future__`, `datetime`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/decay/__init__.py` (from-import,string-module-ref); `tests/governance/test_governance.py` (from-import,string-module-ref); `tests/unit/core/test_knowledge_decay.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-decay-schema-py"></a>
### File `src/aria/decay/schema.py`
- File Path: `src/aria/decay/schema.py`
- Role Summary: Knowledge Decay schema — categories, states, rules.
- Key Classes/Functions: classes=`DecayRule`, `DecaySignal`, `ForgettingPolicy`, `ForgettingTrigger`, `KnowledgeCategory`, `KnowledgeState`, `KnowledgeUnit` | enums=`DecaySignal`, `ForgettingTrigger`, `KnowledgeCategory`, `KnowledgeState`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Typed schemas/models used for validation and contracts.
- Dependencies: external=`__future__`, `datetime`, `enum`, `pydantic`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/decay/__init__.py` (from-import,string-module-ref); `src/aria/decay/decay.py` (from-import,string-module-ref); `src/aria/decay/forgetting.py` (from-import,string-module-ref); `src/aria/decay/quarantine.py` (from-import,string-module-ref); `src/aria/decay/relearning.py` (from-import,string-module-ref); `tests/governance/test_governance.py` (from-import,string-module-ref); `tests/unit/core/test_knowledge_decay.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-events-bus-init-py"></a>
### File `src/aria/events/bus/__init__.py`
- File Path: `src/aria/events/bus/__init__.py`
- Role Summary: Event bus package.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.events.bus.factory`, `aria.events.bus.inmemory`, `aria.events.bus.interface`, `aria.events.bus.redis_streams`
- Used By (Across Repo): `Docs/Persian/phases/phase-12-completion.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-13-observability.md` (string-module-ref); `Docs/Persian/phases/phase-15-trust-envelope.md` (string-module-ref); `Docs/Persian/phases/phase-16-etac.md` (string-module-ref); `scripts/e2e/run_windows_real_world_scenarios.py` (from-import,string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/websocket/server.py` (from-import,string-module-ref); `src/aria/core/learning/engine.py` (from-import,string-module-ref); `src/aria/utils/events.py` (from-import,string-module-ref); `tests/integration/test_mcp_ws_gating.py` (from-import,string-module-ref); ... (+1 more)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-events-bus-factory-py"></a>
### File `src/aria/events/bus/factory.py`
- File Path: `src/aria/events/bus/factory.py`
- Role Summary: Event bus factory.
- Key Classes/Functions: classes=`KafkaEventBusAdapter` | functions=`__init__`, `close_event_bus`, `connect`, `create_event_bus`, `disconnect`, `get_event_bus`, `publish`, `subscribe`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: kafka_bus, event, retries, topics, handler, group_id. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.adapters.kafka.event_bus`, `aria.config`, `aria.core.resilience.infra_autostart`, `aria.events.bus.inmemory`, `aria.events.bus.interface`, `aria.events.bus.redis_streams` | external=`__future__`, `asyncio`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-12-completion.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/events/bus/__init__.py` (from-import,string-module-ref); `tests/unit/events/test_factory.py` (import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-events-bus-inmemory-py"></a>
### File `src/aria/events/bus/inmemory.py`
- File Path: `src/aria/events/bus/inmemory.py`
- Role Summary: In-memory event bus implementation.
- Key Classes/Functions: classes=`InMemoryEventBus` | functions=`__init__`, `_drain`, `connect`, `disconnect`, `publish`, `subscribe`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: event, retries, topics, handler, group_id, topic. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.events.bus.interface`, `aria.models.events`, `aria.utils.logging` | external=`__future__`, `asyncio`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-12-completion.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/events/bus/__init__.py` (from-import,string-module-ref); `src/aria/events/bus/factory.py` (from-import,string-module-ref); `tests/unit/events/test_event_bus.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: Context consistency-sensitive.

<a id="file-src-aria-events-bus-interface-py"></a>
### File `src/aria/events/bus/interface.py`
- File Path: `src/aria/events/bus/interface.py`
- Role Summary: Event bus interface.
- Key Classes/Functions: classes=`EventBus` | functions=`connect`, `disconnect`, `publish`, `subscribe`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: event, retries, topics, handler, group_id. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.models.events` | external=`__future__`, `abc`, `collections`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-12-completion.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/events/bus/__init__.py` (from-import,string-module-ref); `src/aria/events/bus/factory.py` (from-import,string-module-ref); `src/aria/events/bus/inmemory.py` (from-import,string-module-ref); `src/aria/events/bus/redis_streams.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-events-bus-redis-streams-py"></a>
### File `src/aria/events/bus/redis_streams.py`
- File Path: `src/aria/events/bus/redis_streams.py`
- Role Summary: Redis Streams event bus implementation.
- Key Classes/Functions: classes=`RedisStreamsEventBus` | functions=`__init__`, `_consume`, `_ensure_group`, `_send_to_dlq`, `connect`, `disconnect`, `publish`, `subscribe`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: event, retries, topics, handler, group_id, stream, group, consumer. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.events.bus.interface`, `aria.models.events`, `aria.utils.logging` | external=`__future__`, `asyncio`, `redis`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-12-completion.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/events/bus/__init__.py` (from-import,string-module-ref); `src/aria/events/bus/factory.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state drift، lock conflict، mismatch after restart.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: Coordination/storage-critical; race/consistency risk.

<a id="file-src-aria-failures-init-py"></a>
### File `src/aria/failures/__init__.py`
- File Path: `src/aria/failures/__init__.py`
- Role Summary: Failure Taxonomy System for ARIA.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.failures.analyzer`, `aria.failures.classifier`, `aria.failures.clusterer`, `aria.failures.patterns`, `aria.failures.store` | external=`__future__`
- Used By (Across Repo): `Docs/Persian/phases/phase-19-failure-taxonomy.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-20-teacher-feedback.md` (string-module-ref); `Docs/Persian/phases/phase-29-mcp-plugins-learning-guardrails.md` (string-module-ref); `Docs/Persian/phases/phase-31-brain-hand-contract.md` (string-module-ref); `Docs/Persian/phases/phase-35-e2e-prr.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/routes/failures.py` (from-import,string-module-ref); `src/aria/core/hand/executor.py` (from-import,string-module-ref); `src/aria/core/hand/windows/reliability.py` (from-import,string-module-ref); `src/aria/core/learning/guardrails.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-failures-analyzer-py"></a>
### File `src/aria/failures/analyzer.py`
- File Path: `src/aria/failures/analyzer.py`
- Role Summary: Failure analyzer — coordinates classification, clustering, and patterns.
- Key Classes/Functions: classes=`FailureAnalysisReport`, `FailureAnalyzer` | functions=`__init__`, `_health`, `_make_suggestions`, `analyze`, `get_analyzer`, `record_failure`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: error_message, error_type, stack_trace, context, component, hours, clusters, patterns. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.artifacts.schemas.failure`, `aria.failures.classifier`, `aria.failures.clusterer`, `aria.failures.patterns`, `aria.failures.store`, `aria.utils.logging` | external=`__future__`, `datetime`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-19-failure-taxonomy.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/routes/failures.py` (from-import,string-module-ref); `src/aria/failures/__init__.py` (from-import,string-module-ref); `tests/unit/core/test_failures.py` (from-import,import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-failures-classifier-py"></a>
### File `src/aria/failures/classifier.py`
- File Path: `src/aria/failures/classifier.py`
- Role Summary: Rule-based failure classifier (no ML, deterministic).
- Key Classes/Functions: classes=`FailureClassifier` | functions=`_detect_category`, `_detect_severity`, `_detect_source`, `classify`, `classify_failure`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: error_message, error_type, stack_trace, context, component, text, msg, category. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.artifacts.schemas.failure`, `aria.utils.logging` | external=`__future__`, `hashlib`, `re`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-19-failure-taxonomy.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/routes/failures.py` (from-import,string-module-ref); `src/aria/failures/__init__.py` (from-import,string-module-ref); `src/aria/failures/analyzer.py` (from-import,string-module-ref); `tests/unit/core/test_failures.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-failures-clusterer-py"></a>
### File `src/aria/failures/clusterer.py`
- File Path: `src/aria/failures/clusterer.py`
- Role Summary: Fingerprint-based failure clusterer.
- Key Classes/Functions: classes=`FailureClusterer` | functions=`__init__`, `_build_cluster`, `cluster_recent`, `get_cluster`, `get_clusterer`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: hours, min_size, cluster_id, sig, recs. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.artifacts.schemas.failure`, `aria.failures.store`, `aria.utils.logging` | external=`__future__`, `datetime`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-19-failure-taxonomy.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/failures/__init__.py` (from-import,string-module-ref); `src/aria/failures/analyzer.py` (from-import,string-module-ref); `src/aria/failures/patterns.py` (from-import,string-module-ref); `tests/unit/core/test_failures.py` (from-import,import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-failures-patterns-py"></a>
### File `src/aria/failures/patterns.py`
- File Path: `src/aria/failures/patterns.py`
- Role Summary: Failure pattern detector — spikes, recurring, cascades, degradation.
- Key Classes/Functions: classes=`ConfidenceLevel`, `DetectedPattern`, `PatternDetector`, `PatternType`, `RootCauseSuggestion` | functions=`__init__`, `_detect_cascades`, `_detect_component_specific`, `_detect_degradation`, `_detect_recurring`, `_detect_spikes`, `_detect_time_based`, `detect_patterns`, `get_pattern` | enums=`ConfidenceLevel`, `PatternType`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: hours, pid, records, clusters. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.artifacts.schemas.failure`, `aria.failures.clusterer`, `aria.failures.store`, `aria.utils.logging` | external=`__future__`, `datetime`, `enum`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-19-failure-taxonomy.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/failures/__init__.py` (from-import,string-module-ref); `src/aria/failures/analyzer.py` (from-import,string-module-ref); `tests/unit/core/test_failures.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-failures-store-py"></a>
### File `src/aria/failures/store.py`
- File Path: `src/aria/failures/store.py`
- Role Summary: In-memory failure store with indexing.
- Key Classes/Functions: classes=`FailureStore` | functions=`__init__`, `_cleanup`, `count_by_signature`, `get`, `get_by_category`, `get_by_signature`, `get_by_source`, `get_failure_store`, `get_for_trace`, `get_recent`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: max_records, retention_hours, record, failure_id, sig, cat, since, src. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.artifacts.schemas.failure`, `aria.utils.logging` | external=`__future__`, `collections`, `datetime`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-19-failure-taxonomy.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/failures/__init__.py` (from-import,string-module-ref); `src/aria/failures/analyzer.py` (from-import,string-module-ref); `src/aria/failures/clusterer.py` (from-import,string-module-ref); `src/aria/failures/patterns.py` (from-import,string-module-ref); `tests/unit/core/test_failures.py` (from-import,import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-governance-init-py"></a>
### File `src/aria/governance/__init__.py`
- File Path: `src/aria/governance/__init__.py`
- Role Summary: Data Governance & Compliance for ARIA.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.governance.compliance`, `aria.governance.deletion`, `aria.governance.retention`, `aria.governance.schema`, `aria.governance.user_controls` | external=`__future__`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/governance/data_controls.py` (from-import,string-module-ref); `src/aria/ui/api/data_controls.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-governance-compliance-py"></a>
### File `src/aria/governance/compliance.py`
- File Path: `src/aria/governance/compliance.py`
- Role Summary: GDPR-style compliance mapping.
- Key Classes/Functions: classes=`ComplianceMapper` | functions=`get_all`, `get_compliance_mapper`, `get_components_needed`, `get_for_article`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: article. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/governance/__init__.py` (from-import,string-module-ref); `tests/unit/core/test_governance.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-governance-data-controls-py"></a>
### File `src/aria/governance/data_controls.py`
- File Path: `src/aria/governance/data_controls.py`
- Role Summary: Data transparency controls for the UI layer.
- Key Classes/Functions: classes=`DataTransparencyAPI` | functions=`_describe`, `delete_category`, `get_data_categories`, `get_data_transparency_api`, `reset_skills`, `revoke_access`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: user_id, category_id, cat. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.governance`, `aria.governance.schema`, `aria.utils.logging` | external=`__future__`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-governance-deletion-py"></a>
### File `src/aria/governance/deletion.py`
- File Path: `src/aria/governance/deletion.py`
- Role Summary: Deletion engine -- hard, logical, redaction.
- Key Classes/Functions: classes=`DeletionEngine` | functions=`__init__`, `_hard_delete`, `_logical_delete`, `_redact`, `delete_data`, `get_deletion_engine`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: category, data_ids, trigger, operator, context. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.governance.schema`, `aria.utils.audit`, `aria.utils.logging` | external=`__future__`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/governance/__init__.py` (from-import,string-module-ref); `src/aria/governance/user_controls.py` (from-import,string-module-ref); `tests/unit/core/test_governance.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-governance-retention-py"></a>
### File `src/aria/governance/retention.py`
- File Path: `src/aria/governance/retention.py`
- Role Summary: Retention manager — tracks windows and triggers deletion.
- Key Classes/Functions: classes=`RetentionManager` | functions=`check_expiry`, `get_retention_manager`, `get_triggers`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: category, created_at, context. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.governance.schema` | external=`__future__`, `datetime`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/governance/__init__.py` (from-import,string-module-ref); `tests/unit/core/test_governance.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-governance-schema-py"></a>
### File `src/aria/governance/schema.py`
- File Path: `src/aria/governance/schema.py`
- Role Summary: Data Governance schema — categories, retention, deletion.
- Key Classes/Functions: classes=`DataCategory`, `DeletionRecord`, `DeletionType`, `RetentionPolicy` | enums=`DataCategory`, `DeletionType`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Typed schemas/models used for validation and contracts.
- Dependencies: external=`__future__`, `datetime`, `enum`, `pydantic`, `typing`, `uuid`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/governance/__init__.py` (from-import,string-module-ref); `src/aria/governance/data_controls.py` (from-import,string-module-ref); `src/aria/governance/deletion.py` (from-import,string-module-ref); `src/aria/governance/retention.py` (from-import,string-module-ref); `src/aria/governance/user_controls.py` (from-import,string-module-ref); `src/aria/ui/api/data_controls.py` (from-import,string-module-ref); `tests/unit/core/test_governance.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-governance-user-controls-py"></a>
### File `src/aria/governance/user_controls.py`
- File Path: `src/aria/governance/user_controls.py`
- Role Summary: User rights and data controls.
- Key Classes/Functions: classes=`UserDataControls` | functions=`__init__`, `get_user_data_controls`, `purge_memory`, `request_deletion`, `revoke_credentials`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: deletion_engine, user_id, categories. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.governance.deletion`, `aria.governance.schema` | external=`__future__`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/governance/__init__.py` (from-import,string-module-ref); `tests/unit/core/test_governance.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-hitl-init-py"></a>
### File `src/aria/hitl/__init__.py`
- File Path: `src/aria/hitl/__init__.py`
- Role Summary: HITL (Human-in-the-Loop) package.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: No explicit imports detected (or dynamic/runtime imports only).
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Human-approval critical path.

<a id="file-src-aria-hitl-timeout-worker-py"></a>
### File `src/aria/hitl/timeout_worker.py`
- File Path: `src/aria/hitl/timeout_worker.py`
- Role Summary: Background worker that enforces HITL timeout.
- Key Classes/Functions: functions=`_enforce_expired_hitl`, `_run_timeout_loop`, `start_hitl_timeout_worker`, `stop_hitl_timeout_worker`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: session_id. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.adapters.redis`, `aria.models.events`, `aria.utils.events`, `aria.utils.logging` | external=`__future__`, `asyncio`, `datetime`, `time`, `typing`
- Used By (Across Repo): `Docs/Persian/QA/report/brain-hitl-hardening.md` (string-path-ref); `Docs/Persian/QA/report/master-execution-context.md` (string-path-ref); `Docs/Persian/QA/report/phase-02-concurrency-audit.md` (string-path-ref); `Docs/Persian/QA/report/phase-02-context-understanding.md` (string-path-ref); `Docs/Persian/QA/report/phase-02-emit-integrity.md` (string-path-ref); `Docs/Persian/QA/report/phase-02-hitl-lifecycle.md` (string-path-ref); `Docs/Persian/QA/report/phase-02-race-matrix.md` (string-path-ref); `Docs/Persian/QA/report/phase-02-state-diagram.md` (string-path-ref); `Docs/Persian/QA/report/phase-02-timeout-enforcement.md` (string-path-ref); `Docs/Persian/QA/report/phase-03-code-evidence.txt` (string-path-ref); ... (+4 more)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Timeout-critical; orphan/stuck run risk.; Human-approval critical path.

<a id="file-src-aria-inspector-init-py"></a>
### File `src/aria/inspector/__init__.py`
- File Path: `src/aria/inspector/__init__.py`
- Role Summary: Why NOT? Inspector for ARIA.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.inspector.inspector`, `aria.inspector.response` | external=`__future__`
- Used By (Across Repo): `Docs/Persian/phases/phase-17-why-not-inspector.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-18-deterministic-replay.md` (string-module-ref); `Docs/Persian/phases/phase-25-ui-integration.md` (string-module-ref); `Docs/Persian/phases/phase-31-brain-hand-contract.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/routes/inspector.py` (from-import,string-module-ref); `src/aria/core/hand/executor.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-inspector-inspector-py"></a>
### File `src/aria/inspector/inspector.py`
- File Path: `src/aria/inspector/inspector.py`
- Role Summary: Why NOT? Inspector core — aggregates reasons from all sources.
- Key Classes/Functions: classes=`WhyNotInspector` | functions=`__init__`, `_action_to_tool`, `_collect_etac_reasons`, `_collect_safety_reasons`, `_collect_skill_reasons`, `_collect_trust_reasons`, `_generate_suggestions`, `_map_constraint`, `_suggestions_for`, `get_inspector`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: action, trace_id, step_id, intent_id, response, reason, ct. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.artifacts.store`, `aria.core.trust.envelope`, `aria.inspector.response`, `aria.routing.records`, `aria.utils.logging` | external=`__future__`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-17-why-not-inspector.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/inspector/__init__.py` (from-import,string-module-ref); `tests/unit/core/test_inspector.py` (from-import,import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-inspector-response-py"></a>
### File `src/aria/inspector/response.py`
- File Path: `src/aria/inspector/response.py`
- Role Summary: Why NOT? response schema — structured explanations.
- Key Classes/Functions: classes=`NotReason`, `ReasonType`, `Severity`, `Suggestion`, `WhyNotResponse` | functions=`__str__`, `add_reason`, `add_suggestion`, `generate_summary`, `to_display_dict` | enums=`ReasonType`, `Severity`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: reason, suggestion. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `datetime`, `enum`, `pydantic`, `typing`, `uuid`
- Used By (Across Repo): `Docs/Persian/phases/phase-17-why-not-inspector.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/inspector/__init__.py` (from-import,string-module-ref); `src/aria/inspector/inspector.py` (from-import,string-module-ref); `tests/unit/core/test_inspector.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-observability-init-py"></a>
### File `src/aria/observability/__init__.py`
- File Path: `src/aria/observability/__init__.py`
- Role Summary: ARIA Observability: metrics, tracing, latency budgets, SLO, Windows signals.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: No explicit imports detected (or dynamic/runtime imports only).
- Used By (Across Repo): `Docs/Persian/phases/phase-13-observability.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-observability-latency-init-py"></a>
### File `src/aria/observability/latency/__init__.py`
- File Path: `src/aria/observability/latency/__init__.py`
- Role Summary: Latency Budget System for ARIA.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.observability.latency.budget`, `aria.observability.latency.config`, `aria.observability.latency.tracker` | external=`__future__`
- Used By (Across Repo): `Docs/Persian/phases/phase-13-observability.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/routes/latency.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-observability-latency-budget-py"></a>
### File `src/aria/observability/latency/budget.py`
- File Path: `src/aria/observability/latency/budget.py`
- Role Summary: Latency budget models.
- Key Classes/Functions: classes=`BudgetDecision`, `BudgetStatus`, `LatencyBudget`, `StepBudget` | functions=`add_step`, `complete`, `consumption_percent`, `current_step`, `elapsed_ms`, `get_status`, `redistribute_budget`, `remaining_ms`, `request_extension`, `start` | enums=`BudgetDecision`, `BudgetStatus`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: step_id, step_name, capability, budget_ms, extra_ms. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `datetime`, `enum`, `pydantic`, `typing`, `uuid`
- Used By (Across Repo): `Docs/Persian/phases/phase-13-observability.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/observability/latency/__init__.py` (from-import,string-module-ref); `src/aria/observability/latency/tracker.py` (from-import,string-module-ref); `tests/unit/observability/test_latency_budget.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-observability-latency-config-py"></a>
### File `src/aria/observability/latency/config.py`
- File Path: `src/aria/observability/latency/config.py`
- Role Summary: Default latency budget configurations.
- Key Classes/Functions: functions=`load_budget_config`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: config_path. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `pathlib`, `typing`, `yaml`
- Used By (Across Repo): `Docs/Persian/phases/phase-13-observability.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/observability/latency/__init__.py` (from-import,string-module-ref); `src/aria/observability/latency/tracker.py` (from-import,string-module-ref); `tests/unit/observability/test_latency_budget.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-observability-latency-tracker-py"></a>
### File `src/aria/observability/latency/tracker.py`
- File Path: `src/aria/observability/latency/tracker.py`
- Role Summary: Budget tracker — manages latency budgets for task executions.
- Key Classes/Functions: classes=`BudgetTracker` | functions=`__init__`, `_get_step_budget`, `_make_decision`, `complete_budget`, `complete_step`, `create_budget`, `get_all_active_budgets`, `get_budget`, `get_budget_tracker`, `start_step`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: trace_id, task_name, domain, steps, step_id, capability, config, budget. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.observability.latency.budget`, `aria.observability.latency.config`, `aria.utils.logging` | external=`__future__`, `typing`, `uuid`
- Used By (Across Repo): `Docs/Persian/phases/phase-13-observability.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/observability/latency/__init__.py` (from-import,string-module-ref); `tests/unit/observability/test_latency_budget.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-observability-prometheus-py"></a>
### File `src/aria/observability/prometheus.py`
- File Path: `src/aria/observability/prometheus.py`
- Role Summary: Prometheus metrics for ARIA.
- Key Classes/Functions: functions=`generate_metrics`, `record_error`, `record_model_inference`, `record_safety_block`, `record_safety_hitl`, `record_step_executed`, `record_task_completed`, `record_task_started`, `setup_info`, `update_active_sessions`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: domain, duration_seconds, success, capability, model, role, input_tokens, output_tokens. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.utils.logging` | external=`__future__`, `aria`, `os`, `prometheus_client`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/main.py` (from-import,string-module-ref); `src/aria/core/warmup/manager.py` (from-import,string-module-ref); `src/aria/testing/prr/runner.py` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-observability-slo-init-py"></a>
### File `src/aria/observability/slo/__init__.py`
- File Path: `src/aria/observability/slo/__init__.py`
- Role Summary: SLO (Service Level Objective) management for ARIA.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.observability.slo.allocator`, `aria.observability.slo.definition`, `aria.observability.slo.enforcer` | external=`__future__`
- Used By (Across Repo): `Docs/Persian/phases/phase-13-observability.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/testing/prr/runner.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-observability-slo-allocator-py"></a>
### File `src/aria/observability/slo/allocator.py`
- File Path: `src/aria/observability/slo/allocator.py`
- Role Summary: Budget allocator — distributes SLO budgets across operations.
- Key Classes/Functions: classes=`AllocationStrategy`, `BudgetAllocator` | functions=`__init__`, `allocate_for_task`, `can_afford_operation`, `complete_allocation`, `consume_budget`, `get_remaining_budget`, `rebalance` | enums=`AllocationStrategy`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: strategy, trace_id, task_type, steps, service, consumed_ms, estimated_ms. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.observability.slo.definition`, `aria.utils.logging` | external=`__future__`, `enum`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-13-observability.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/observability/slo/__init__.py` (from-import,string-module-ref); `src/aria/observability/slo/enforcer.py` (from-import,string-module-ref); `tests/unit/observability/test_slo.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-observability-slo-definition-py"></a>
### File `src/aria/observability/slo/definition.py`
- File Path: `src/aria/observability/slo/definition.py`
- Role Summary: SLO definition models.
- Key Classes/Functions: classes=`Percentile`, `SLOBudget`, `SLOTarget`, `SLOType`, `ServiceSLO`, `UserFacingSLO` | functions=`allocate_budgets`, `can_afford`, `check`, `consume`, `consumption_percent`, `get_budget`, `remaining_ms`, `total_budget_ms` | enums=`Percentile`, `SLOType`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: value, ms, parent_budget_ms. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `enum`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-13-observability.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/observability/slo/__init__.py` (from-import,string-module-ref); `src/aria/observability/slo/allocator.py` (from-import,string-module-ref); `src/aria/observability/slo/enforcer.py` (from-import,string-module-ref); `tests/unit/observability/test_slo.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-observability-slo-enforcer-py"></a>
### File `src/aria/observability/slo/enforcer.py`
- File Path: `src/aria/observability/slo/enforcer.py`
- Role Summary: SLO enforcer — enforces SLO compliance during execution.
- Key Classes/Functions: classes=`SLOEnforcer`, `Violation`, `ViolationHandler`, `ViolationType` | functions=`__init__`, `can_proceed`, `complete_task`, `get_percentile_latency`, `get_violation_count`, `handle`, `record_operation`, `request_rebalance`, `start_task` | enums=`ViolationType`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: violation, slo_id, service, trace_id, task_type, steps, estimated_ms, actual_ms. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.observability.slo.allocator`, `aria.observability.slo.definition`, `aria.utils.logging` | external=`__future__`, `datetime`, `enum`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-13-observability.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/observability/slo/__init__.py` (from-import,string-module-ref); `tests/unit/observability/test_slo.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-observability-windows-init-py"></a>
### File `src/aria/observability/windows/__init__.py`
- File Path: `src/aria/observability/windows/__init__.py`
- Role Summary: Windows-specific observability for ARIA.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.observability.windows.collector`, `aria.observability.windows.signals` | external=`__future__`
- Used By (Across Repo): `Docs/Persian/phases/phase-13-observability.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-observability-windows-collector-py"></a>
### File `src/aria/observability/windows/collector.py`
- File Path: `src/aria/observability/windows/collector.py`
- Role Summary: Windows signal collector — aggregates signals for analysis.
- Key Classes/Functions: classes=`WindowsSignalCollector` | functions=`__init__`, `_cleanup`, `add`, `analyze_trace`, `get_by_level`, `get_errors`, `get_for_trace`, `get_summary`, `get_warnings`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: retention_minutes, signal, trace_id, level. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.observability.windows.signals` | external=`__future__`, `collections`, `datetime`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-13-observability.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/observability/windows/__init__.py` (from-import,string-module-ref); `tests/unit/observability/test_windows_signals.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-observability-windows-metrics-py"></a>
### File `src/aria/observability/windows/metrics.py`
- File Path: `src/aria/observability/windows/metrics.py`
- Role Summary: Prometheus metrics for Windows observability (optional dependency).
- Key Classes/Functions: functions=`record_uiref_resolution`, `record_unexpected_dialog`, `record_window_not_found`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: success, locator_type, duration_seconds, confidence, search_method, dialog_type. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.utils.logging` | external=`__future__`, `prometheus_client`
- Used By (Across Repo): `Docs/Persian/phases/phase-13-observability.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/hand/windows/uiref_resolver.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-observability-windows-signals-py"></a>
### File `src/aria/observability/windows/signals.py`
- File Path: `src/aria/observability/windows/signals.py`
- Role Summary: Windows observability signal definitions and emission.
- Key Classes/Functions: classes=`SignalCategory`, `SignalLevel`, `WindowsSignal` | functions=`emit_signal`, `signal_uiref_resolution_failed`, `signal_unexpected_dialog`, `signal_window_not_found` | enums=`SignalCategory`, `SignalLevel`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: signal_type, message, uiref_id, attempted_locators, window_title, process_name, dialog_title, dialog_type. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.utils.logging` | external=`__future__`, `datetime`, `enum`, `pydantic`, `typing`, `uuid`
- Used By (Across Repo): `Docs/Persian/phases/phase-13-observability.md` (string-path-ref); `Docs/Persian/phases/phase-31-brain-hand-contract.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/hand/windows/action_executor.py` (from-import,string-module-ref); `src/aria/core/hand/windows/state_manager.py` (from-import,string-module-ref); `src/aria/core/hand/windows/uiref_resolver.py` (from-import,string-module-ref); `src/aria/observability/windows/__init__.py` (from-import,string-module-ref); `src/aria/observability/windows/collector.py` (from-import,string-module-ref); `tests/unit/observability/test_windows_signals.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ownership-init-py"></a>
### File `src/aria/ownership/__init__.py`
- File Path: `src/aria/ownership/__init__.py`
- Role Summary: Failure Ownership Model for ARIA.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.ownership.messaging`, `aria.ownership.recovery`, `aria.ownership.resolver`, `aria.ownership.schema` | external=`__future__`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ownership-manager-py"></a>
### File `src/aria/ownership/manager.py`
- File Path: `src/aria/ownership/manager.py`
- Role Summary: Failure Ownership Manager - Integration class.
- Key Classes/Functions: classes=`FailureOwnershipManager` | functions=`__init__`, `get_failure_ownership_manager`, `process_failure`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: resolver, recovery, messenger, error, context. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.ownership.messaging`, `aria.ownership.recovery`, `aria.ownership.resolver`, `aria.ownership.schema`, `aria.utils.audit`, `aria.utils.logging` | external=`__future__`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ownership-messaging-py"></a>
### File `src/aria/ownership/messaging.py`
- File Path: `src/aria/ownership/messaging.py`
- Role Summary: User-facing failure messages — non-technical, non-defensive.
- Key Classes/Functions: classes=`FailureMessenger` | functions=`_sanitize`, `generate`, `get_failure_messenger`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: owner, context, msg. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.ownership.schema` | external=`__future__`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/ownership/__init__.py` (from-import,string-module-ref); `src/aria/ownership/manager.py` (from-import,string-module-ref); `tests/unit/core/test_ownership.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ownership-recovery-py"></a>
### File `src/aria/ownership/recovery.py`
- File Path: `src/aria/ownership/recovery.py`
- Role Summary: Recovery Handler — executes recovery based on ownership strategy.
- Key Classes/Functions: classes=`RecoveryHandler` | functions=`_ask_correction`, `_block_and_fix`, `_downgrade`, `_no_recovery`, `_replan`, `_resume`, `_retry`, `attempt`, `get_recovery_handler`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: record, context, ctx. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.trust`, `aria.ownership.schema`, `aria.utils.logging` | external=`__future__`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/ownership/__init__.py` (from-import,string-module-ref); `src/aria/ownership/manager.py` (from-import,string-module-ref); `tests/unit/core/test_ownership.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ownership-resolver-py"></a>
### File `src/aria/ownership/resolver.py`
- File Path: `src/aria/ownership/resolver.py`
- Role Summary: Ownership Resolver — assigns ownership at failure detection time.
- Key Classes/Functions: classes=`OwnershipResolver` | functions=`_determine_owner`, `_make_user_message`, `_secondary_contributors`, `get_ownership_resolver`, `resolve`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: failure, context, ctx, owner. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.artifacts.schemas.failure`, `aria.ownership.schema`, `aria.utils.logging` | external=`__future__`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/ownership/__init__.py` (from-import,string-module-ref); `src/aria/ownership/manager.py` (from-import,string-module-ref); `tests/unit/core/test_ownership.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ownership-schema-py"></a>
### File `src/aria/ownership/schema.py`
- File Path: `src/aria/ownership/schema.py`
- Role Summary: Failure Ownership Schema — layers, records, recovery strategies.
- Key Classes/Functions: classes=`OwnershipLayer`, `OwnershipMatrixEntry`, `OwnershipRecord`, `RecoveryStrategy` | enums=`OwnershipLayer`, `RecoveryStrategy`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Typed schemas/models used for validation and contracts.
- Dependencies: external=`__future__`, `datetime`, `enum`, `pydantic`, `typing`, `uuid`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/ownership/__init__.py` (from-import,string-module-ref); `src/aria/ownership/manager.py` (from-import,string-module-ref); `src/aria/ownership/messaging.py` (from-import,string-module-ref); `src/aria/ownership/recovery.py` (from-import,string-module-ref); `src/aria/ownership/resolver.py` (from-import,string-module-ref); `tests/unit/core/test_ownership.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-plugins-init-py"></a>
### File `src/aria/plugins/__init__.py`
- File Path: `src/aria/plugins/__init__.py`
- Role Summary: Domain plugin registry.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.plugins.cursor`, `aria.plugins.desktop`, `aria.plugins.job_apply`
- Used By (Across Repo): `scripts/ci/check-ui-imports.py` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/cli/commands/plugin.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-plugins-cursor-init-py"></a>
### File `src/aria/plugins/cursor/__init__.py`
- File Path: `src/aria/plugins/cursor/__init__.py`
- Role Summary: Cursor plugin package.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.plugins.cursor.plugin`
- Used By (Across Repo): `Docs/English/phases/phase-19-mcp-plugins-safeguards.md` (string-path-ref); `Docs/Persian/phases/phase-29-mcp-plugins-learning-guardrails.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/router/task_router.py` (from-import,string-module-ref); `src/aria/plugins/__init__.py` (from-import,string-module-ref); `tests/unit/plugins/test_cursor.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-plugins-cursor-plugin-py"></a>
### File `src/aria/plugins/cursor/plugin.py`
- File Path: `src/aria/plugins/cursor/plugin.py`
- Role Summary: Cursor plugin for IDE-focused automation through MCP.
- Key Classes/Functions: classes=`CursorPlugin` | functions=`__init__`, `execute`, `get_brain_tools`, `initialize`, `register_plugin`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: mcp_client, server_command, capability, parameters, context. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.mcp`, `aria.routing`, `aria.utils.logging` | external=`__future__`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-19-mcp-plugins-safeguards.md` (string-path-ref); `Docs/Persian/phases/phase-29-mcp-plugins-learning-guardrails.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/plugins/cursor/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-plugins-desktop-init-py"></a>
### File `src/aria/plugins/desktop/__init__.py`
- File Path: `src/aria/plugins/desktop/__init__.py`
- Role Summary: Desktop plugin package.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.plugins.desktop.plugin`
- Used By (Across Repo): `Docs/English/phases/phase-19-mcp-plugins-safeguards.md` (string-path-ref); `Docs/Persian/phases/phase-29-mcp-plugins-learning-guardrails.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/router/task_router.py` (from-import,string-module-ref); `src/aria/plugins/__init__.py` (from-import,string-module-ref); `tests/unit/plugins/test_desktop.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: UI automation-sensitive; ambiguity/mis-click risk.

<a id="file-src-aria-plugins-desktop-plugin-py"></a>
### File `src/aria/plugins/desktop/plugin.py`
- File Path: `src/aria/plugins/desktop/plugin.py`
- Role Summary: Desktop plugin for Windows automation and spreadsheet operations.
- Key Classes/Functions: classes=`DesktopPlugin` | functions=`__init__`, `_connect_window_app`, `_handle_desktop_app_close`, `_handle_desktop_app_launch`, `_handle_desktop_excel_open_workbook`, `_handle_desktop_excel_read_cell`, `_handle_desktop_excel_write_cell`, `_handle_desktop_window_focus`, `_handle_desktop_window_minimize`, `_load_workbook_from_params`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: params, workbook, sheet_name, capability, parameters, context. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.utils.logging` | external=`__future__`, `asyncio`, `importlib`, `openpyxl`, `os`, `pathlib`, `signal`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-19-mcp-plugins-safeguards.md` (string-path-ref); `Docs/Persian/phases/phase-29-mcp-plugins-learning-guardrails.md` (string-path-ref); `outputs/vendor_research_usage_report.md` (string-path-ref); `scripts/e2e/run_windows_real_world_scenarios.py` (from-import,string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/plugins/desktop/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: UI automation-sensitive; ambiguity/mis-click risk.

<a id="file-src-aria-plugins-job-apply-init-py"></a>
### File `src/aria/plugins/job_apply/__init__.py`
- File Path: `src/aria/plugins/job_apply/__init__.py`
- Role Summary: Job Apply Plugin for ARIA providing job search, matching, and application automation.
- Key Classes/Functions: classes=`JobApplyPlugin` | functions=`__init__`, `execute`, `get_brain_tools`, `initialize`, `register_plugin`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: user_id, capability, parameters, context. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.plugins.job_apply.extractor`, `aria.plugins.job_apply.matcher`, `aria.plugins.job_apply.models.job`, `aria.plugins.job_apply.models.profile`, `aria.plugins.job_apply.search`, `aria.plugins.job_apply.service` | external=`typing`
- Used By (Across Repo): `Docs/English/phases/phase-06-job-apply.md` (string-path-ref); `Docs/English/phases/phase-07-learning.md` (string-module-ref); `Docs/English/phases/phase-09-testing.md` (string-module-ref); `Docs/English/phases/phase-16-outcome-tracking.md` (string-module-ref); `Docs/English/phases/phase-20-cli-deployment-flags.md` (string-module-ref); `Docs/English/phases/phase-24-e2e-testing.md` (string-module-ref); `Docs/Persian/phases/phase-06-job-apply.md` (string-path-ref); `Docs/Persian/phases/phase-07-learning.md` (string-module-ref); `Docs/Persian/phases/phase-09-testing.md` (string-module-ref); `Docs/Persian/phases/phase-26-outcome-tracking.md` (string-module-ref); ... (+6 more)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-plugins-job-apply-application-store-py"></a>
### File `src/aria/plugins/job_apply/application_store.py`
- File Path: `src/aria/plugins/job_apply/application_store.py`
- Role Summary: Application Result Persistence.
- Key Classes/Functions: classes=`ApplicationStore` | functions=`__init__`, `get`, `list_all`, `save`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: directory, result, limit, filename. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.utils.logging` | external=`__future__`, `datetime`, `json`, `pathlib`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-plugins-job-apply-extractor-py"></a>
### File `src/aria/plugins/job_apply/extractor.py`
- File Path: `src/aria/plugins/job_apply/extractor.py`
- Role Summary: Job extractor using Crawl4AI.
- Key Classes/Functions: classes=`JobExtractor` | functions=`__init__`, `_coerce_int`, `_coerce_list`, `_coerce_optional_text`, `_coerce_text`, `_crawl_with_browser_fallback`, `_crawl_with_crawl4ai`, `_create_job`, `_extract_job_urls`, `_extract_with_llm`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: value, default, url, markdown, data, raw_content, search_url, max_jobs. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.adapters.browser.adapter`, `aria.core.hand.capability`, `aria.core.llm`, `aria.plugins.job_apply.models.job`, `aria.utils.logging` | external=`__future__`, `crawl4ai`, `datetime`, `json`, `re`, `typing`, `uuid`
- Used By (Across Repo): `Docs/English/phases/phase-06-job-apply.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-24-e2e-testing.md` (string-module-ref); `Docs/Persian/phases/phase-06-job-apply.md` (string-module-ref,string-path-ref); `outputs/vendor_research_usage_report.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/routes/jobs.py` (from-import,string-module-ref); `src/aria/cli/commands/match.py` (from-import,string-module-ref); `src/aria/plugins/job_apply/__init__.py` (from-import,string-module-ref); `src/aria/plugins/job_apply/service.py` (from-import,string-module-ref); `tests/e2e/test_real_browser.py` (from-import,string-module-ref); ... (+1 more)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-plugins-job-apply-matcher-py"></a>
### File `src/aria/plugins/job_apply/matcher.py`
- File Path: `src/aria/plugins/job_apply/matcher.py`
- Role Summary: Job matcher for job apply plugin.
- Key Classes/Functions: classes=`JobMatcher` | functions=`__init__`, `_apply_hard_filters`, `_extract_json`, `_llm_match`, `_match_experience_level`, `_match_skills`, `filter_and_rank`, `match`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: content, profile, job, jobs. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.llm`, `aria.core.memory`, `aria.plugins.job_apply.models.job`, `aria.plugins.job_apply.models.profile`, `aria.utils.logging` | external=`__future__`, `json`, `rapidfuzz`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-06-job-apply.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-06-job-apply.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/cli/commands/match.py` (from-import,string-module-ref); `src/aria/plugins/job_apply/__init__.py` (from-import,string-module-ref); `src/aria/plugins/job_apply/service.py` (from-import,string-module-ref); `tests/unit/plugins/job_apply/test_matcher.py` (string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-plugins-job-apply-search-py"></a>
### File `src/aria/plugins/job_apply/search.py`
- File Path: `src/aria/plugins/job_apply/search.py`
- Role Summary: Multi-platform job search using python-jobspy.
- Key Classes/Functions: functions=`_infer_country_indeed`, `_scrape_jobspy_records`, `search_jobs`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: search_term, location, results_wanted, sites, country_indeed. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.utils.logging` | external=`__future__`, `json`, `subprocess`, `sys`, `typing`
- Used By (Across Repo): `scripts/e2e/run_resume_germany_apply_scenario.py` (from-import,string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/routes/jobs.py` (from-import,string-module-ref); `src/aria/plugins/job_apply/__init__.py` (from-import,string-module-ref); `tests/unit/plugins/job_apply/test_search.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-plugins-job-apply-service-py"></a>
### File `src/aria/plugins/job_apply/service.py`
- File Path: `src/aria/plugins/job_apply/service.py`
- Role Summary: Job apply service orchestrating extraction, matching, and apply.
- Key Classes/Functions: classes=`JobApplyService` | functions=`__init__`, `_apply_generic`, `_apply_linkedin`, `_apply_linkedin_aihawk`, `_apply_linkedin_dom`, `_core_profile_to_plugin`, `_emit_event`, `_execute_aihawk_apply`, `_hand_context`, `_handle_aihawk_hitl`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: event_type, payload, user_id, profile, url, job, session_id, request_type. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.adapters.browser.form_filler`, `aria.config`, `aria.core.hand`, `aria.core.hand.capability`, `aria.core.llm`, `aria.core.llm.base`, `aria.core.memory`, `aria.core.user_context.manager` | external=`__future__`, `asyncio`, `datetime`, `pathlib`, `typing`, `vendor`
- Used By (Across Repo): `Docs/English/phases/phase-06-job-apply.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-11-vendor-integrations.md` (string-path-ref); `Docs/Persian/phases/phase-06-job-apply.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-11-vendor-integrations.md` (string-path-ref); `outputs/vendor_research_usage_report.md` (string-path-ref); `scripts/e2e/run_resume_germany_apply_scenario.py` (from-import,string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/cli/commands/apply.py` (from-import,string-module-ref); `src/aria/plugins/job_apply/__init__.py` (from-import,string-module-ref); `tests/e2e/test_job_apply_e2e.py` (from-import,string-module-ref); ... (+2 more)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-replay-init-py"></a>
### File `src/aria/replay/__init__.py`
- File Path: `src/aria/replay/__init__.py`
- Role Summary: Deterministic Replay Engine for ARIA.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.replay.config`, `aria.replay.engine`, `aria.replay.mocker`, `aria.replay.result` | external=`__future__`
- Used By (Across Repo): `Docs/Persian/phases/phase-18-deterministic-replay.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-19-failure-taxonomy.md` (string-module-ref); `Docs/Persian/phases/phase-29-mcp-plugins-learning-guardrails.md` (string-module-ref); `Docs/Persian/phases/phase-34-golden-traces-testing.md` (string-module-ref); `Docs/Persian/phases/phase-35-e2e-prr.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/routes/replay.py` (from-import,string-module-ref); `src/aria/core/learning/guardrails.py` (from-import,string-module-ref); `src/aria/testing/golden/runner.py` (from-import,string-module-ref); `src/aria/testing/prr/runner.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-replay-config-py"></a>
### File `src/aria/replay/config.py`
- File Path: `src/aria/replay/config.py`
- Role Summary: Replay configuration models.
- Key Classes/Functions: classes=`ComparisonConfig`, `CounterfactualConfig`, `MockConfig`, `ReplayConfiguration`, `ReplayMode`, `StepFilter` | enums=`ReplayMode`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `enum`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-18-deterministic-replay.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/routes/replay.py` (from-import,string-module-ref); `src/aria/replay/__init__.py` (from-import,string-module-ref); `src/aria/replay/engine.py` (from-import,string-module-ref); `tests/unit/core/test_replay.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-replay-engine-py"></a>
### File `src/aria/replay/engine.py`
- File Path: `src/aria/replay/engine.py`
- Role Summary: Deterministic Replay Engine.
- Key Classes/Functions: classes=`ReplayEngine` | functions=`__init__`, `_compare`, `_execute_steps`, `_filter_steps`, `_generate_fault`, `_replay_step`, `_run_counterfactuals`, `get_replay_engine`, `replay`, `replay_with_config`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: trace_store, trace_id, config, trace, result, mocker, step, index. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.artifacts.schemas.trace`, `aria.core.artifacts.schemas.trace_store`, `aria.replay.config`, `aria.replay.mocker`, `aria.replay.result`, `aria.utils.logging` | external=`__future__`, `time`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-18-deterministic-replay.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/replay/__init__.py` (from-import,string-module-ref); `tests/unit/core/test_replay.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-replay-mocker-py"></a>
### File `src/aria/replay/mocker.py`
- File Path: `src/aria/replay/mocker.py`
- Role Summary: Replay mocker — substitutes external sources with recorded data.
- Key Classes/Functions: classes=`MockedClock`, `MockedLLM`, `MockedRandom`, `MockedUI`, `ReplayMocker` | functions=`__init__`, `advance`, `advance_step`, `choice`, `complete`, `get_observation`, `mock_all`, `now`, `randint`, `random`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: trace, prompt, step_id, seed, a, b, seq, mock_llm. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.artifacts.schemas.trace`, `aria.utils.logging` | external=`__future__`, `contextlib`, `datetime`, `random`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-18-deterministic-replay.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/replay/__init__.py` (from-import,string-module-ref); `src/aria/replay/engine.py` (from-import,string-module-ref); `tests/unit/core/test_replay.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-replay-result-py"></a>
### File `src/aria/replay/result.py`
- File Path: `src/aria/replay/result.py`
- Role Summary: Replay result schema.
- Key Classes/Functions: classes=`CounterfactualResult`, `DivergenceInfo`, `DivergenceType`, `ReplayResult`, `ReplayStatus`, `ReplayStepResult` | functions=`match_rate`, `success`, `to_display`, `to_summary` | enums=`DivergenceType`, `ReplayStatus`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `datetime`, `enum`, `pydantic`, `typing`, `uuid`
- Used By (Across Repo): `Docs/Persian/phases/phase-18-deterministic-replay.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/learning/guardrails.py` (from-import,string-module-ref); `src/aria/replay/__init__.py` (from-import,string-module-ref); `src/aria/replay/engine.py` (from-import,string-module-ref); `tests/unit/core/test_replay.py` (from-import,string-module-ref); `tests/unit/learning/test_guardrails.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-routing-init-py"></a>
### File `src/aria/routing/__init__.py`
- File Path: `src/aria/routing/__init__.py`
- Role Summary: ETAC — Explicit Tool Activation Contract routing.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.routing.capabilities`, `aria.routing.intent`, `aria.routing.records`, `aria.routing.router` | external=`__future__`
- Used By (Across Repo): `Docs/Persian/phases/phase-16-etac.md` (string-module-ref); `Docs/Persian/phases/phase-17-why-not-inspector.md` (string-module-ref); `Docs/Persian/phases/phase-29-mcp-plugins-learning-guardrails.md` (string-module-ref); `Docs/Persian/phases/phase-31-brain-hand-contract.md` (string-module-ref); `Docs/Persian/phases/phase-35-e2e-prr.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/learning/guardrails.py` (from-import,string-module-ref); `src/aria/core/mcp/client.py` (from-import,string-module-ref); `src/aria/core/router/task_router.py` (from-import,string-module-ref); `src/aria/plugins/cursor/plugin.py` (from-import,string-module-ref); ... (+2 more)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-routing-capabilities-py"></a>
### File `src/aria/routing/capabilities.py`
- File Path: `src/aria/routing/capabilities.py`
- Role Summary: Tool capabilities registry for ETAC.
- Key Classes/Functions: classes=`CapabilityType`, `RoutingCapability`, `Tool` | functions=`get_capabilities_by_type`, `get_capabilities_for_tool`, `get_capability` | enums=`CapabilityType`, `Tool`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: capability_id, tool, cap_type. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `enum`, `pydantic`
- Used By (Across Repo): `Docs/Persian/phases/phase-16-etac.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/routing/__init__.py` (from-import,string-module-ref); `src/aria/routing/constraints.py` (from-import,string-module-ref); `src/aria/routing/router.py` (from-import,string-module-ref); `tests/unit/core/test_etac.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-routing-constraints-py"></a>
### File `src/aria/routing/constraints.py`
- File Path: `src/aria/routing/constraints.py`
- Role Summary: Constraint evaluators for ETAC routing decisions.
- Key Classes/Functions: classes=`ConstraintResult`, `RejectionReason` | functions=`_check_preconditions`, `_check_safety`, `_check_trust`, `_check_ui_knowledge`, `evaluate_constraints`, `to_dict`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: cap, envelope, intent, capability, trust_envelope. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.safety`, `aria.core.trust.envelope`, `aria.routing.capabilities`, `aria.routing.intent`, `aria.utils.logging` | external=`__future__`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-16-etac.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/routing/router.py` (from-import,string-module-ref); `tests/unit/core/test_etac.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-routing-intent-py"></a>
### File `src/aria/routing/intent.py`
- File Path: `src/aria/routing/intent.py`
- Role Summary: Intent schema for ETAC — Brain's expression of goals.
- Key Classes/Functions: classes=`Intent`, `IntentBuilder`, `IntentType`, `UIKnowledge` | functions=`from_step`, `generate`, `input`, `interact`, `observe`, `requires_generation`, `requires_ui_interaction`, `requires_ui_observation`, `submit` | enums=`IntentType`, `UIKnowledge`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: goal, domain, target_uiref_id, target_description, data, generation_prompt, step. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `datetime`, `enum`, `pydantic`, `typing`, `uuid`
- Used By (Across Repo): `Docs/Persian/phases/phase-16-etac.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/brain/nodes/executor.py` (from-import,string-module-ref); `src/aria/routing/__init__.py` (from-import,string-module-ref); `src/aria/routing/constraints.py` (from-import,string-module-ref); `src/aria/routing/router.py` (from-import,string-module-ref); `tests/unit/core/test_etac.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-routing-records-py"></a>
### File `src/aria/routing/records.py`
- File Path: `src/aria/routing/records.py`
- Role Summary: Tool Activation Records — audit trail for ETAC decisions.
- Key Classes/Functions: classes=`ActivationRecordStore`, `ToolActivationRecord` | functions=`__init__`, `get`, `get_for_trace`, `get_record_store`, `get_rejection_reasons`, `get_rejections_for_tool`, `store`, `to_why_not_response`, `was_tool_considered`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: tool, record, record_id, trace_id, limit. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.models.events`, `aria.utils.events`, `aria.utils.logging` | external=`__future__`, `datetime`, `pydantic`, `typing`, `uuid`
- Used By (Across Repo): `Docs/Persian/phases/phase-16-etac.md` (string-path-ref); `Docs/Persian/phases/phase-17-why-not-inspector.md` (string-module-ref); `outputs/arch_hardening/coordination_audit.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/brain/nodes/executor.py` (from-import,string-module-ref); `src/aria/inspector/inspector.py` (from-import,string-module-ref); `src/aria/routing/__init__.py` (from-import,string-module-ref); `src/aria/routing/router.py` (from-import,string-module-ref); `tests/unit/core/test_etac.py` (from-import,string-module-ref); `tests/unit/core/test_inspector.py` (from-import,import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-routing-router-py"></a>
### File `src/aria/routing/router.py`
- File Path: `src/aria/routing/router.py`
- Role Summary: ETAC routing engine — deterministic, LLM-free tool selection.
- Key Classes/Functions: classes=`ETACRouter`, `RoutingDecision` | functions=`__init__`, `_load_config`, `_score`, `get_router`, `route`, `route_intent`, `success`, `to_record`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: intent, selected_tool, selected_capability, alternatives, rejections, cap. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.trust`, `aria.routing.capabilities`, `aria.routing.constraints`, `aria.routing.intent`, `aria.routing.records`, `aria.utils.logging` | external=`__future__`, `datetime`, `pathlib`, `typing`, `uuid`, `yaml`
- Used By (Across Repo): `Docs/Persian/phases/phase-16-etac.md` (string-path-ref); `outputs/arch_hardening/coordination_audit.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/brain/nodes/executor.py` (from-import,string-module-ref); `src/aria/routing/__init__.py` (from-import,string-module-ref); `tests/unit/core/test_etac.py` (from-import,import,string-module-ref); `tests/unit/core/test_inspector.py` (import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-teacher-init-py"></a>
### File `src/aria/teacher/__init__.py`
- File Path: `src/aria/teacher/__init__.py`
- Role Summary: Teacher Feedback System for ARIA.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.teacher.analyzer`, `aria.teacher.client`, `aria.teacher.contract`, `aria.teacher.judge`, `aria.teacher.ladder`, `aria.teacher.rules`, `aria.teacher.structured_contract`, `aria.teacher.trigger_engine` | external=`__future__`
- Used By (Across Repo): `Docs/Persian/phases/phase-20-teacher-feedback.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-29-mcp-plugins-learning-guardrails.md` (string-module-ref); `Docs/Persian/phases/phase-35-e2e-prr.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/routes/teacher.py` (from-import,string-module-ref); `src/aria/core/learning/guardrails.py` (from-import,string-module-ref); `src/aria/testing/prr/runner.py` (from-import,string-module-ref); `tests/unit/learning/test_guardrails.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-teacher-analyzer-py"></a>
### File `src/aria/teacher/analyzer.py`
- File Path: `src/aria/teacher/analyzer.py`
- Role Summary: Teacher Analyzer — orchestrates offline analysis.
- Key Classes/Functions: classes=`AnalysisBatch`, `TeacherAnalyzer` | functions=`__init__`, `analyze_batch`, `analyze_trace`, `get_decision`, `get_feedback`, `get_pending_reviews`, `get_teacher_analyzer`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: trace_store, client, rules, trace_id, task_description, hours, sample_size. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.artifacts.schemas.trace`, `aria.core.artifacts.schemas.trace_store`, `aria.teacher.client`, `aria.teacher.contract`, `aria.teacher.rules`, `aria.utils.logging` | external=`__future__`, `datetime`, `pydantic`, `time`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-20-teacher-feedback.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/teacher/__init__.py` (from-import,string-module-ref); `tests/unit/core/test_teacher.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-teacher-client-py"></a>
### File `src/aria/teacher/client.py`
- File Path: `src/aria/teacher/client.py`
- Role Summary: Teacher LLM Client — offline analysis of execution traces.
- Key Classes/Functions: classes=`TeacherClient` | functions=`__init__`, `_build_prompt`, `_call_anthropic`, `_call_llm`, `_call_openai`, `_call_together`, `_extract_json`, `_mock_response`, `_parse_response`, `_safe_enum`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: model, provider, trace, task_description, desc, prompt, raw, trace_id. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.artifacts.schemas.trace`, `aria.teacher.contract`, `aria.utils.logging` | external=`__future__`, `anthropic`, `json`, `openai`, `os`, `re`, `time`, `together`
- Used By (Across Repo): `Docs/Persian/phases/phase-20-teacher-feedback.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/teacher/__init__.py` (from-import,string-module-ref); `src/aria/teacher/analyzer.py` (from-import,string-module-ref); `tests/unit/core/test_teacher.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-teacher-contract-py"></a>
### File `src/aria/teacher/contract.py`
- File Path: `src/aria/teacher/contract.py`
- Role Summary: Teacher Feedback Contract — structured format for Teacher LLM feedback.
- Key Classes/Functions: classes=`FeedbackConfidence`, `FeedbackIssue`, `FeedbackSuggestion`, `FeedbackVerdict`, `IssueSeverity`, `IssueType`, `TeacherFeedback` | functions=`has_critical_issues`, `should_learn`, `to_display` | enums=`FeedbackConfidence`, `FeedbackVerdict`, `IssueSeverity`, `IssueType`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `datetime`, `enum`, `pydantic`, `typing`, `uuid`
- Used By (Across Repo): `Docs/Persian/phases/phase-20-teacher-feedback.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/teacher/__init__.py` (from-import,string-module-ref); `src/aria/teacher/analyzer.py` (from-import,string-module-ref); `src/aria/teacher/client.py` (from-import,string-module-ref); `src/aria/teacher/display.py` (from-import,string-module-ref); `src/aria/teacher/rules.py` (from-import,string-module-ref); `src/aria/ui/components/teacher_feedback.py` (from-import,string-module-ref); `tests/unit/core/test_teacher.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-teacher-display-py"></a>
### File `src/aria/teacher/display.py`
- File Path: `src/aria/teacher/display.py`
- Role Summary: Teacher Feedback display processor — bias-minimized UI data preparation.
- Key Classes/Functions: classes=`BiasWarning`, `DisplayMode`, `FeedbackDisplayConfig`, `FeedbackDisplayData`, `RiskAssessment`, `TeacherFeedbackDisplayProcessor` | functions=`__init__`, `_assess_risk`, `_confidence_display`, `_confidence_numeric`, `_detect_bias`, `_explain`, `_verdict_display`, `process` | enums=`BiasWarning`, `DisplayMode`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: config, fb, score, v, c. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.teacher.contract` | external=`__future__`, `enum`, `pydantic`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-teacher-judge-py"></a>
### File `src/aria/teacher/judge.py`
- File Path: `src/aria/teacher/judge.py`
- Role Summary: Judge role adapter and schema for acceptance/risk gating.
- Key Classes/Functions: classes=`JudgeDecision`, `TogetherJudgeClient` | functions=`__init__`, `_build_prompt`, `_call_model`, `_parse_decision`, `_sync_call_model`, `evaluate`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: payload, prompt, raw. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.events.keying` | external=`__future__`, `asyncio`, `json`, `os`, `pydantic`, `together`, `typing`
- Used By (Across Repo): `outputs/market_readiness/changes_summary.md` (string-path-ref); `outputs/market_readiness/teacher_judge_contracts.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/teacher/__init__.py` (from-import,string-module-ref); `src/aria/teacher/ladder.py` (from-import,string-module-ref); `tests/unit/teacher/test_judge.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-teacher-ladder-py"></a>
### File `src/aria/teacher/ladder.py`
- File Path: `src/aria/teacher/ladder.py`
- Role Summary: Cost-controlled evaluation ladder for teacher/judge orchestration.
- Key Classes/Functions: classes=`EvaluationLadderPolicy`, `LadderContext`, `LadderResult` | functions=`execute`, `select_stages`, `should_call_judge` | dataclasses=`LadderContext`, `LadderResult`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: context. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.teacher.judge` | external=`__future__`, `dataclasses`, `typing`
- Used By (Across Repo): `outputs/market_readiness/changes_summary.md` (string-path-ref); `outputs/market_readiness/teacher_judge_contracts.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/teacher/__init__.py` (from-import,string-module-ref); `tests/unit/teacher/test_judge.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-teacher-rules-py"></a>
### File `src/aria/teacher/rules.py`
- File Path: `src/aria/teacher/rules.py`
- Role Summary: Learning Promotion Rules — deterministic decision from Teacher feedback.
- Key Classes/Functions: classes=`LearningAction`, `LearningDecision`, `PromotionRules` | functions=`__init__`, `batch_evaluate`, `evaluate`, `get_promotion_rules` | enums=`LearningAction`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: fb, feedbacks. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.teacher.contract`, `aria.utils.logging` | external=`__future__`, `datetime`, `enum`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-20-teacher-feedback.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/teacher/__init__.py` (from-import,string-module-ref); `src/aria/teacher/analyzer.py` (from-import,string-module-ref); `tests/unit/core/test_teacher.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-teacher-structured-contract-py"></a>
### File `src/aria/teacher/structured_contract.py`
- File Path: `src/aria/teacher/structured_contract.py`
- Role Summary: Structured teacher critique contract for machine-consumable feedback.
- Key Classes/Functions: classes=`TeacherCritique` | functions=`parse_teacher_critique`, `uncertain`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: raw, reason. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `json`, `pydantic`, `typing`
- Used By (Across Repo): `outputs/market_readiness/changes_summary.md` (string-path-ref); `outputs/market_readiness/teacher_judge_contracts.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/teacher/__init__.py` (from-import,string-module-ref); `tests/unit/teacher/test_structured_contract.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-teacher-trigger-engine-py"></a>
### File `src/aria/teacher/trigger_engine.py`
- File Path: `src/aria/teacher/trigger_engine.py`
- Role Summary: Deterministic trigger engine for teacher requests.
- Key Classes/Functions: classes=`RunTraceSnapshot`, `TeacherRequestType`, `TeacherTriggerEngine`, `TriggerDecision` | functions=`__init__`, `evaluate` | dataclasses=`RunTraceSnapshot`, `TriggerDecision`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: trace. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `dataclasses`
- Used By (Across Repo): `outputs/market_readiness/changes_summary.md` (string-path-ref); `outputs/market_readiness/teacher_judge_contracts.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/teacher/__init__.py` (from-import,string-module-ref); `tests/unit/teacher/test_structured_contract.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-teacher-vision-py"></a>
### File `src/aria/teacher/vision.py`
- File Path: `src/aria/teacher/vision.py`
- Role Summary: Vision teacher labeling client (offline supervision only).
- Key Classes/Functions: classes=`VisionTeacherClient`, `VisionTeacherLabel` | functions=`__init__`, `_call_model`, `_call_together`, `_file_to_data_url`, `_has_together_key`, `_persist_label`, `_persist_raw_response`, `_safe_teacher_config`, `get_vision_teacher_client`, `label_image`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: cfg, path, label. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.config.teacher`, `aria.utils.logging` | external=`__future__`, `base64`, `datetime`, `json`, `mimetypes`, `os`, `pathlib`, `pydantic`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-testing-init-py"></a>
### File `src/aria/testing/__init__.py`
- File Path: `src/aria/testing/__init__.py`
- Role Summary: Testing utilities for ARIA.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.testing.e2e`, `aria.testing.golden`, `aria.testing.prr`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-testing-e2e-init-py"></a>
### File `src/aria/testing/e2e/__init__.py`
- File Path: `src/aria/testing/e2e/__init__.py`
- Role Summary: E2E testing framework for ARIA.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.testing.e2e.fixtures`, `aria.testing.e2e.result`, `aria.testing.e2e.runner`, `aria.testing.e2e.scenario`
- Used By (Across Repo): `Docs/Persian/phases/phase-35-e2e-prr.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/testing/__init__.py` (from-import,string-module-ref); `tests/unit/testing/test_e2e_framework.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-testing-e2e-fixtures-py"></a>
### File `src/aria/testing/e2e/fixtures.py`
- File Path: `src/aria/testing/e2e/fixtures.py`
- Role Summary: E2E fixture and isolated mock environment utilities.
- Key Classes/Functions: classes=`E2EFixture`, `MockEnvironment` | functions=`_assign_path`, `_condition_met`, `_resolve_path`, `disable_mock`, `emit_event`, `enable_mock`, `get_value`, `set_value`, `wait_for_condition` | dataclasses=`E2EFixture`, `MockEnvironment`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: data, key, value, name, event_type, payload, condition, timeout_seconds. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `asyncio`, `dataclasses`, `time`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/testing/e2e/__init__.py` (from-import,string-module-ref); `src/aria/testing/e2e/runner.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-testing-e2e-result-py"></a>
### File `src/aria/testing/e2e/result.py`
- File Path: `src/aria/testing/e2e/result.py`
- Role Summary: E2E execution result models.
- Key Classes/Functions: classes=`BehaviorResult`, `E2ETestResult`, `StepResult` | functions=`to_ci_format`, `to_markdown`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.testing.e2e.scenario` | external=`__future__`, `datetime`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-35-e2e-prr.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/testing/e2e/__init__.py` (from-import,string-module-ref); `src/aria/testing/e2e/runner.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-testing-e2e-runner-py"></a>
### File `src/aria/testing/e2e/runner.py`
- File Path: `src/aria/testing/e2e/runner.py`
- Role Summary: Scenario runner for ARIA E2E testing.
- Key Classes/Functions: classes=`E2ETestRunner` | functions=`__init__`, `_assert_step`, `_cleanup_environment`, `_execute_step`, `_process_user_input`, `_raise_unknown_step_type`, `_read_value`, `_setup_environment`, `_simulate_event`, `_verify_behavior`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: message_handler, scenario, env, step, expected, key, expected_outcome, step_type. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.brain`, `aria.core.learning`, `aria.core.trust`, `aria.testing.e2e.fixtures`, `aria.testing.e2e.result`, `aria.testing.e2e.scenario`, `aria.utils.logging` | external=`__future__`, `collections`, `datetime`, `inspect`, `time`, `typing`, `uuid`
- Used By (Across Repo): `Docs/Persian/phases/phase-35-e2e-prr.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/testing/e2e/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-testing-e2e-scenario-py"></a>
### File `src/aria/testing/e2e/scenario.py`
- File Path: `src/aria/testing/e2e/scenario.py`
- Role Summary: E2E scenario schema and YAML loading helpers.
- Key Classes/Functions: classes=`BehaviorType`, `E2EScenario`, `ExpectedBehavior`, `ScenarioStep` | functions=`_sort_steps`, `from_yaml` | enums=`BehaviorType`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: path. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `enum`, `pathlib`, `pydantic`, `typing`, `yaml`
- Used By (Across Repo): `Docs/Persian/phases/phase-35-e2e-prr.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/testing/e2e/__init__.py` (from-import,string-module-ref); `src/aria/testing/e2e/result.py` (from-import,string-module-ref); `src/aria/testing/e2e/runner.py` (from-import,string-module-ref); `tests/unit/testing/test_e2e_framework.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-testing-golden-init-py"></a>
### File `src/aria/testing/golden/__init__.py`
- File Path: `src/aria/testing/golden/__init__.py`
- Role Summary: Golden traces for regression testing.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.testing.golden.report`, `aria.testing.golden.repository`, `aria.testing.golden.runner`, `aria.testing.golden.trace`
- Used By (Across Repo): `Docs/Persian/phases/phase-34-golden-traces-testing.md` (string-path-ref); `Docs/Persian/phases/phase-35-e2e-prr.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/testing/__init__.py` (from-import,string-module-ref); `src/aria/testing/prr/runner.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-testing-golden-cli-py"></a>
### File `src/aria/testing/golden/cli.py`
- File Path: `src/aria/testing/golden/cli.py`
- Role Summary: CLI utilities for golden trace regression testing.
- Key Classes/Functions: functions=`_run`, `check_regressions`, `cli`, `run_all`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: domain, version, input_path. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.testing.golden.runner` | external=`__future__`, `asyncio`, `click`, `json`, `pathlib`
- Used By (Across Repo): `Docs/Persian/phases/phase-34-golden-traces-testing.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `tests/unit/testing/test_golden_traces.py` (import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: Executable module with __main__ guard.

<a id="file-src-aria-testing-golden-report-py"></a>
### File `src/aria/testing/golden/report.py`
- File Path: `src/aria/testing/golden/report.py`
- Role Summary: Regression report schema for golden trace runs.
- Key Classes/Functions: classes=`OutcomeResult`, `RegressionReport`, `TraceResult` | functions=`has_regressions`, `success_rate`, `to_ci_format`, `to_markdown`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.testing.golden.trace` | external=`__future__`, `datetime`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-34-golden-traces-testing.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/testing/golden/__init__.py` (from-import,string-module-ref); `src/aria/testing/golden/runner.py` (from-import,string-module-ref); `tests/unit/testing/test_golden_traces.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-testing-golden-repository-py"></a>
### File `src/aria/testing/golden/repository.py`
- File Path: `src/aria/testing/golden/repository.py`
- Role Summary: Golden trace repository management.
- Key Classes/Functions: classes=`GoldenTraceRepository` | functions=`__init__`, `_default_base_path`, `_ensure_loaded`, `add_trace`, `filter_by_domain`, `filter_by_tags`, `filter_teacher_approved`, `get`, `get_compatible`, `get_repository`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: base_path, trace_id, domain, tags, version, trace, teacher_feedback_id, trace_store. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.artifacts.schemas.trace`, `aria.core.artifacts.schemas.trace_store`, `aria.testing.golden.trace`, `aria.utils.logging` | external=`__future__`, `datetime`, `os`, `pathlib`
- Used By (Across Repo): `Docs/Persian/phases/phase-34-golden-traces-testing.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/testing/golden/__init__.py` (from-import,string-module-ref); `src/aria/testing/golden/runner.py` (from-import,string-module-ref); `tests/unit/testing/test_golden_traces.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-testing-golden-runner-py"></a>
### File `src/aria/testing/golden/runner.py`
- File Path: `src/aria/testing/golden/runner.py`
- Role Summary: Golden trace runner implementation.
- Key Classes/Functions: classes=`GoldenTraceRunner`, `_OutcomeProviderLike`, `_ReplayEngineLike`, `_ReplayResultLike` | functions=`__call__`, `__init__`, `_compare_values`, `_execute_trace`, `_finalize_result`, `_get_actual_value`, `_run_traces`, `_verify_outcomes`, `get_runner`, `replay`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: trace_id, outcome, trace, repository, replay_engine, outcome_provider, version, domain. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.replay`, `aria.testing.golden.report`, `aria.testing.golden.repository`, `aria.testing.golden.trace`, `aria.utils.logging` | external=`__future__`, `datetime`, `inspect`, `time`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-34-golden-traces-testing.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/testing/golden/__init__.py` (from-import,string-module-ref); `src/aria/testing/golden/cli.py` (from-import,string-module-ref); `tests/unit/testing/test_golden_traces.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-testing-golden-trace-py"></a>
### File `src/aria/testing/golden/trace.py`
- File Path: `src/aria/testing/golden/trace.py`
- Role Summary: Schema definitions for golden traces.
- Key Classes/Functions: classes=`ExpectedOutcome`, `GoldenTrace`, `OutcomeType`, `TraceStep` | functions=`_version_tuple`, `from_yaml`, `is_compatible_with`, `to_yaml` | enums=`OutcomeType`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: raw, path, version. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `datetime`, `enum`, `pathlib`, `pydantic`, `typing`, `yaml`
- Used By (Across Repo): `Docs/Persian/phases/phase-34-golden-traces-testing.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/testing/golden/__init__.py` (from-import,string-module-ref); `src/aria/testing/golden/report.py` (from-import,string-module-ref); `src/aria/testing/golden/repository.py` (from-import,string-module-ref); `src/aria/testing/golden/runner.py` (from-import,string-module-ref); `tests/unit/testing/test_golden_traces.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-testing-prr-init-py"></a>
### File `src/aria/testing/prr/__init__.py`
- File Path: `src/aria/testing/prr/__init__.py`
- Role Summary: Production Readiness Review (PRR) toolkit.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.testing.prr.checklist`, `aria.testing.prr.report`, `aria.testing.prr.runner`
- Used By (Across Repo): `Docs/Persian/phases/phase-35-e2e-prr.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/testing/__init__.py` (from-import,string-module-ref); `src/aria/testing/prr/cli.py` (from-import,string-module-ref); `src/aria/testing/prr/runner.py` (string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-testing-prr-main-py"></a>
### File `src/aria/testing/prr/__main__.py`
- File Path: `src/aria/testing/prr/__main__.py`
- Role Summary: Module entrypoint for PRR CLI.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.testing.prr.cli`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: Executable module with __main__ guard.

<a id="file-src-aria-testing-prr-checklist-py"></a>
### File `src/aria/testing/prr/checklist.py`
- File Path: `src/aria/testing/prr/checklist.py`
- Role Summary: PRR checklist schema and default checklist definition.
- Key Classes/Functions: classes=`PRRCategory`, `PRRChecklist`, `PRRItem`, `PRRSeverity` | functions=`get_default` | enums=`PRRCategory`, `PRRSeverity`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `enum`, `pydantic`
- Used By (Across Repo): `Docs/Persian/phases/phase-35-e2e-prr.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/testing/prr/__init__.py` (from-import,string-module-ref); `src/aria/testing/prr/report.py` (from-import,string-module-ref); `src/aria/testing/prr/runner.py` (from-import,string-module-ref); `tests/unit/testing/test_prr.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-testing-prr-cli-py"></a>
### File `src/aria/testing/prr/cli.py`
- File Path: `src/aria/testing/prr/cli.py`
- Role Summary: CLI entrypoint for Production Readiness Review.
- Key Classes/Functions: functions=`_run`, `cli`, `run_command`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.testing.prr` | external=`__future__`, `asyncio`, `click`, `json`, `pathlib`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/testing/prr/__main__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: Executable module with __main__ guard.

<a id="file-src-aria-testing-prr-report-py"></a>
### File `src/aria/testing/prr/report.py`
- File Path: `src/aria/testing/prr/report.py`
- Role Summary: PRR report models.
- Key Classes/Functions: classes=`PRRItemResult`, `PRRReport` | functions=`calculate_summary`, `to_markdown`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.testing.prr.checklist` | external=`__future__`, `datetime`, `pydantic`
- Used By (Across Repo): `Docs/Persian/phases/phase-35-e2e-prr.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/testing/prr/__init__.py` (from-import,string-module-ref); `src/aria/testing/prr/runner.py` (from-import,string-module-ref); `tests/unit/testing/test_prr.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-testing-prr-runner-py"></a>
### File `src/aria/testing/prr/runner.py`
- File Path: `src/aria/testing/prr/runner.py`
- Role Summary: PRR runner implementation.
- Key Classes/Functions: classes=`PRRRunner` | functions=`__init__`, `_check_api_docs`, `_check_e2e_tests`, `_check_etac`, `_check_golden_traces`, `_check_latency_slos`, `_check_logging`, `_check_memory`, `_check_metrics`, `_check_pii_protection`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: checklist, text, limit, command. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.api.main`, `aria.config`, `aria.core.trust`, `aria.observability.slo`, `aria.replay`, `aria.routing`, `aria.teacher`, `aria.testing.golden` | external=`__future__`, `asyncio`, `datetime`, `os`, `pathlib`, `psutil`, `subprocess`, `sys`
- Used By (Across Repo): `Docs/Persian/phases/phase-35-e2e-prr.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/testing/prr/__init__.py` (from-import,string-module-ref); `tests/unit/testing/test_prr.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ui-init-py"></a>
### File `src/aria/ui/__init__.py`
- File Path: `src/aria/ui/__init__.py`
- Role Summary: Package initializer: تنظیم namespace/export و wiring اولیه.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: No explicit imports detected (or dynamic/runtime imports only).
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.
- Parse Notes: `syntax_error: invalid non-printable character U+FEFF line=1`

<a id="file-src-aria-ui-api-init-py"></a>
### File `src/aria/ui/api/__init__.py`
- File Path: `src/aria/ui/api/__init__.py`
- Role Summary: UI API client modules.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: No explicit imports detected (or dynamic/runtime imports only).
- Used By (Across Repo): `Docs/English/phases/phase-15-ui-integration.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-25-ui-integration.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ui-api-data-controls-py"></a>
### File `src/aria/ui/api/data_controls.py`
- File Path: `src/aria/ui/api/data_controls.py`
- Role Summary: Data transparency controls for the UI layer.
- Key Classes/Functions: classes=`DataTransparencyAPI` | functions=`_describe`, `delete_category`, `get_data_categories`, `get_data_transparency_api`, `reset_skills`, `revoke_access`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: user_id, category_id, cat. | outputs=HTTP/WebSocket responses and emitted events.
- Dependencies: internal=`aria.governance`, `aria.governance.schema`, `aria.utils.logging` | external=`__future__`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-25-ui-integration.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `tests/unit/core/test_phase25.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ui-app-py"></a>
### File `src/aria/ui/app.py`
- File Path: `src/aria/ui/app.py`
- Role Summary: ARIA Control Room - Professional Bilingual UI.
- Key Classes/Functions: functions=`_add_event`, `_apply_direction`, `_do_warmup`, `_fetch_updates`, `_get_llm_response_sync`, `_handle_browser_action`, `_handle_chat`, `_handle_hitl`, `_handle_language_change`, `_handle_new_session`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: event_type, message, prompt, response, lang, theme, goal, action. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.core.llm.base`, `aria.ui.components`, `aria.ui.hooks.use_websocket`, `aria.ui.i18n`, `aria.ui.services.api_client`, `aria.utils.logging` | external=`__future__`, `datetime`, `httpx`, `ollama`, `pathlib`, `streamlit`, `streamlit_autorefresh`, `threading`
- Used By (Across Repo): `Docs/English/deployment-guide.md` (string-path-ref); `Docs/English/phases/phase-08-ui.md` (string-path-ref); `Docs/English/phases/phase-09-testing.md` (string-path-ref); `Docs/English/phases/phase-15-ui-integration.md` (string-module-ref,string-path-ref); `Docs/Persian/deployment-guide.md` (string-path-ref); `Docs/Persian/phases/phase-08-ui.md` (string-path-ref); `Docs/Persian/phases/phase-09-testing.md` (string-path-ref); `Docs/Persian/phases/phase-25-ui-integration.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: Executable module with __main__ guard.

<a id="file-src-aria-ui-components-init-py"></a>
### File `src/aria/ui/components/__init__.py`
- File Path: `src/aria/ui/components/__init__.py`
- Role Summary: ARIA UI Components - Professional Bilingual Components.
- Key Classes/Functions: functions=`is_voice_available`, `render_voice_button_simple`, `render_voice_input`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.ui.components.activity_log`, `aria.ui.components.agent_controls`, `aria.ui.components.browser_view`, `aria.ui.components.chat`, `aria.ui.components.hitl_panel`, `aria.ui.components.status_bar`, `aria.ui.components.step_panel`, `aria.ui.components.voice_input` | external=`typing`
- Used By (Across Repo): `Docs/English/phases/phase-08-ui.md` (string-module-ref); `Docs/Persian/phases/phase-08-ui.md` (string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/ui/app.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ui-components-activity-log-py"></a>
### File `src/aria/ui/components/activity_log.py`
- File Path: `src/aria/ui/components/activity_log.py`
- Role Summary: Activity log component - Bilingual event log with filtering.
- Key Classes/Functions: functions=`_get_event_icon`, `render_activity_log`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: events, max_display, event_type. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.ui.i18n` | external=`__future__`, `streamlit`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/ui/components/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ui-components-agent-controls-py"></a>
### File `src/aria/ui/components/agent_controls.py`
- File Path: `src/aria/ui/components/agent_controls.py`
- Role Summary: Agent control buttons - Start, Pause, Resume, Stop.
- Key Classes/Functions: functions=`render_agent_controls`, `render_goal_input`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: status, on_start, on_pause, on_resume, on_stop. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.ui.i18n` | external=`__future__`, `collections`, `streamlit`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/ui/components/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ui-components-browser-view-py"></a>
### File `src/aria/ui/components/browser_view.py`
- File Path: `src/aria/ui/components/browser_view.py`
- Role Summary: Browser view component - Live browser preview with controls.
- Key Classes/Functions: functions=`_try_fetch_screenshot`, `render_browser_controls`, `render_browser_view`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: screenshot_base64, page_info, auto_refresh. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.ui.hooks.use_websocket`, `aria.ui.i18n` | external=`PIL`, `__future__`, `base64`, `io`, `logging`, `streamlit`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/ui/components/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: Automation-sensitive; URL/domain guardrails required.

<a id="file-src-aria-ui-components-chat-py"></a>
### File `src/aria/ui/components/chat.py`
- File Path: `src/aria/ui/components/chat.py`
- Role Summary: Chat component - Bilingual chat interface with voice support.
- Key Classes/Functions: functions=`_render_voice_input`, `add_message`, `render_chat`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: messages, on_send, enable_voice, role, content. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.ui.components.voice_input`, `aria.ui.i18n` | external=`__future__`, `collections`, `datetime`, `streamlit`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/ui/components/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ui-components-hitl-panel-py"></a>
### File `src/aria/ui/components/hitl_panel.py`
- File Path: `src/aria/ui/components/hitl_panel.py`
- Role Summary: Human-in-the-Loop panel component - Bilingual HITL interface.
- Key Classes/Functions: functions=`render_hitl_panel`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: request. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.ui.i18n` | external=`__future__`, `streamlit`, `time`, `typing`
- Used By (Across Repo): `Docs/Persian/QA/report/fix-log.md` (string-path-ref); `Docs/Persian/QA/report/phase-04-fixes.md` (string-path-ref); `Docs/Persian/QA/report/phase-04-ux-clarity.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/ui/components/__init__.py` (from-import,string-module-ref); `tests/unit/ui/test_hitl_panel.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل در مسیر critical runtime است و خرابی آن اثر زنجیره ای دارد.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `HIGH`
- Risk Hints: Human-approval critical path.

<a id="file-src-aria-ui-components-status-bar-py"></a>
### File `src/aria/ui/components/status_bar.py`
- File Path: `src/aria/ui/components/status_bar.py`
- Role Summary: Status bar component - Session status and elapsed time display.
- Key Classes/Functions: functions=`_format_timedelta`, `render_status_bar`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: delta. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.ui.i18n` | external=`__future__`, `datetime`, `streamlit`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/ui/components/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ui-components-step-panel-py"></a>
### File `src/aria/ui/components/step_panel.py`
- File Path: `src/aria/ui/components/step_panel.py`
- Role Summary: Step panel component - Current step and plan progress display.
- Key Classes/Functions: functions=`render_step_panel`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: step_info, plan. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.ui.i18n` | external=`__future__`, `streamlit`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/ui/components/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ui-components-teacher-feedback-py"></a>
### File `src/aria/ui/components/teacher_feedback.py`
- File Path: `src/aria/ui/components/teacher_feedback.py`
- Role Summary: Teacher Feedback display processor — bias-minimized UI data preparation.
- Key Classes/Functions: classes=`BiasWarning`, `DisplayMode`, `FeedbackDisplayConfig`, `FeedbackDisplayData`, `RiskAssessment`, `TeacherFeedbackDisplayProcessor` | functions=`__init__`, `_assess_risk`, `_confidence_display`, `_confidence_numeric`, `_detect_bias`, `_explain`, `_verdict_display`, `process` | enums=`BiasWarning`, `DisplayMode`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: config, fb, score, v, c. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.teacher.contract` | external=`__future__`, `enum`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-20-teacher-feedback.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref); `tests/unit/core/test_teacher.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ui-components-voice-input-py"></a>
### File `src/aria/ui/components/voice_input.py`
- File Path: `src/aria/ui/components/voice_input.py`
- Role Summary: Voice input component with Persian STT support.
- Key Classes/Functions: functions=`_transcribe_audio`, `_transcribe_fallback`, `is_voice_available`, `render_voice_button_simple`, `render_voice_input`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: key, on_transcription, audio, audio_bytes, sample_rate. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.voice.stt`, `aria.ui.i18n` | external=`__future__`, `logging`, `pathlib`, `streamlit`, `streamlit_mic_recorder`, `tempfile`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/ui/components/__init__.py` (from-import,string-module-ref); `src/aria/ui/components/chat.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ui-contract-init-py"></a>
### File `src/aria/ui/contract/__init__.py`
- File Path: `src/aria/ui/contract/__init__.py`
- Role Summary: UI Contract Validator for ARIA.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.ui.contract.validator`
- Used By (Across Repo): `Docs/Persian/phases/phase-25-ui-integration.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ui-contract-validator-py"></a>
### File `src/aria/ui/contract/validator.py`
- File Path: `src/aria/ui/contract/validator.py`
- Role Summary: UI Contract Validator v1.0 — validates all UI actions.
- Key Classes/Functions: classes=`UIActionType`, `UIContractValidator`, `ValidationResult` | functions=`__init__`, `_check_preconditions`, `_check_rate_limit`, `get_allowed_actions`, `get_contract_validator`, `get_forbidden_actions`, `validate_action` | enums=`UIActionType`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: action_type, payload, context, action, ctx. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.utils.logging` | external=`__future__`, `collections`, `datetime`, `enum`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-24-ui-design-spec.md` (string-path-ref); `Docs/Persian/phases/phase-25-ui-integration.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/ui/contract/__init__.py` (from-import,string-module-ref); `tests/governance/test_governance.py` (from-import,string-module-ref); `tests/unit/core/test_ui_contract.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ui-hooks-init-py"></a>
### File `src/aria/ui/hooks/__init__.py`
- File Path: `src/aria/ui/hooks/__init__.py`
- Role Summary: UI Hooks - Streamlit utilities for state and real-time updates.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.ui.hooks.use_websocket`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ui-hooks-use-websocket-py"></a>
### File `src/aria/ui/hooks/use_websocket.py`
- File Path: `src/aria/ui/hooks/use_websocket.py`
- Role Summary: WebSocket helper for Streamlit real-time updates.
- Key Classes/Functions: functions=`_connect_native`, `_connect_polling`, `_send_via_api`, `connect_websocket`, `disconnect_websocket`, `get_ws_message`, `get_ws_url`, `handle_ws_message`, `is_ws_connected`, `send_ws_message`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: session_id, key, message, handlers. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.ui.services.api_client` | external=`__future__`, `json`, `logging`, `queue`, `streamlit`, `streamlit_ws_client`, `threading`, `time`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/ui/app.py` (from-import,string-module-ref); `src/aria/ui/components/browser_view.py` (from-import,string-module-ref); `src/aria/ui/hooks/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: event ناقص/تکراری، reconnect loop، UI stale state.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: Realtime contract-sensitive; stale/missing events possible.

<a id="file-src-aria-ui-i18n-init-py"></a>
### File `src/aria/ui/i18n/__init__.py`
- File Path: `src/aria/ui/i18n/__init__.py`
- Role Summary: Internationalization system for ARIA UI.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.ui.i18n.translations`, `aria.ui.i18n.utils`
- Used By (Across Repo): `Docs/English/phases/phase-08-ui.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-08-ui.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/ui/app.py` (from-import,string-module-ref); `src/aria/ui/components/activity_log.py` (from-import,string-module-ref); `src/aria/ui/components/agent_controls.py` (from-import,string-module-ref); `src/aria/ui/components/browser_view.py` (from-import,string-module-ref); `src/aria/ui/components/chat.py` (from-import,string-module-ref); `src/aria/ui/components/hitl_panel.py` (from-import,string-module-ref); `src/aria/ui/components/status_bar.py` (from-import,string-module-ref); ... (+6 more)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ui-i18n-translations-py"></a>
### File `src/aria/ui/i18n/translations.py`
- File Path: `src/aria/ui/i18n/translations.py`
- Role Summary: Translation strings for ARIA UI - Persian (FA) and English (EN).
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`
- Used By (Across Repo): `Docs/English/phases/phase-08-ui.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-08-ui.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/ui/i18n/__init__.py` (from-import,string-module-ref); `src/aria/ui/i18n/utils.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ui-i18n-utils-py"></a>
### File `src/aria/ui/i18n/utils.py`
- File Path: `src/aria/ui/i18n/utils.py`
- Role Summary: Internationalization utilities for ARIA UI.
- Key Classes/Functions: functions=`format_date`, `format_duration`, `format_number`, `get_available_languages`, `get_direction`, `get_font_family`, `get_language`, `is_rtl`, `set_language`, `t`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: lang, key, value, locale, dt, format_type, seconds. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.ui.i18n.translations`, `aria.utils.logging` | external=`__future__`, `datetime`, `jdatetime`, `streamlit`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-08-ui.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-08-ui.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/ui/i18n/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ui-onboarding-init-py"></a>
### File `src/aria/ui/onboarding/__init__.py`
- File Path: `src/aria/ui/onboarding/__init__.py`
- Role Summary: User Onboarding for ARIA.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.ui.onboarding.manager`, `aria.ui.onboarding.steps`
- Used By (Across Repo): `Docs/Persian/phases/phase-25-ui-integration.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ui-onboarding-manager-py"></a>
### File `src/aria/ui/onboarding/manager.py`
- File Path: `src/aria/ui/onboarding/manager.py`
- Role Summary: Onboarding state manager.
- Key Classes/Functions: classes=`OnboardingManager`, `OnboardingState` | functions=`__init__`, `complete_step`, `get_current_step`, `get_onboarding_manager`, `get_or_create`, `is_first_run`, `reset`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: user_id, step_id, skipped. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.ui.onboarding.steps`, `aria.utils.logging` | external=`__future__`, `datetime`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-25-ui-integration.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/ui/onboarding/__init__.py` (from-import,string-module-ref); `tests/unit/core/test_phase25.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ui-onboarding-steps-py"></a>
### File `src/aria/ui/onboarding/steps.py`
- File Path: `src/aria/ui/onboarding/steps.py`
- Role Summary: Onboarding step definitions.
- Key Classes/Functions: classes=`OnboardingStep` | functions=`get_ordered_steps`, `get_step`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: step_id. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `pydantic`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-25-ui-integration.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/ui/onboarding/__init__.py` (from-import,string-module-ref); `src/aria/ui/onboarding/manager.py` (from-import,string-module-ref); `tests/unit/core/test_phase25.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ui-pages-1-dashboard-py"></a>
### File `src/aria/ui/pages/1_Dashboard.py`
- File Path: `src/aria/ui/pages/1_Dashboard.py`
- Role Summary: Dashboard page - Main overview with metrics and recent activity.
- Key Classes/Functions: functions=`_load_chart_data`, `_load_metrics`, `_load_metrics_local`, `_load_recent_tasks`, `_load_recent_tasks_local`, `_load_system_health`, `main`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.ui.i18n`, `aria.ui.services.api_client` | external=`__future__`, `datetime`, `json`, `logging`, `pathlib`, `streamlit`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: Executable module with __main__ guard.

<a id="file-src-aria-ui-pages-2-jobs-py"></a>
### File `src/aria/ui/pages/2_Jobs.py`
- File Path: `src/aria/ui/pages/2_Jobs.py`
- Role Summary: Jobs page - Job management and application tracking.
- Key Classes/Functions: functions=`_extract_job`, `_get_mock_jobs`, `_load_jobs`, `_load_jobs_local`, `_render_job_card`, `main`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: url, job. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.plugins.job_apply.models.job`, `aria.ui.i18n`, `aria.ui.services.api_client` | external=`__future__`, `datetime`, `logging`, `pathlib`, `streamlit`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: Executable module with __main__ guard.

<a id="file-src-aria-ui-pages-3-settings-py"></a>
### File `src/aria/ui/pages/3_Settings.py`
- File Path: `src/aria/ui/pages/3_Settings.py`
- Role Summary: Settings page - Application configuration and preferences.
- Key Classes/Functions: functions=`main`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.ui.i18n` | external=`__future__`, `streamlit`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: Executable module with __main__ guard.

<a id="file-src-aria-ui-pages-4-analytics-py"></a>
### File `src/aria/ui/pages/4_Analytics.py`
- File Path: `src/aria/ui/pages/4_Analytics.py`
- Role Summary: Analytics page - Learning and execution metrics visualization.
- Key Classes/Functions: functions=`_generate_application_chart_data`, `_generate_skill_chart_data`, `_generate_success_rate_data`, `_load_analytics_data`, `_load_analytics_local`, `_load_learning_details`, `_load_learning_local`, `main`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: period, total, successful. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.ui.i18n`, `aria.ui.services.api_client` | external=`__future__`, `datetime`, `json`, `logging`, `pathlib`, `streamlit`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: Executable module with __main__ guard.

<a id="file-src-aria-ui-pages-init-py"></a>
### File `src/aria/ui/pages/__init__.py`
- File Path: `src/aria/ui/pages/__init__.py`
- Role Summary: Package initializer: تنظیم namespace/export و wiring اولیه.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: No explicit imports detected (or dynamic/runtime imports only).
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.
- Parse Notes: `syntax_error: invalid non-printable character U+FEFF line=1`

<a id="file-src-aria-ui-services-init-py"></a>
### File `src/aria/ui/services/__init__.py`
- File Path: `src/aria/ui/services/__init__.py`
- Role Summary: UI Services - Backend connection layer.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.ui.services.api_client`, `aria.ui.services.websocket_client`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ui-services-api-client-py"></a>
### File `src/aria/ui/services/api_client.py`
- File Path: `src/aria/ui/services/api_client.py`
- Role Summary: API Client for ARIA UI - connects to FastAPI backend.
- Key Classes/Functions: classes=`APIClient` | functions=`__init__`, `client`, `close`, `extract_job`, `get_analytics`, `get_jobs`, `get_metrics`, `get_task`, `health_check`, `pause_task`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: base_url, goal, domain, task_id, action, reason, status, url. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config` | external=`__future__`, `httpx`, `logging`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/ui/app.py` (from-import,string-module-ref); `src/aria/ui/hooks/use_websocket.py` (from-import,string-module-ref); `src/aria/ui/pages/1_Dashboard.py` (from-import,string-module-ref); `src/aria/ui/pages/2_Jobs.py` (from-import,string-module-ref); `src/aria/ui/pages/4_Analytics.py` (from-import,string-module-ref); `src/aria/ui/services/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ui-services-websocket-client-py"></a>
### File `src/aria/ui/services/websocket_client.py`
- File Path: `src/aria/ui/services/websocket_client.py`
- Role Summary: WebSocket Client for ARIA UI - real-time updates from backend.
- Key Classes/Functions: classes=`WebSocketClient` | functions=`__init__`, `_listen`, `_reconnect`, `connect`, `create_streamlit_ws_handler`, `disconnect`, `handler`, `is_connected`, `send`, `send_chat_message`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: on_screenshot, on_event, on_hitl_request, on_step_update, on_status_change, url, on_message, on_connect. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config` | external=`__future__`, `asyncio`, `collections`, `json`, `logging`, `typing`, `websockets`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/ui/services/__init__.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: event ناقص/تکراری، reconnect loop، UI stale state.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: Realtime contract-sensitive; stale/missing events possible.

<a id="file-src-aria-ui-styles-animations-css"></a>
### File `src/aria/ui/styles/animations.css`
- File Path: `src/aria/ui/styles/animations.css`
- Role Summary: UI style/theme asset.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Style/theme selectors and visual tokens. | outputs=Visual behaviors applied in UI.
- Dependencies: N/A (non-Python asset).
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ui-styles-dark-css"></a>
### File `src/aria/ui/styles/dark.css`
- File Path: `src/aria/ui/styles/dark.css`
- Role Summary: UI style/theme asset.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Style/theme selectors and visual tokens. | outputs=Visual behaviors applied in UI.
- Dependencies: N/A (non-Python asset).
- Used By (Across Repo): `Docs/English/phases/phase-08-ui.md` (string-path-ref); `Docs/Persian/phases/phase-08-ui.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ui-styles-design-tokens-css"></a>
### File `src/aria/ui/styles/design-tokens.css`
- File Path: `src/aria/ui/styles/design-tokens.css`
- Role Summary: UI style/theme asset.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Style/theme selectors and visual tokens. | outputs=Visual behaviors applied in UI.
- Dependencies: N/A (non-Python asset).
- Used By (Across Repo): `Docs/Persian/phases/phase-24-ui-design-spec.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ui-styles-rtl-css"></a>
### File `src/aria/ui/styles/rtl.css`
- File Path: `src/aria/ui/styles/rtl.css`
- Role Summary: UI style/theme asset.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Style/theme selectors and visual tokens. | outputs=Visual behaviors applied in UI.
- Dependencies: N/A (non-Python asset).
- Used By (Across Repo): `Docs/English/phases/phase-08-ui.md` (string-path-ref); `Docs/Persian/phases/phase-08-ui.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-ui-styles-theme-css"></a>
### File `src/aria/ui/styles/theme.css`
- File Path: `src/aria/ui/styles/theme.css`
- Role Summary: UI style/theme asset.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Style/theme selectors and visual tokens. | outputs=Visual behaviors applied in UI.
- Dependencies: N/A (non-Python asset).
- Used By (Across Repo): `Docs/English/phases/phase-08-ui.md` (string-path-ref); `Docs/Persian/phases/phase-08-ui.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: state/UI mismatch یا action/rendering regression.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-utils-init-py"></a>
### File `src/aria/utils/__init__.py`
- File Path: `src/aria/utils/__init__.py`
- Role Summary: Shared utilities and helpers.
- Key Classes/Functions: No prominent symbols extracted.
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: runtime context/config. | outputs=Python objects/events/results based on call path.
- Dependencies: No explicit imports detected (or dynamic/runtime imports only).
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-utils-audit-py"></a>
### File `src/aria/utils/audit.py`
- File Path: `src/aria/utils/audit.py`
- Role Summary: Shared AuditLogger for compliance audit trail.
- Key Classes/Functions: classes=`AuditLogger` | functions=`__init__`, `_append`, `_get_log_path`, `get_audit_logger`, `get_audit_trail`, `log_compliance`, `log_deletion`, `log_forgetting`, `log_ownership`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: audit_dir, entry, failure_id, owner_layer, recovery_strategy, resolved, details, category. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.utils.logging` | external=`__future__`, `datetime`, `json`, `pathlib`, `typing`
- Used By (Across Repo): `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/routes/audit.py` (from-import,string-module-ref); `src/aria/decay/forgetting.py` (from-import,string-module-ref); `src/aria/governance/deletion.py` (from-import,string-module-ref); `src/aria/ownership/manager.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-utils-events-py"></a>
### File `src/aria/utils/events.py`
- File Path: `src/aria/utils/events.py`
- Role Summary: Event emission utilities for ARIA.
- Key Classes/Functions: classes=`EventEmitter` | functions=`child_context`, `emit`, `emit_brain_event`, `emit_hand_event`, `emit_human_event`, `event_context`, `get_context`, `model_context`, `step_context`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: session_id, trace_id, event_type, payload, metadata, parent_event_id, step_id, model_id. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.core.events.keying`, `aria.core.events.validator`, `aria.events.bus`, `aria.models.events`, `aria.utils.logging` | external=`__future__`, `collections`, `contextlib`, `contextvars`, `typing`, `uuid`
- Used By (Across Repo): `Docs/English/phases/phase-01-events-data.md` (string-path-ref); `Docs/English/phases/phase-02-memory.md` (string-module-ref); `Docs/English/phases/phase-03-brain.md` (string-module-ref); `Docs/English/phases/phase-04-eye.md` (string-module-ref); `Docs/English/phases/phase-05-hand.md` (string-module-ref); `Docs/English/phases/phase-06-job-apply.md` (string-module-ref); `Docs/English/phases/phase-07-learning.md` (string-module-ref); `Docs/English/phases/phase-10-safety.md` (string-module-ref); `Docs/English/phases/phase-11-vendor-integrations.md` (string-module-ref); `Docs/English/phases/phase-12-completion.md` (string-module-ref); ... (+42 more)
- Why This File Matters in Runtime: این فایل روی رفتار functional اصلی اثر دارد و باید سریع بررسی شود.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `MEDIUM`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-utils-logging-py"></a>
### File `src/aria/utils/logging.py`
- File Path: `src/aria/utils/logging.py`
- Role Summary: Structured logging utilities for ARIA.
- Key Classes/Functions: classes=`LogContext` | functions=`__enter__`, `__exit__`, `__init__`, `_add_trace_context`, `_redact_pii`, `configure_logging`, `ensure_utf8_stdio`, `get_logger`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: logger, method_name, event_dict, env, name, session_id, user_id, trace_id. | outputs=Python objects/events/results based on call path.
- Dependencies: internal=`aria.config`, `aria.core.safety` | external=`__future__`, `logging`, `opentelemetry`, `os`, `structlog`, `sys`, `types`, `typing`
- Used By (Across Repo): `BRAIN_REFACTOR_REPORT.md` (string-path-ref); `Docs/English/phases/phase-00-foundation.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-01-events-data.md` (string-module-ref); `Docs/English/phases/phase-02-memory.md` (string-module-ref); `Docs/English/phases/phase-03-brain.md` (string-module-ref); `Docs/English/phases/phase-04-eye.md` (string-module-ref); `Docs/English/phases/phase-05-hand.md` (string-module-ref); `Docs/English/phases/phase-06-job-apply.md` (string-module-ref); `Docs/English/phases/phase-07-learning.md` (string-module-ref); `Docs/English/phases/phase-10-safety.md` (string-module-ref); ... (+204 more)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-utils-net-py"></a>
### File `src/aria/utils/net.py`
- File Path: `src/aria/utils/net.py`
- Role Summary: Network/text utilities (domain extraction, URL helpers).
- Key Classes/Functions: functions=`_is_valid_domain`, `_normalize_host`, `_strip_trailing_punctuation`, `extract_domains`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: value, host, text. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `re`, `urllib`
- Used By (Across Repo): `Docs/Persian/phases/phase-03-brain.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/api/websocket/server.py` (from-import,string-module-ref); `src/aria/core/brain/extraction/offers.py` (from-import,string-module-ref); `src/aria/core/brain/graph.py` (from-import,string-module-ref); `src/aria/core/brain/nodes/executor.py` (from-import,string-module-ref); `src/aria/core/brain/nodes/planner.py` (from-import,string-module-ref); `src/aria/core/brain/planning/web_extraction.py` (from-import,string-module-ref); `src/aria/core/brain/playbooks/web_extraction.py` (from-import,string-module-ref); `tests/unit/test_domain_extraction.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-utils-numbers-py"></a>
### File `src/aria/utils/numbers.py`
- File Path: `src/aria/utils/numbers.py`
- Role Summary: Numeric normalization utilities (Persian/Arabic digits, prices, percentages).
- Key Classes/Functions: functions=`normalize_digits`, `normalize_percentage_to_int`, `normalize_price_to_int`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: text, value. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `re`, `typing`
- Used By (Across Repo): `Docs/Persian/phases/phase-05-hand.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/brain/extraction/offers.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-utils-paths-py"></a>
### File `src/aria/utils/paths.py`
- File Path: `src/aria/utils/paths.py`
- Role Summary: Path helpers for runtime artifacts (reports, Desktop resolution, hashing).
- Key Classes/Functions: functions=`next_run_output_dir`, `resolve_desktop_path`, `sha256_file`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: path. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `hashlib`, `os`, `pathlib`, `re`, `sys`
- Used By (Across Repo): `Docs/Persian/phases/phase-14-artifacts.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/brain/extraction/offers.py` (from-import,string-module-ref); `src/aria/core/brain/graph.py` (from-import,string-module-ref); `src/aria/core/brain/nodes/executor.py` (from-import,string-module-ref); `src/aria/core/brain/postconditions.py` (from-import,string-module-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

<a id="file-src-aria-utils-tracing-py"></a>
### File `src/aria/utils/tracing.py`
- File Path: `src/aria/utils/tracing.py`
- Role Summary: OpenTelemetry tracing setup for ARIA.
- Key Classes/Functions: functions=`configure_tracing`, `get_tracer`
- Inputs/Outputs: inputs=Primary inputs inferred from signatures: env, service_name, otlp_endpoint, name. | outputs=Python objects/events/results based on call path.
- Dependencies: external=`__future__`, `opentelemetry`, `os`, `typing`
- Used By (Across Repo): `Docs/English/phases/phase-00-foundation.md` (string-path-ref); `Docs/English/phases/phase-13-observability.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-00-foundation.md` (string-path-ref); `Docs/Persian/phases/phase-13-observability.md` (string-module-ref,string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-path-ref)
- Why This File Matters in Runtime: این فایل غالبا پشتیبان است و اثر خرابی آن محلی تر است.
- Failure Clues (اگر این بخش خراب شود چه علائمی می بینیم): علائم: regression رفتاری یا contract drift در دامنه فایل.
- Debug Priority (چه زمانی اول این فایل چک شود): `LOW`
- Risk Hints: No elevated runtime risk hint inferred from path patterns.

## Symptom -> Probable File Matrix (برای ریشه یابی سریع خطا)

| Symptom | Probable Files/Folders (priority ordered) | Triage Note |
|---|---|---|
| WebSocket issues (disconnect/order/missing events) | [`src/aria/adapters/kafka/__init__.py`](#file-src-aria-adapters-kafka-init-py), [`src/aria/adapters/kafka/consumer.py`](#file-src-aria-adapters-kafka-consumer-py), [`src/aria/adapters/kafka/event_bus.py`](#file-src-aria-adapters-kafka-event-bus-py), [`src/aria/adapters/kafka/init_topics.py`](#file-src-aria-adapters-kafka-init-topics-py), [`src/aria/adapters/kafka/topics.py`](#file-src-aria-adapters-kafka-topics-py), [`src/aria/api/websocket/__init__.py`](#file-src-aria-api-websocket-init-py) | ابتدا contract/event ordering و reconnect path بررسی شود. |
| HITL timeout or resume failures | [`src/aria/adapters/redis/session.py`](#file-src-aria-adapters-redis-session-py), [`src/aria/adapters/redis/state_store.py`](#file-src-aria-adapters-redis-state-store-py), [`src/aria/api/routes/hitl.py`](#file-src-aria-api-routes-hitl-py), [`src/aria/core/brain/nodes/hitl.py`](#file-src-aria-core-brain-nodes-hitl-py), [`src/aria/core/brain/state.py`](#file-src-aria-core-brain-state-py), [`src/aria/core/hand/windows/state_manager.py`](#file-src-aria-core-hand-windows-state-manager-py) | timeout lifecycle، correlation و terminal transitions را بررسی کنید. |
| Redis state drift / session inconsistency | [`src/aria/adapters/redis/__init__.py`](#file-src-aria-adapters-redis-init-py), [`src/aria/adapters/redis/memory.py`](#file-src-aria-adapters-redis-memory-py), [`src/aria/adapters/redis/session.py`](#file-src-aria-adapters-redis-session-py), [`src/aria/adapters/redis/state_store.py`](#file-src-aria-adapters-redis-state-store-py), [`src/aria/config/redis.py`](#file-src-aria-config-redis-py), [`src/aria/core/brain/state.py`](#file-src-aria-core-brain-state-py) | state versioning/atomicity و race conditions اولویت دارند. |
| Planner/Reasoner nondeterministic behavior | [`src/aria/core/brain/__init__.py`](#file-src-aria-core-brain-init-py), [`src/aria/core/brain/capability_specs.py`](#file-src-aria-core-brain-capability-specs-py), [`src/aria/core/brain/coordination.py`](#file-src-aria-core-brain-coordination-py), [`src/aria/core/brain/executor_core.py`](#file-src-aria-core-brain-executor-core-py), [`src/aria/core/brain/extraction/offers.py`](#file-src-aria-core-brain-extraction-offers-py), [`src/aria/core/brain/graph.py`](#file-src-aria-core-brain-graph-py) | schema contracts + terminal funnel + fallback logic را چک کنید. |
| Desktop action misfire / wrong target window | [`src/aria/adapters/desktop/__init__.py`](#file-src-aria-adapters-desktop-init-py), [`src/aria/adapters/desktop/adapter.py`](#file-src-aria-adapters-desktop-adapter-py), [`src/aria/core/hand/guards/desktop_guard.py`](#file-src-aria-core-hand-guards-desktop-guard-py), [`src/aria/core/hand/uiref_resolver.py`](#file-src-aria-core-hand-uiref-resolver-py), [`src/aria/core/hand/windows/__init__.py`](#file-src-aria-core-hand-windows-init-py), [`src/aria/core/hand/windows/action_executor.py`](#file-src-aria-core-hand-windows-action-executor-py) | window scope ambiguity و stabilization/focus checks را بررسی کنید. |
| API latency spikes / timeout | [`src/aria/adapters/__init__.py`](#file-src-aria-adapters-init-py), [`src/aria/adapters/browser/__init__.py`](#file-src-aria-adapters-browser-init-py), [`src/aria/adapters/browser/adapter.py`](#file-src-aria-adapters-browser-adapter-py), [`src/aria/adapters/browser/form_filler.py`](#file-src-aria-adapters-browser-form-filler-py), [`src/aria/adapters/crawler/__init__.py`](#file-src-aria-adapters-crawler-init-py), [`src/aria/adapters/cursor/__init__.py`](#file-src-aria-adapters-cursor-init-py) | upstream adapter latency + retry policy + queue pressure را چک کنید. |
| Security or policy bypass suspicion | [`src/aria/config/safety.py`](#file-src-aria-config-safety-py), [`src/aria/core/brain/policy_evaluator.py`](#file-src-aria-core-brain-policy-evaluator-py), [`src/aria/core/learning/policy_learner.py`](#file-src-aria-core-learning-policy-learner-py), [`src/aria/core/safety/__init__.py`](#file-src-aria-core-safety-init-py), [`src/aria/core/safety/captcha_handler.py`](#file-src-aria-core-safety-captcha-handler-py), [`src/aria/core/safety/domain_policy.py`](#file-src-aria-core-safety-domain-policy-py) | policy enforcement chain و audit trail را end-to-end بررسی کنید. |
| Memory/context inconsistency | [`src/aria/adapters/redis/memory.py`](#file-src-aria-adapters-redis-memory-py), [`src/aria/cli/commands/memory.py`](#file-src-aria-cli-commands-memory-py), [`src/aria/config/memory.py`](#file-src-aria-config-memory-py), [`src/aria/core/hand/idempotency/memory_store.py`](#file-src-aria-core-hand-idempotency-memory-store-py), [`src/aria/core/memory/__init__.py`](#file-src-aria-core-memory-init-py), [`src/aria/core/memory/consolidation.py`](#file-src-aria-core-memory-consolidation-py) | context budget/normalization/consolidation contract را بررسی کنید. |

## Coverage & Verification
- Canonical inventory source: `rg --files src/aria`
- Validation policy:
  - همه فایل های inventory باید در File Catalog حاضر باشند.
  - تعداد sectionهای فایل نباید بیشتر/کمتر از inventory باشد.
  - هر فایل باید `Used By` یا `No direct inbound reference found` داشته باشد.
- Coverage JSON artifact: `outputs/aria_report_coverage.json`
- Result: coverage_pass=`True`, schema_pass=`True`, usage_pass=`True`
- Counts: missing_files=`0`, extra_sections=`0`, files_without_usage_statement=`0`

### Repro Command
```powershell
Set-Location D:\Projects\WorkFinder
$env:PYTHONPATH='src'
python scripts/generate_aria_codebase_report.py --root src/aria --repo-root . --out src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md --coverage-out outputs/aria_report_coverage.json --lang fa
```

## Known Blind Spots
- Dynamic imports/runtime reflection ممکن است همه inbound referenceها را نشان ندهد.
- ارجاع های غیرمستقیم از deployment scripts ممکن است text-only باشند.
- مسیر `vendor/` در usage scan حذف شده تا نویز third-party کم شود.
- این گزارش static heuristic است و جایگزین code review عمیق نیست.
