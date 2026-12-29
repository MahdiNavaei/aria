# مستندات پروژه ARIA (WorkFinder)

> **ARIA** — Adaptive Reasoning & Intelligent Automation
> 
> یک **دستیار شخصی AI قابل گسترش** که از اشتباهاتش یاد می‌گیرد و می‌تواند کارهای مختلف انجام دهد: از اپلای کردن شغل تا کدنویسی با Cursor و اتوماسیون Desktop.

---

## فهرست سندها

### 🏗️ معماری و Vision

| سند | توضیح |
|-----|--------|
| [architecture.md](architecture.md) | **نمای کلی معماری:** Brain / Hand / Eye / HITL / Learning، اصول طراحی، دیاگرام‌ها |
| [extensibility-architecture.md](extensibility-architecture.md) | **معماری قابل گسترش:** Plugin system، Domain plugins، Task Router، Multi-domain، **MCP Protocol** |
| [unified-memory.md](unified-memory.md) | **سیستم حافظهٔ یکپارچه:** Working/Episodic/Semantic memory، Cross-domain learning، **Mem0 integration** |
| [user-context.md](user-context.md) | **مدیریت context کاربر:** Profile، Preferences، Personalization |
| [ui-design.md](ui-design.md) | **🆕 طراحی UI:** Chat Panel، Live View، HITL Panel، Dashboard، WebSocket streaming |
| [data-infrastructure.md](data-infrastructure.md) | **🆕 زیرساخت داده:** Kafka (Event Bus)، Redis (State)، Storage (Artifacts) |

### ⚙️ مدل‌ها و منابع

| سند | توضیح |
|-----|--------|
| [runtime-models.md](runtime-models.md) | **مدل‌های LLM/VLM لوکال (Ollama):** نگاشت نقش Brain، Eye، Coder، ML |
| [system-specs.md](system-specs.md) | **مشخصات سیستم و محدودیت‌ها:** RAM، GPU، VRAM |
| [model-management-strategy.md](model-management-strategy.md) | **استراتژی مدیریت مدل‌ها:** چند مدل هم‌زمان، cold start، پیکربندی |
| [references-and-tools.md](references-and-tools.md) | **مراجع و ابزارها:** پروژه‌های مشابه، ابزارهای پیشنهادی، **Clone vs Idea**، LangGraph، Mem0، MCP |

### 💻 کیفیت کد و ساختار

| سند | توضیح |
|-----|--------|
| [project-structure.md](project-structure.md) | **ساختار پوشه‌بندی:** core، plugins، adapters، api، tests |
| [code-standards.md](code-standards.md) | **استانداردهای کیفیت کد:** SOLID، Clean Code، Type Hints، Testing |

### تصمیم‌های معماری (ADR)

| سند | موضوع |
|-----|--------|
| [adr/ADR-001-event-sourcing.md](adr/ADR-001-event-sourcing.md) | Event-Sourcing برای Execution Trace (Kafka/Redpanda) |
| [adr/ADR-002-brain-hand-capability-contract.md](adr/ADR-002-brain-hand-capability-contract.md) | جداسازی Brain و Hand با Capability Contract |
| [adr/ADR-003-uiref-multi-locator.md](adr/ADR-003-uiref-multi-locator.md) | UIRef به‌عنوان Semantic Anchor با Multi-Locator |
| [adr/ADR-004-skills-vs-policies.md](adr/ADR-004-skills-vs-policies.md) | Skills و Policies به‌عنوان Artifactهای جدا |
| [adr/ADR-005-artifact-store-refs-only.md](adr/ADR-005-artifact-store-refs-only.md) | Artifact Store خارج از Event Bus (فقط ref در event) |
| [adr/ADR-006-hitl-first-class.md](adr/ADR-006-hitl-first-class.md) | Human-in-the-Loop به‌عنوان ابزار رسمی |
| [adr/ADR-007-vision-fallback.md](adr/ADR-007-vision-fallback.md) | Vision (Eye) فقط در مسیر Failure/Ambiguity |
| [adr/ADR-008-content-addressed-refs.md](adr/ADR-008-content-addressed-refs.md) | ارجاع‌های Content-Addressed برای Snapshot (SHA-256) |
| [adr/ADR-009-safety-gates.md](adr/ADR-009-safety-gates.md) | Safety Gates برای قابلیت‌های پرریسک |
| [adr/ADR-010-metrics-and-success-criteria.md](adr/ADR-010-metrics-and-success-criteria.md) | **متریک‌ها و معیار موفقیت** (سبک) |
| **[adr/README.md](adr/README.md)** | **ایندکس ADR:** نقشهٔ ADR → لایه (Brain/Hand/Eye/Learning/Safety)، Non-Goals صریح، لینک به ADR-010 |

### مشخصات فنی — اجزای سیستم

