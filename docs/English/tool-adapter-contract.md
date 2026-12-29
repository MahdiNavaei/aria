---
title: "Tool Adapter Contract Specification"
version: v2
date: "2026-02-02"
---

# Tool Adapter Contract Specification

**Version:** v1 (2026-01-31)

## 1) Purpose

این سند قرارداد استاندارد بین **Hand (Executor)** و **Tool Adapters** را تعریف می‌کند تا:

- ابزارهای مختلف (Browser RPA، Desktop RPA، Molbot tools، Cursor/IDE، API integrations) بدون تغییر Brain اضافه شوند
- قابلیت‌ها (capabilities) به شکل قابل پیش‌بینی و testable اجرا شوند
- اجرای ابزارها deterministic‌تر، قابل replay و قابل observability شود
- توسعه‌ی آینده (MLOps، CI/CD، sandboxing، credential handling) از الان پایه داشته باشد

## 2) Design Goals

- **Interchangeability:** یک capability بتواند با چند adapter backend اجرا شود (در صورت امکان).
- **Deterministic execution:** ابزار "تصمیم" نمی‌گیرد، فقط اجرا می‌کند.
- **Strong observability:** هر اجرا باید traceable باشد (execution_id، latency، error_code).
- **Safety-first:** ابزار نباید اکشن پرریسک را بدون gate اجرا کند.
- **Extensible:** افزودن ابزار جدید باید با minimal footprint باشد.
- **Testability:** امکان mock کردن adapter و نوشتن integration tests فراهم باشد.

## 3) Adapter Model

### 3.1 Adapter Types (Classifications)

- **UI Automation Adapters:** Browser automation (Playwright / Selenium)، Desktop automation (WinAppDriver / UIA / pywinauto)
- **Agent Toolkits:** Molbot tools (به عنوان toolkit provider)
- **IDE/Dev Adapters:** Cursor adapter (chat + apply patch + run tests)، GitHub adapter (PR create، issue read)
- **External API Adapters:** Email (read-only یا send با gates)، Calendar، HR platforms APIs (اگر وجود داشته باشد)
- **ML/AI Service Adapters (future):** Embeddings/vector store، OCR service، Classifier service (job relevance)

**نکته:** Molbot "دست" نیست، بلکه "ابزار در دست" است. پس در این قرارداد، Molbot هم یک adapter/provider محسوب می‌شود.

## 4) Capability → Adapter Resolution

### 4.1 Capability Catalog Ownership

Brain capabilityها را تولید می‌کند (نام + پارامترها). Hand مسئول انتخاب adapter مناسب است.

### 4.2 Selection Strategy (Recommended)

- **Hard constraints:** environment type (web/desktop/ide)، domain allowlist، tool availability
- **Soft preferences:** reliability score per adapter/capability، latency budgets، cost budgets
- **Fallback ordering:** primary adapter → secondary → human handoff

### 4.3 Adapter Metadata Required

هر adapter باید اعلام کند: **adapter_id**، **supported_capabilities[]**، **environment** (web/desktop/ide/api)، **risk_profile** (allowed high-risk? gated?)، **resource_requirements** (headless browser, GPU, etc.).

## 5) Standard Adapter Interface (Conceptual Contract)

### 5.1 Required Methods (Logical)

هر adapter باید این قابلیت‌ها را پشتیبانی کند (مفهومی/قراردادی):

- **init/session:** ایجاد session با context مشخص (proxy، profile، viewport، workspace)
- **execute(capability_call, execution_context):** اجرای capability؛ بازگرداندن ExecutionResult استاندارد
- **collect_observation():** تولید observation شامل refs (screenshot/dom/logs)
- **teardown():** cleanup منابع (browser instance، temp files)

### 5.2 ExecutionResult (Standard Semantics)

ExecutionResult باید حداقل شامل: **success** (bool)، **output** (object)، **error** ({code, message, recoverable, category})، **metrics** ({latency_ms, retries, cost})، **refs** ({observation_ref, screenshot_ref, dom_snapshot_ref, logs_ref}). توجه: payload سنگین در refs است، نه در خود رویداد.

## 6) Error Handling Contract

### 6.1 Error Categories

UI_NOT_FOUND، UI_INTERCEPTED، TIMEOUT، NAVIGATION_FAILED، PERMISSION_DENIED، BLOCKER_DETECTED (captcha/login wall)، TOOL_CRASH، INVALID_PARAMETERS، SAFETY_BLOCKED.

### 6.2 Recoverability Rules

