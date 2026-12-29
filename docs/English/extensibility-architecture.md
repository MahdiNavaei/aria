---
title: "Extensibility Architecture — معماری قابل گسترش"
version: v2
date: "2026-02-02"
---

# Extensibility Architecture

این سند **معماری قابل گسترش** پروژه را تعریف می‌کند که امکان اضافه کردن **domainهای جدید** (مثل Cursor، Desktop Automation) را بدون تغییر core فراهم می‌کند.

**این یک Job-Apply Agent نیست — این یک Personal AI Assistant قابل گسترش است.**

---

## 1) Vision: دستیار شخصی همه‌کاره

```
┌─────────────────────────────────────────────────────────────────────┐
│                    ARIA — Personal AI Assistant                     │
│           (Adaptive Reasoning & Intelligent Automation)             │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐│
│  │  Job-Apply  │  │   Cursor    │  │   Desktop   │  │   Future    ││
│  │   Domain    │  │   Domain    │  │   Domain    │  │   Domains   ││
│  │             │  │             │  │             │  │             ││
│  │ • رزومه    │  │ • PRD→Code  │  │ • Excel     │  │ • Calendar  ││
│  │ • JD Match  │  │ • Debug     │  │ • Files     │  │ • Email     ││
│  │ • Apply     │  │ • Test      │  │ • Apps      │  │ • Research  ││
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘│
│         │                │                │                │       │
│         └────────────────┼────────────────┼────────────────┘       │
│                          ▼                                         │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                    Orchestration Core                        │   │
│  │  • Task Router (تشخیص domain از intent)                     │   │
│  │  • Brain (reasoning/planning — domain-agnostic)              │   │
│  │  • Policy Engine (safety across all domains)                 │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                          │                                         │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                    Shared Infrastructure                     │   │
│  │  • Unified Memory (cross-domain learning)                    │   │
│  │  • User Context (persona, preferences, history)              │   │
│  │  • Event Bus (all domain events)                             │   │
│  │  • Artifact Store (skills, policies, ui_refs)                │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 2) Roadmap: فازهای توسعه

| فاز | هدف | Domain | ابزارها |
|-----|-----|--------|---------|
| **۱** | Job Apply | `job_apply` | Playwright، Ollama، OCR |
| **۲** | Coding Assistant | `cursor` | Cursor Agent، Git، Terminal |
| **۳** | Desktop Automation | `desktop` | PyAutoGUI، Win32 API، Vision |
| **۴+** | Email، Calendar، Research، ... | `*` | Extensible |

**اصل کلیدی:** هر فاز فقط **یک Domain Plugin** اضافه می‌کند، **core تغییر نمی‌کند**.

---

## 3) Plugin Architecture (معماری افزونه)

### 3.1 Domain Plugin Interface

هر domain باید این interface را پیاده‌سازی کند:

```python
from abc import ABC, abstractmethod
from typing import Any