| سند | توضیح |
|-----|--------|
| [contracts-and-schemas.md](contracts-and-schemas.md) | **قراردادها و اسکیماها:** UIRef، Skill، Policy، ExecutionState، CapabilityCall، Brain↔Hand Interface |
| [event-model.md](event-model.md) | مشخصات Event Model: topicها، schema، correlation، Producer/Consumer، Canonical Timeline |
| [artifact-store.md](artifact-store.md) | مشخصات Artifact Store: دسته‌بندی، naming، lifecycle، retention |
| [capability-catalog.md](capability-catalog.md) | کاتالوگ قابلیت‌ها: MVP + نسخهٔ اصلاح‌شده با JD↔Resume Matching |
| [tool-adapter-contract.md](tool-adapter-contract.md) | قرارداد Tool Adapter: interface، خطاها، Safety Gates، UIRef، Cursor/Molbot |
| [error-taxonomy.md](error-taxonomy.md) | **طبقه‌بندی خطاها:** همهٔ error codes، دسته‌ها، recoverable، actions |

### مشخصات فنی — Matching و Learning

| سند | توضیح |
|-----|--------|
| [matching-spec.md](matching-spec.md) | **JD↔Resume Matching:** لایه‌های scoring، hard filters، LLM justification، آستانه‌ها، evidence |
| [learning-loop.md](learning-loop.md) | طراحی Learning Loop: سیگنال‌ها، واحدهای یادگیری، promotion، **safeguards و anti-poison** |
| [outcome-tracking.md](outcome-tracking.md) | **ردیابی نتایج:** applied → interview → offer، calibration، analysis |

### مشخصات فنی — کیفیت و تست

| سند | توضیح |
|-----|--------|
| [testing-strategy.md](testing-strategy.md) | **استراتژی تست:** Unit، Integration، E2E، Regression، coverage targets |
| [replay-and-regression.md](replay-and-regression.md) | **Replay و Regression:** Golden Traces، diff، metrics، CI integration |

### مشخصات فنی — ایمنی و عملیات

| سند | توضیح |
|-----|--------|
| [safety-and-guardrails.md](safety-and-guardrails.md) | Safety & Guardrails: طبقه‌بندی ریسک، دامنه، captcha، PII، audit |
| [observability.md](observability.md) | **Observability:** Logging، Metrics (Prometheus)، Tracing، Dashboards، Alerting |
| [configuration.md](configuration.md) | **مدیریت پیکربندی:** .env، secrets، feature flags، validation |
| [deployment-guide.md](deployment-guide.md) | **راهنمای استقرار:** Local setup، Docker، Production، troubleshooting |

---

## مسیر مطالعه پیشنهادی

### سطح ۱: درک معماری (مطالعه اول)
1. [architecture.md](architecture.md) — نمای کلی، Vision، UI/Data layers
2. [extensibility-architecture.md](extensibility-architecture.md) — Plugin system، **MCP Protocol**
3. [ui-design.md](ui-design.md) — **🆕** طراحی UI و HITL
4. [data-infrastructure.md](data-infrastructure.md) — **🆕** Kafka/Redis/Storage
5. [references-and-tools.md](references-and-tools.md) — **Clone vs Idea**، ابزارها

### سطح ۲: قراردادها و اجزا (قبل از کدنویسی)
6. [contracts-and-schemas.md](contracts-and-schemas.md) — **ضروری برای کد**
7. [unified-memory.md](unified-memory.md) — Memory system، **Mem0 integration**
8. [event-model.md](event-model.md) — Kafka events
9. [capability-catalog.md](capability-catalog.md) — لیست قابلیت‌ها
10. [error-taxonomy.md](error-taxonomy.md) — error codes

### سطح ۳: Matching و Logic (کدنویسی Brain)
11. [matching-spec.md](matching-spec.md) — JD↔Resume
12. [learning-loop.md](learning-loop.md) — یادگیری از Kafka events، safeguards

### سطح ۴: کیفیت و عملیات (قبل از Production)
13. [project-structure.md](project-structure.md) — ساختار پوشه‌ها (شامل ui/)
14. [code-standards.md](code-standards.md) — استانداردهای کد
15. [testing-strategy.md](testing-strategy.md) — تست
16. [replay-and-regression.md](replay-and-regression.md) — regression
17. [observability.md](observability.md) — logging/metrics
18. [configuration.md](configuration.md) — config
19. [deployment-guide.md](deployment-guide.md) — deploy

### سطح ۵: مرجع
- [safety-and-guardrails.md](safety-and-guardrails.md) + [adr/](adr/) — تصمیم‌ها
- [runtime-models.md](runtime-models.md) — مدل‌های LLM/VLM
- [outcome-tracking.md](outcome-tracking.md) — بعد از MVP
- [system-specs.md](system-specs.md) — محدودیت‌های سخت‌افزار
- [model-management-strategy.md](model-management-strategy.md) — مدیریت مدل‌ها