Adapter باید صریح اعلام کند: **recoverable = true:** Brain می‌تواند retry/vision/human کند؛ **recoverable = false:** abort یا require_human.

### 6.3 Idempotency Signals

برای capabilityهای side-effect (submit/upload/send): adapter باید idempotency_key را قبول کند یا "already_done" را تشخیص دهد و گزارش کند.

## 7) Safety Gates in Adapter Layer

Adapter باید **هرگز** gates را دور نزند.

### 7.1 Required Safety Checks

domain allowlist enforcement؛ high-risk capability requires confirmation token (از Brain/HITL)؛ rate limiting (در adapter یا upstream).

### 7.2 Captcha Policy

adapter نباید bypass کند؛ باید blocker را تشخیص دهد و **BLOCKER_DETECTED(captcha)** برگرداند.

## 8) UIRef Resolution Responsibilities

### 8.1 Where resolution happens

resolve کردن locatorها داخل Hand/adapter انجام می‌شود، نه در Brain.

### 8.2 Multi-locator Strategy

Adapter باید بتواند locatorهای مختلف را امتحان کند: dom selectors (css/xpath/role/text)، vision bbox (اگر adapter از overlay click پشتیبانی می‌کند)، human-provided coordinates.

### 8.3 Evidence Capture

هر شکست در resolve باید evidence بدهد: screenshot_ref + dom_snapshot_ref (حداقل در failure).

## 9) Observability & Telemetry Contract (MLOps-friendly)

### 9.1 Metrics (Required)

هر execution باید metricهای زیر را پر کند: latency_ms، attempt_count، timeout_ms (effective)، error_code (اگر fail)، tool_id/adapter_id، domain/page_signature (اگر web).

### 9.2 Structured Logs (Optional but Recommended)

logs باید correlation IDs را شامل شوند: session_id, trace_id, execution_id؛ logs باید قابل ref شدن باشند (logs_ref).

### 9.3 Cost Tracking (Future-proof)

برای ابزارهایی که هزینه دارند (API tools): cost_estimate و token_usage (اگر وجود دارد).

## 10) Sandboxing & Security Contract

### 10.1 Isolation Levels

Adapter باید بتواند در یکی از این modeها اجرا شود: local user mode (MVP)، container sandbox mode (recommended)، VM/remote runner mode (enterprise).

### 10.2 Secrets Handling

adapter نباید secrets را در event/log خام بنویسد؛ secrets فقط از secure store یا env تزریق می‌شوند؛ "redaction policy" باید روی logs اعمال شود.

### 10.3 Supply Chain Hardening (برای Molbot/toolkits)

pin versions؛ checksum verification (اختیاری)؛ allowlist برای tool names.

## 11) Cursor Adapter Spec (IDE/Agent Integration)

### 11.1 Supported Capabilities (Examples)

cursor.open_workspace، cursor.search_code، cursor.apply_patch، cursor.run_tests، cursor.read_errors، cursor.commit_changes (high-risk gate)، cursor.open_pr (high-risk gate).

### 11.2 Safety

write actions gated (apply_patch/commit/pr)؛ tests must run before commit (policy-driven).

### 11.3 Observability

diff_ref، test_log_ref، build_status output.

## 12) Molbot Toolkit Adapter Spec (Tools Provider)

### 12.1 What Molbot Provides

مجموعه‌ای از toolها (مثلاً web actions، parsing، file ops)، tool discovery / listing.

### 12.2 Contract Integration

Molbot به عنوان adapter "tool provider" ثبت می‌شود؛ Hand می‌تواند toolهای مولبوت را map کند به capabilityها؛ باید translation layer داشته باشیم: capability → molbot_tool_call، result → ExecutionResult.

### 12.3 Governance

policy باید تعیین کند کدام toolهای Molbot مجازند؛ برخی toolها ممکن است high-risk باشند (file delete, send network request…).

## 13) Desktop RPA Adapter (Future)

desktop.find_window، desktop.click، desktop.type، desktop.read_screen (با eye integration)، desktop.handle_dialog. **Safety considerations:** denylist مسیرهای خطرناک؛ block OS-level destructive actions by default.

## 14) External API Adapters (Future MLOps/Automation Boosters)

### 14.1 Email Adapter

read-only در MVP؛ send gated و با policy (anti-spam).

### 14.2 Job Board API Adapter

اگر سایت API رسمی دارد: extraction سریع‌تر و قابل اعتمادتر از UI؛ preferred over UI automation (policy preference).

### 14.3 Vector Store / Retrieval Adapter (MLOps)