class DomainPlugin(ABC):
    """Base interface for all domain plugins"""
    
    # ─── Metadata ───────────────────────────────────────────────
    
    @property
    @abstractmethod
    def domain_id(self) -> str:
        """شناسهٔ یکتا، مثال: 'job_apply', 'cursor', 'desktop'"""
        pass
    
    @property
    @abstractmethod
    def display_name(self) -> str:
        """نام نمایشی، مثال: 'Job Application Assistant'"""
        pass
    
    @property
    @abstractmethod
    def version(self) -> str:
        """نسخه، مثال: '1.0.0'"""
        pass
    
    @property
    @abstractmethod
    def capabilities(self) -> list[str]:
        """لیست capability IDs که این domain ارائه می‌دهد"""
        pass
    
    @property
    @abstractmethod
    def intent_patterns(self) -> list[str]:
        """الگوهای regex/semantic برای تشخیص intent"""
        pass
    
    # ─── Lifecycle ──────────────────────────────────────────────
    
    @abstractmethod
    async def initialize(self, config: dict) -> None:
        """راه‌اندازی domain (load models, connect tools)"""
        pass
    
    @abstractmethod
    async def shutdown(self) -> None:
        """خاموش کردن تمیز"""
        pass
    
    @abstractmethod
    async def health_check(self) -> dict:
        """بررسی سلامت domain"""
        pass
    
    # ─── Execution ──────────────────────────────────────────────
    
    @abstractmethod
    async def can_handle(self, intent: str, context: dict) -> float:
        """
        آیا این domain می‌تواند این intent را handle کند؟
        Return: confidence score 0.0-1.0
        """
        pass
    
    @abstractmethod
    async def plan(self, goal: str, context: dict) -> "Plan":
        """تولید plan برای رسیدن به goal"""
        pass
    
    @abstractmethod
    async def execute_capability(
        self, 
        capability: str, 
        params: dict, 
        context: dict
    ) -> "ExecutionResult":
        """اجرای یک capability"""
        pass
    
    # ─── Learning ───────────────────────────────────────────────
    
    @abstractmethod
    async def get_learnable_artifacts(self) -> list[str]:
        """انواع artifact که این domain می‌تواند یاد بگیرد"""
        pass
    
    @abstractmethod
    async def ingest_feedback(self, feedback: "Feedback") -> None:
        """دریافت feedback برای learning"""
        pass
```

### 3.2 نمونه: Job-Apply Domain Plugin

```python
class JobApplyPlugin(DomainPlugin):
    domain_id = "job_apply"
    display_name = "Job Application Assistant"
    version = "1.0.0"
    
    capabilities = [
        "profile.ingest_resume",
        "web.open_page",
        "web.extract_job_post",
        "ml.match_job_to_profile",
        "agent.decide_apply_or_skip",
        "web.detect_apply_entry",
        "web.fill_application_form",
        "web.submit_application",
        # ...
    ]
    
    intent_patterns = [
        r"(apply|اپلای).*(job|شغل|کار)",
        r"(find|پیدا).*(job|شغل)",
        r"(resume|رزومه).*(submit|ارسال)",
        r"job\s+(search|hunting)",
        r"(linkedin|greenhouse|lever)",
    ]
    
    async def can_handle(self, intent: str, context: dict) -> float:
        # Pattern matching
        for pattern in self.intent_patterns:
            if re.search(pattern, intent, re.IGNORECASE):
                return 0.9
        
        # Semantic similarity (LLM-based)
        similarity = await self.brain.compute_intent_similarity(
            intent, 
            domain_description="Job application and career search automation"
        )
        return similarity
    
    async def plan(self, goal: str, context: dict) -> Plan:
        # Use Brain with domain-specific skills/policies
        return await self.brain.generate_plan(
            goal=goal,
            available_capabilities=self.capabilities,
            skills=await self.load_domain_skills(),
            policies=await self.load_domain_policies(),
        )
```

### 3.3 نمونه: Cursor Domain Plugin

```python
class CursorPlugin(DomainPlugin):
    domain_id = "cursor"
    display_name = "Coding Assistant (Cursor)"
    version = "1.0.0"
    
    capabilities = [
        "cursor.open_project",
        "cursor.read_file",
        "cursor.edit_file",
        "cursor.run_command",
        "cursor.run_tests",
        "cursor.chat_with_agent",
        "cursor.review_code",
        "cursor.fix_error",
        "git.commit",
        "git.push",
        # ...
    ]
    
    intent_patterns = [
        r"(code|کد).*(write|بنویس|develop)",
        r"(fix|اصلاح).*(bug|error|خطا)",
        r"(test|تست).*(run|اجرا)",
        r"(PRD|پروژه).*(implement|پیاده)",
        r"cursor",
        r"(git|commit|push)",
    ]
    
    async def execute_capability(self, capability: str, params: dict, context: dict):
        if capability == "cursor.chat_with_agent":
            return await self.cursor_bridge.send_message(params["message"])
        elif capability == "cursor.run_tests":
            return await self.cursor_bridge.run_terminal("pytest")
        # ...
```

### 3.4 نمونه: Desktop Domain Plugin

```python
class DesktopPlugin(DomainPlugin):
    domain_id = "desktop"
    display_name = "Desktop Automation"
    version = "1.0.0"
    
    capabilities = [
        "desktop.open_application",
        "desktop.close_application",
        "desktop.click",
        "desktop.type_text",
        "desktop.screenshot",
        "desktop.find_window",
        "desktop.read_screen",
        "excel.open_file",
        "excel.read_cell",
        "excel.write_cell",
        "excel.run_macro",
        "file.open",
        "file.copy",
        "file.move",
        # ...
    ]
    
    intent_patterns = [
        r"(open|باز).*(excel|اکسل|word|ورد)",
        r"(desktop|دسکتاپ)",
        r"(click|کلیک).*(button|دکمه)",
        r"(file|فایل).*(copy|کپی|move|انتقال)",
        r"(window|پنجره)",
    ]
```

---

## 4) Plugin Registry (ثبت افزونه‌ها)

### 4.1 Auto-Discovery

```python
# plugins/__init__.py
from pathlib import Path
import importlib

class PluginRegistry:
    """Central registry for all domain plugins"""
    
    def __init__(self):
        self._plugins: dict[str, DomainPlugin] = {}
    
    def discover_plugins(self, plugins_dir: Path = Path("plugins")):
        """Auto-discover plugins from directory"""
        for plugin_path in plugins_dir.glob("*/plugin.py"):
            module = importlib.import_module(f"plugins.{plugin_path.parent.name}.plugin")
            plugin_class = getattr(module, "Plugin")
            plugin = plugin_class()
            self.register(plugin)
    
    def register(self, plugin: DomainPlugin):
        """Register a plugin"""
        self._plugins[plugin.domain_id] = plugin
        logger.info(f"Registered plugin: {plugin.domain_id} v{plugin.version}")
    
    def get(self, domain_id: str) -> DomainPlugin | None:
        return self._plugins.get(domain_id)
    
    def all(self) -> list[DomainPlugin]:
        return list(self._plugins.values())
    
    async def initialize_all(self, config: dict):
        """Initialize all registered plugins"""
        for plugin in self._plugins.values():
            await plugin.initialize(config.get(plugin.domain_id, {}))

# Global registry
registry = PluginRegistry()
```

### 4.2 Plugin Directory Structure

```
plugins/
├── job_apply/
│   ├── plugin.py           # JobApplyPlugin class
│   ├── capabilities/       # Capability implementations
│   │   ├── web.py
│   │   ├── profile.py
│   │   └── matching.py
│   ├── skills/             # Domain-specific skills
│   ├── policies/           # Domain-specific policies
│   └── config.yaml         # Domain configuration
│
├── cursor/
│   ├── plugin.py           # CursorPlugin class
│   ├── capabilities/
│   │   ├── editor.py
│   │   ├── terminal.py
│   │   └── git.py
│   ├── bridge.py           # Cursor Agent communication
│   └── config.yaml
│
├── desktop/
│   ├── plugin.py           # DesktopPlugin class
│   ├── capabilities/
│   │   ├── window.py
│   │   ├── input.py
│   │   └── excel.py
│   ├── adapters/
│   │   ├── pyautogui_adapter.py
│   │   └── win32_adapter.py
│   └── config.yaml
│
└── __init__.py             # Plugin registry
```

---

## 5) Task Router (مسیریاب وظایف)

### 5.1 Intent Classification

```python
class TaskRouter:
    """Routes user intents to appropriate domain plugins"""
    
    def __init__(self, registry: PluginRegistry, brain: Brain):
        self.registry = registry
        self.brain = brain
    
    async def route(self, user_input: str, context: dict) -> tuple[DomainPlugin, float]:
        """
        تشخیص domain مناسب برای user input
        Returns: (plugin, confidence)
        """
        candidates = []
        
        # 1. Pattern-based matching (fast)
        for plugin in self.registry.all():
            confidence = await plugin.can_handle(user_input, context)
            if confidence > 0.3:
                candidates.append((plugin, confidence))
        
        # 2. If ambiguous, use LLM for disambiguation
        if len(candidates) > 1 or (candidates and candidates[0][1] < 0.7):
            best = await self._llm_disambiguate(user_input, candidates, context)
            return best
        
        # 3. If no match, ask user or use default
        if not candidates:
            return await self._handle_unknown(user_input, context)
        
        return max(candidates, key=lambda x: x[1])
    
    async def _llm_disambiguate(
        self, 
        user_input: str, 
        candidates: list, 
        context: dict
    ) -> tuple[DomainPlugin, float]:
        """Use LLM to choose between candidate domains"""
        
        prompt = f"""
        User request: "{user_input}"
        
        Available domains:
        {[f"- {p.domain_id}: {p.display_name}" for p, _ in candidates]}
        
        Based on the user's request, which domain should handle this?
        Consider the user's context and history.
        
        Return JSON: {{"domain_id": "...", "confidence": 0.0-1.0, "reasoning": "..."}}
        """
        
        response = await self.brain.reason(prompt, context)
        chosen_id = response["domain_id"]
        
        for plugin, _ in candidates:
            if plugin.domain_id == chosen_id:
                return plugin, response["confidence"]
        
        return candidates[0]