برای: ذخیره job postings embedding، similarity search برای relevance، caching شرکت‌ها/پوزیشن‌ها. **Metrics:** retrieval latency، cache hit rate.

## 15) Testing Strategy for Adapters

### 15.1 Contract Tests (Must-have)

برای هر adapter: capability smoke tests، error mapping tests، snapshot evidence tests.

### 15.2 Integration Tests (Recommended)

در محیط sandbox؛ روی چند سایت نمونه.

### 15.3 Golden Trace Replay (Highly Recommended)

هر adapter باید بتواند روی traceهای مرجع run شود و regression سنجیده شود.

## 16) Versioning & Compatibility

هر adapter باید version داشته باشد؛ breaking changes در capability mapping نیازمند bump major در adapter contract.

## 17) Roadmap Extensions

- **Remote Runner / Queue-based execution:** اجرای Hand/Adapters روی workerهای جدا (مقیاس‌پذیری)
- **Policy-driven Adapter Selection:** انتخاب adapter با ruleها (مثلاً prefer API over UI)
- **Artifact Validation Pipeline (MLOps style):** وقتی learning artifact تولید کرد: offline validation، promote to stable via PR، rollback if regression
- **Security Posture Profiles:** strict (always human for high-risk)، balanced، aggressive (فقط برای محیط‌های تست)
- **Cost-aware Planning:** policy می‌تواند budget تعریف کند (tokens/time) و Brain مطابق آن تصمیم بگیرد.

## 18) MCP (Model Context Protocol) Integration

برای extensibility بهتر، adapters می‌توانند از **MCP** استفاده کنند.

### 18.1 چرا MCP؟

| مزیت | توضیح |
|------|-------|
| **استاندارد صنعتی** | Cursor و Claude از آن استفاده می‌کنند |
| **Tool Discovery** | Brain می‌تواند capabilities را auto-discover کند |
| **Standardized Protocol** | JSON-RPC over stdio/HTTP |
| **Safety Built-in** | `requires_confirmation` field در tool descriptor |

### 18.2 MCP Adapter Pattern

```python
# adapters/mcp/adapter.py
from mcp import Client

class MCPToolAdapter:
    """Adapter that wraps MCP servers as ARIA tools"""
    
    def __init__(self, server_name: str, mcp_client: Client):
        self.server = server_name
        self.client = mcp_client
    
    async def get_capabilities(self) -> list[str]:
        """Discover available capabilities from MCP server"""
        tools = await self.client.list_tools()
        return [f"{self.server}.{tool.name}" for tool in tools]
    
    async def execute(self, capability: str, params: dict) -> ExecutionResult:
        """Execute capability via MCP"""
        tool_name = capability.split(".")[-1]
        result = await self.client.call_tool(tool_name, params)
        
        return ExecutionResult(
            success=not result.isError,
            output=result.content,
            error=self._map_error(result) if result.isError else None
        )
```

### 18.3 MCP-based Plugins

هر domain plugin می‌تواند به‌عنوان MCP Server پیاده‌سازی شود:

```
┌───────────────────────────────────────────────────────────────────┐
│                         Brain                                     │
│                           │                                       │
│                           ▼                                       │
│                    MCP Client                                     │
│                           │                                       │
│         ┌─────────────────┼─────────────────┐                    │
│         ▼                 ▼                 ▼                    │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐              │
│  │ job_apply   │  │   cursor    │  │  desktop    │              │
│  │ MCP Server  │  │ MCP Server  │  │ MCP Server  │              │
│  └─────────────┘  └─────────────┘  └─────────────┘              │
│                                                                   │
└───────────────────────────────────────────────────────────────────┘
```

**جزئیات کامل:** [extensibility-architecture.md](extensibility-architecture.md)

---

## 19) Acceptance Criteria

- هر adapter بتواند ExecutionResult استاندارد تولید کند
- هر failure evidence حداقلی بدهد (screenshot/dom/log ref)
- high-risk actions بدون confirmation اجرا نشوند
- captcha همیشه BLOCKER_DETECTED شود نه bypass
- metrics پایه برای observability تولید شود
- امکان اضافه کردن Cursor/Molbot بدون تغییر Brain فراهم باشد
- **MCP-compatible adapters باید standard tool descriptor داشته باشند**

---## 20) وابستگی به سندهای دیگر- **Extensibility Architecture:** [extensibility-architecture.md](extensibility-architecture.md) — MCP integration details
- **Capability Catalog:** [capability-catalog.md](capability-catalog.md) — capability definitions
- **References & Tools:** [references-and-tools.md](references-and-tools.md) — MCP SDK, Playwright MCP