```

### 5.2 Multi-Domain Tasks

بعضی taskها ممکن است نیاز به **چند domain** داشته باشند:

```python
async def handle_multi_domain_task(self, user_input: str, context: dict):
    """
    مثال: "برو این job رو پیدا کن و cover letter بنویس با Cursor"
    نیاز به: job_apply + cursor
    """
    
    # Decompose task
    subtasks = await self.brain.decompose_task(user_input)
    # [
    #   {"domain": "job_apply", "task": "Find matching jobs"},
    #   {"domain": "cursor", "task": "Write cover letter"}
    # ]
    
    results = []
    for subtask in subtasks:
        plugin = self.registry.get(subtask["domain"])
        result = await plugin.plan_and_execute(subtask["task"], context)
        results.append(result)
        
        # Update context with result for next subtask
        context["previous_results"].append(result)
    
    return results
```

---

## 6) Capability Namespacing

### 6.1 Convention

همهٔ capabilityها باید namespaced باشند:

```
{domain}.{category}.{action}

Examples:
- job_apply.web.open_page
- job_apply.ml.match_job_to_profile
- cursor.editor.read_file
- cursor.git.commit
- desktop.excel.write_cell
- desktop.window.find
```

### 6.2 Shared Capabilities

بعضی capabilityها بین domainها **مشترک** هستند:

```python
# core/capabilities/shared.py

SHARED_CAPABILITIES = {
    "core.web.open_page": "Open a web page (any domain)",
    "core.web.screenshot": "Take screenshot (any domain)",
    "core.llm.reason": "LLM reasoning (any domain)",
    "core.human.confirm": "Human confirmation (any domain)",
    "core.human.input": "Human text input (any domain)",
}

# Domain can use shared OR override with domain-specific
class JobApplyPlugin(DomainPlugin):
    capabilities = [
        "core.web.open_page",  # استفاده از shared
        "job_apply.web.extract_job_post",  # domain-specific
    ]
```

---

## 7) Configuration Per Domain

### 7.1 Domain Config Schema

```yaml
# plugins/job_apply/config.yaml
domain_id: job_apply
enabled: true

models:
  brain: aria-brain               # qwen3-7b-instruct
  brain_persian: aria-persian-chat  # aya-expanse-8b (for cover letters)
  eye: aria-eye                   # Qwen3-VL-4B-Thinking
  matching: aria-brain            # reuse brain model

tools:
  browser:
    type: playwright
    headless: false
  
safety:
  require_human_for_submit: true
  allowed_domains:
    - boards.greenhouse.io
    - jobs.lever.co

learning:
  enabled: true
  auto_skill_induction: false
```

```yaml
# plugins/cursor/config.yaml
domain_id: cursor
enabled: true

models:
  brain: aria-coder               # qwen2.5-coder-7b
  reviewer: aria-brain            # qwen3-7b-instruct

tools:
  cursor:
    workspace_path: ${CURSOR_WORKSPACE}
  git:
    auto_commit: false

safety:
  require_human_for_push: true
  forbidden_paths:
    - "**/.env"
    - "**/secrets/**"
```

---

## 8) MCP Protocol Integration

### 8.1 چرا MCP؟

**Model Context Protocol (MCP)** یک استاندارد صنعتی برای ارتباط AI models با tools و context است. استفاده از MCP در ARIA مزایای زیر را دارد:

1. **Standardization** — پروتکل مشترک برای همهٔ domainها
2. **Interoperability** — سازگاری با Cursor، Claude، و سایر MCP-compatible tools
3. **Discoverability** — امکان کشف خودکار capabilities
4. **Security** — کنترل دسترسی built-in

### 8.2 Architecture with MCP

```
┌─────────────────────────────────────────────────────────────────────┐
│                         ARIA Core                                   │
│  ┌─────────────┐                                                    │
│  │    Brain    │                                                    │
│  │   (LLM)     │                                                    │
│  └──────┬──────┘                                                    │
│         │                                                           │
│         ▼                                                           │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                    MCP Client                                │   │
│  │  • Tool calls via MCP protocol                               │   │
│  │  • Resource access via MCP resources                         │   │
│  │  • Prompt templates via MCP prompts                          │   │
│  └──────────────────────────┬──────────────────────────────────┘   │
│                             │                                       │
└─────────────────────────────┼───────────────────────────────────────┘
                              │
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
     ┌────────────┐  ┌────────────┐  ┌────────────┐
     │ Job-Apply  │  │  Cursor    │  │  Desktop   │
     │ MCP Server │  │ MCP Server │  │ MCP Server │
     │            │  │            │  │            │
     │ Tools:     │  │ Tools:     │  │ Tools:     │
     │ - search   │  │ - edit     │  │ - click    │
     │ - apply    │  │ - run      │  │ - type     │
     │ - extract  │  │ - debug    │  │ - read     │
     └────────────┘  └────────────┘  └────────────┘
```

### 8.3 MCP Server per Domain

هر domain یک **MCP Server** است که tools، resources، و prompts ارائه می‌دهد:

```python
# plugins/job_apply/mcp_server.py
from mcp.server import Server
from mcp.types import Tool, Resource

class JobApplyMCPServer:
    """MCP Server for Job-Apply domain"""
    
    def __init__(self):
        self.server = Server("aria-job-apply")
        self._register_tools()
        self._register_resources()
    
    def _register_tools(self):
        """Register domain tools"""
        
        @self.server.tool("job_apply/search")
        async def search_jobs(query: str, location: str = None) -> list[dict]:
            """Search for job listings matching criteria"""
            return await self.job_searcher.search(query, location)
        
        @self.server.tool("job_apply/extract_jd")
        async def extract_job_description(url: str) -> dict:
            """Extract job description from URL"""
            return await self.extractor.extract(url)
        
        @self.server.tool("job_apply/match")
        async def match_job(jd: dict, profile: dict) -> dict:
            """Match job to candidate profile"""
            return await self.matcher.match(jd, profile)
        
        @self.server.tool("job_apply/apply")
        async def submit_application(job_id: str, profile: dict) -> dict:
            """Submit job application"""
            return await self.applier.apply(job_id, profile)
    
    def _register_resources(self):
        """Register domain resources"""
        
        @self.server.resource("job_apply://profile")
        async def get_profile() -> Resource:
            """Get current user profile"""
            profile = await self.profile_manager.get_current()
            return Resource(
                uri="job_apply://profile",
                name="User Profile",
                mimeType="application/json",
                content=profile.to_json()
            )
        
        @self.server.resource("job_apply://history")
        async def get_application_history() -> Resource:
            """Get application history"""
            history = await self.history_manager.get_recent()
            return Resource(
                uri="job_apply://history",
                name="Application History",
                mimeType="application/json",
                content=history.to_json()
            )
```

### 8.4 MCP Client in Brain

Brain از یک **MCP Client** برای ارتباط با همهٔ domain servers استفاده می‌کند:

```python
# core/brain/mcp_client.py
from mcp.client import Client

class ARIAMCPClient:
    """Unified MCP client for all domains"""
    
    def __init__(self):
        self.clients: dict[str, Client] = {}
    
    async def connect_domain(self, domain_id: str, transport: str):
        """Connect to a domain's MCP server"""
        client = Client()
        
        if transport.startswith("stdio://"):
            await client.connect_stdio(transport.replace("stdio://", ""))
        elif transport.startswith("http://"):
            await client.connect_sse(transport)
        
        self.clients[domain_id] = client
    
    async def list_tools(self, domain_id: str = None) -> list[Tool]:
        """List available tools, optionally filtered by domain"""
        tools = []
        clients = ([self.clients[domain_id]] if domain_id 
                   else self.clients.values())
        
        for client in clients:
            domain_tools = await client.list_tools()
            tools.extend(domain_tools)
        
        return tools
    
    async def call_tool(self, domain_id: str, tool_name: str, args: dict) -> Any:
        """Call a tool on a domain server"""
        client = self.clients[domain_id]
        return await client.call_tool(tool_name, args)
    
    async def get_resource(self, uri: str) -> Resource:
        """Fetch a resource by URI"""
        domain_id = uri.split("://")[0]
        client = self.clients[domain_id]
        return await client.read_resource(uri)
```

### 8.5 Tool Discovery via MCP

Brain می‌تواند **به صورت خودکار** tools را کشف کند:

```python
# core/brain/tool_discovery.py

async def discover_and_build_prompt(self, user_intent: str) -> str:
    """Build LLM prompt with dynamically discovered tools"""
    
    # 1. Get all available tools from MCP servers
    all_tools = await self.mcp_client.list_tools()
    
    # 2. Filter relevant tools based on intent
    relevant_tools = await self.filter_tools_by_intent(all_tools, user_intent)
    
    # 3. Build tool descriptions for LLM
    tool_descriptions = []
    for tool in relevant_tools:
        tool_descriptions.append(f"""
        Tool: {tool.name}
        Description: {tool.description}
        Parameters: {json.dumps(tool.inputSchema)}
        """)
    
    # 4. Build prompt
    prompt = f"""
    User request: {user_intent}
    
    Available tools:
    {chr(10).join(tool_descriptions)}
    
    Generate a plan using these tools.
    """
    
    return prompt
```

### 8.6 Transport Options

MCP از دو نوع transport پشتیبانی می‌کند:

| Transport | Use Case | Configuration |
|-----------|----------|---------------|
| **stdio** | Local domains (same machine) | `stdio://plugins/job_apply/server.py` |
| **HTTP/SSE** | Remote domains (networked) | `http://localhost:8001/mcp` |

```yaml
# config/mcp_transports.yaml
domains:
  job_apply:
    transport: stdio://plugins/job_apply/mcp_server.py
  
  cursor:
    transport: stdio://plugins/cursor/mcp_server.py
  
  desktop:
    transport: stdio://plugins/desktop/mcp_server.py
  
  # Remote domain example (future)
  cloud_research:
    transport: http://research.aria.local:8001/mcp
```

### 8.7 Security with MCP

MCP امکان کنترل دسترسی را فراهم می‌کند:

```python
# plugins/job_apply/mcp_server.py

@self.server.tool("job_apply/apply", requires_confirmation=True)
async def submit_application(job_id: str, profile: dict) -> dict:
    """
    Submit job application
    NOTE: requires_confirmation=True means Brain must get human approval
    """
    # This tool won't execute until human confirms
    return await self.applier.apply(job_id, profile)

# In Brain:
async def execute_tool_with_safety(self, tool: Tool, args: dict):
    if tool.requires_confirmation:
        # Show to human, wait for approval
        approved = await self.hitl.request_approval(
            action=f"Execute {tool.name}",
            params=args
        )
        if not approved:
            raise UserRejectedError(f"User rejected {tool.name}")
    
    return await self.mcp_client.call_tool(tool.name, args)
```

### 8.8 MCP Integration Checklist

برای اضافه کردن MCP به یک domain:

- [ ] Create `mcp_server.py` in `plugins/{domain}/`
- [ ] Register tools with `@server.tool()` decorator
- [ ] Register resources with `@server.resource()` decorator
- [ ] Add prompts with `@server.prompt()` if needed
- [ ] Configure transport in `config/mcp_transports.yaml`
- [ ] Add `requires_confirmation` for high-risk tools
- [ ] Test with `mcp-inspector` tool
- [ ] Document tools in domain's README

### 8.9 مزایای MCP برای ARIA

1. **Plugin Independence** — هر domain می‌تواند مستقل توسعه یابد
2. **Testing** — هر MCP server را می‌توان جداگانه تست کرد
3. **Debugging** — با `mcp-inspector` می‌توان tools را inspect کرد
4. **Cursor Compatibility** — ARIA می‌تواند از Cursor MCP servers استفاده کند
5. **Community Tools** — می‌توان از MCP servers موجود استفاده کرد

---

## 9) Event Namespacing

همهٔ eventها باید شامل `domain` باشند:

```json
{
  "event_type": "hand.execution",
  "domain": "job_apply",
  "trace_id": "trace_xyz",
  "capability": "job_apply.web.fill_form",
  "timestamp": "2026-02-02T10:00:00Z",
  "data": { ... }
}
```

**Topic structure:**
```
events.{domain}.{component}.{event_type}

Examples:
- events.job_apply.hand.execution
- events.cursor.editor.file_changed
- events.desktop.window.focused
- events.core.brain.plan_generated
```

---

## 10) Extensibility Checklist

وقتی domain جدید اضافه می‌کنید، این checklist را دنبال کنید:

### 10.1 برای توسعه‌دهنده

- [ ] Create `plugins/{domain}/` directory
- [ ] Implement `DomainPlugin` interface in `plugin.py`
- [ ] Define capabilities in `capabilities/`
- [ ] Create `config.yaml` with domain settings
- [ ] Add intent patterns for routing
- [ ] Write domain-specific skills (if any)
- [ ] Write domain-specific policies (if any)
- [ ] Add tests in `tests/plugins/{domain}/`
- [ ] Update documentation

### 10.2 برای کاربر (فعال‌سازی)

```bash
# Enable a new domain
workfinder plugin enable desktop

# List available plugins
workfinder plugin list

# Check plugin health
workfinder plugin health desktop
```

---

## 11) Future Domains (نقشهٔ راه)

| Domain | Description | Priority | Dependencies |
|--------|-------------|----------|--------------|
| `job_apply` | Job search & application | ✅ MVP | Playwright, OCR |
| `cursor` | Coding with Cursor Agent | High | Cursor Bridge |
| `desktop` | Windows automation | High | PyAutoGUI, Win32 |
| `email` | Email management | Medium | IMAP/SMTP, OAuth |
| `calendar` | Calendar & scheduling | Medium | Google Calendar API |
| `research` | Web research & summarization | Medium | Search APIs |
| `finance` | Personal finance tracking | Low | Bank APIs |
| `social` | Social media management | Low | Platform APIs |

---

## 12) وابستگی به سندهای دیگر

- **Unified Memory:** [unified-memory.md](unified-memory.md) — cross-domain learning
- **User Context:** [user-context.md](user-context.md) — persona management
- **Architecture:** [architecture.md](architecture.md) — core Brain/Hand/Eye
- **Project Structure:** [project-structure.md](project-structure.md) — folder layout
- **References:** [references-and-tools.md](references-and-tools.md) — MCP و سایر ابزارها

---

**خلاصه:**

> این یک **Personal AI Assistant** است، نه فقط Job-Apply Agent. هر domain یک **Plugin** است که interface مشترک دارد. **Task Router** intent را به domain مناسب می‌فرستد. **MCP Protocol** برای standardized plugin communication استفاده می‌شود. **Core تغییر نمی‌کند** وقتی domain جدید اضافه می‌شود.
