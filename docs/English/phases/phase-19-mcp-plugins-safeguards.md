---
title: "Phase 19: MCP, Plugins, Task Router & Learning Safeguards"
version: v1
date: "2026-02-04"
status: pending
priority: high
---

# Phase 19: MCP, Plugins, Task Router & Learning Safeguards

## 🎯 Phase Goal

Implement fully:
- **MCP Infrastructure** — ARIAMCPClient and Dynamic Tool Discovery
- **Cursor Plugin** — plugin for Cursor IDE
- **Desktop Plugin** — plugin for desktop automation
- **Task Router** — route tasks to appropriate domain
- **Learning Safeguards** — Confidence Decay, Rollback, Anti-Poison

> 🔌 **Importance:** This phase completes extensibility and learning safety.

## 📋 Prerequisites and Setup

### Create Folder Structure

```bash
# MCP
mkdir -p src/aria/core/mcp
touch src/aria/core/mcp/__init__.py
touch src/aria/core/mcp/client.py
touch src/aria/core/mcp/registry.py
touch src/aria/core/mcp/transport.py

# Plugins
mkdir -p src/aria/plugins/cursor
mkdir -p src/aria/plugins/desktop
touch src/aria/plugins/cursor/__init__.py
touch src/aria/plugins/cursor/plugin.py
touch src/aria/plugins/cursor/mcp_server.py
touch src/aria/plugins/desktop/__init__.py
touch src/aria/plugins/desktop/plugin.py
touch src/aria/plugins/desktop/mcp_server.py

# Router
mkdir -p src/aria/core/router
touch src/aria/core/router/__init__.py
touch src/aria/core/router/task_router.py

# Learning Safeguards
touch src/aria/core/learning/decay.py
touch src/aria/core/learning/rollback.py
touch src/aria/core/learning/validation.py
touch src/aria/core/learning/monitor.py
```

### Required Python packages

```bash
# MCP
pip install mcp>=0.9.0  # Model Context Protocol SDK

# Desktop automation
pip install pywinauto>=0.6.8
pip install pyautogui>=0.9.54
pip install openpyxl>=3.1.0  # For Excel
```

## 🔗 Reference Projects

| Project | Type | Purpose |
|-------|-----|--------|
| **MCP SDK** | 📥 pip | Model Context Protocol |
| **PyWinAuto** | 📥 pip | Windows automation |
| **learning-loop.md** | 📖 Docs | Safeguards spec |

---

## Section 1: MCP Infrastructure

### Step 1: ARIAMCPClient

```python
# src/aria/core/mcp/client.py
"""
ARIA MCP Client for dynamic tool discovery.

Connects to MCP servers and discovers available tools.
"""

import asyncio
from typing import Any
from mcp import Client, ClientSession
from mcp.client.stdio import stdio_client

from aria.config import get_settings
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class ARIAMCPClient:
    """
    MCP Client for ARIA.
    
    Features:
    - Connect to multiple MCP servers
    - Dynamic tool discovery
    - Tool invocation
    """
    
    def __init__(self):
        self.sessions: dict[str, ClientSession] = {}
        self.tools: dict[str, dict] = {}  # tool_name -> {server, schema}
    
    async def connect(self, server_name: str, command: list[str]) -> bool:
        """Connect to MCP server."""
        try:
            server_params = StdioServerParameters(
                command=command[0],
                args=command[1:] if len(command) > 1 else []
            )
            
            session = await Client(server_params).connect()
            self.sessions[server_name] = session
            
            # Discover tools
            tools = await session.list_tools()
            for tool in tools:
                self.tools[f"{server_name}.{tool.name}"] = {
                    "server": server_name,
                    "schema": tool.inputSchema,
                    "description": tool.description
                }
            
            logger.info(f"Connected to MCP server: {server_name}", tools=len(tools))
            return True
            
        except Exception as e:
            logger.error(f"MCP connection failed: {e}")
            return False
    
    async def call_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any]
    ) -> Any:
        """Call a tool on MCP server."""
        if "." in tool_name:
            server_name, local_name = tool_name.split(".", 1)
        else:
            # Find server for tool
            tool_info = self.tools.get(tool_name)
            if not tool_info:
                raise ValueError(f"Unknown tool: {tool_name}")
            server_name = tool_info["server"]
            local_name = tool_name.split(".")[-1]
        
        session = self.sessions.get(server_name)
        if not session:
            raise ValueError(f"Not connected to server: {server_name}")
        
        result = await session.call_tool(local_name, arguments)
        return result
    
    def get_available_tools(self) -> list[str]:
        """Get list of available tools."""
        return list(self.tools.keys())
    
    async def disconnect_all(self) -> None:
        """Disconnect from all servers."""
        for name, session in self.sessions.items():
            await session.close()
        self.sessions.clear()
        self.tools.clear()


_mcp_client: ARIAMCPClient | None = None

def get_mcp_client() -> ARIAMCPClient:
    global _mcp_client
    if _mcp_client is None:
        _mcp_client = ARIAMCPClient()
    return _mcp_client
```

---

## Section 2: Cursor Plugin

### Step 2: CursorPlugin

```python
# src/aria/plugins/cursor/plugin.py
"""
Cursor Plugin for ARIA.

Provides capabilities for IDE automation:
- cursor.editor.open_file
- cursor.editor.edit_code
- cursor.terminal.run_command
- cursor.git.commit
- cursor.git.push
"""

from dataclasses import dataclass
from typing import Any

from aria.plugins.base import PluginBase, PluginMetadata
from aria.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class CursorPluginMetadata(PluginMetadata):
    name: str = "cursor"
    version: str = "1.0.0"
    description: str = "Cursor IDE automation plugin"
    capabilities: list[str] = None
    
    def __post_init__(self):
        self.capabilities = [
            "cursor.editor.open_file",
            "cursor.editor.edit_code",
            "cursor.editor.get_selection",
            "cursor.terminal.run_command",
            "cursor.terminal.get_output",
            "cursor.git.commit",
            "cursor.git.push",
            "cursor.git.status",
        ]


class CursorPlugin(PluginBase):
    """
    Plugin for Cursor IDE automation.
    
    Uses Cursor's built-in APIs when available,
    falls back to filesystem/git operations otherwise.
    """
    
    def __init__(self):
        self.metadata = CursorPluginMetadata()
        self._workspace_path: str | None = None
    
    async def initialize(self, config: dict) -> None:
        """Initialize plugin."""
        self._workspace_path = config.get("workspace_path")
        logger.info("Cursor plugin initialized", workspace=self._workspace_path)
    
    async def execute(
        self,
        capability: str,
        parameters: dict[str, Any]
    ) -> dict[str, Any]:
        """Execute capability."""
        handlers = {
            "cursor.editor.open_file": self._open_file,
            "cursor.editor.edit_code": self._edit_code,
            "cursor.terminal.run_command": self._run_command,
            "cursor.git.commit": self._git_commit,
            "cursor.git.push": self._git_push,
        }
        
        handler = handlers.get(capability)
        if not handler:
            raise ValueError(f"Unknown capability: {capability}")
        
        return await handler(parameters)
    
    async def _open_file(self, params: dict) -> dict:
        """Open file in editor."""
        file_path = params["file_path"]
        line = params.get("line", 1)
        
        # Use code command or direct file open
        import subprocess
        subprocess.run(["code", "--goto", f"{file_path}:{line}"])
        
        return {"success": True, "file": file_path}
    
    async def _edit_code(self, params: dict) -> dict:
        """Edit code in file."""
        file_path = params["file_path"]
        old_text = params.get("old_text")
        new_text = params["new_text"]
        
        with open(file_path, "r") as f:
            content = f.read()
        
        if old_text:
            content = content.replace(old_text, new_text)
        else:
            # Append
            content += new_text
        
        with open(file_path, "w") as f:
            f.write(content)
        
        return {"success": True, "file": file_path}
    
    async def _run_command(self, params: dict) -> dict:
        """Run terminal command."""
        import subprocess
        
        command = params["command"]
        cwd = params.get("cwd", self._workspace_path)
        
        result = subprocess.run(
            command,
            shell=True,
            cwd=cwd,
            capture_output=True,
            text=True
        )
        
        return {
            "success": result.returncode == 0,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "exit_code": result.returncode
        }
    
    async def _git_commit(self, params: dict) -> dict:
        """Commit changes."""
        message = params["message"]
        files = params.get("files", ["."])
        
        import subprocess
        
        # Stage files
        for f in files:
            subprocess.run(["git", "add", f], cwd=self._workspace_path)
        
        # Commit
        result = subprocess.run(
            ["git", "commit", "-m", message],
            cwd=self._workspace_path,
            capture_output=True,
            text=True
        )
        
        return {"success": result.returncode == 0, "output": result.stdout}
    
    async def _git_push(self, params: dict) -> dict:
        """Push to remote."""
        import subprocess
        
        result = subprocess.run(
            ["git", "push"],
            cwd=self._workspace_path,
            capture_output=True,
            text=True
        )
        
        return {"success": result.returncode == 0, "output": result.stdout}
    
    async def shutdown(self) -> None:
        """Cleanup."""
        pass
```

---

## Section 3: Desktop Plugin

### Step 3: DesktopPlugin

```python
# src/aria/plugins/desktop/plugin.py
"""
Desktop Plugin for ARIA.

Provides capabilities for Windows desktop automation:
- desktop.window.focus
- desktop.window.minimize/maximize
- desktop.excel.open_workbook
- desktop.excel.read_cell/write_cell
- desktop.office.open_document
"""

from dataclasses import dataclass
from typing import Any

from aria.plugins.base import PluginBase, PluginMetadata
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class DesktopPlugin(PluginBase):
    """
    Plugin for Windows desktop automation.
    
    Uses PyWinAuto and PyAutoGUI for automation.
    """
    
    def __init__(self):
        self.metadata = PluginMetadata(
            name="desktop",
            version="1.0.0",
            description="Windows desktop automation",
            capabilities=[
                "desktop.window.focus",
                "desktop.window.minimize",
                "desktop.window.maximize",
                "desktop.window.close",
                "desktop.excel.open_workbook",
                "desktop.excel.read_cell",
                "desktop.excel.write_cell",
                "desktop.excel.save",
                "desktop.office.open_document",
                "desktop.mouse.click",
                "desktop.keyboard.type",
            ]
        )
    
    async def initialize(self, config: dict) -> None:
        """Initialize desktop automation."""
        try:
            import pywinauto
            import pyautogui
            self._pywinauto = pywinauto
            self._pyautogui = pyautogui
            logger.info("Desktop plugin initialized")
        except ImportError as e:
            logger.error(f"Desktop plugin requires: {e}")
            raise
    
    async def execute(
        self,
        capability: str,
        parameters: dict[str, Any]
    ) -> dict[str, Any]:
        """Execute capability."""
        # Window operations
        if capability == "desktop.window.focus":
            return await self._focus_window(parameters)
        elif capability == "desktop.window.minimize":
            return await self._minimize_window(parameters)
        elif capability == "desktop.window.maximize":
            return await self._maximize_window(parameters)
        
        # Excel operations
        elif capability == "desktop.excel.open_workbook":
            return await self._excel_open(parameters)
        elif capability == "desktop.excel.read_cell":
            return await self._excel_read_cell(parameters)
        elif capability == "desktop.excel.write_cell":
            return await self._excel_write_cell(parameters)
        
        # Mouse/keyboard
        elif capability == "desktop.mouse.click":
            return await self._mouse_click(parameters)
        elif capability == "desktop.keyboard.type":
            return await self._keyboard_type(parameters)
        
        raise ValueError(f"Unknown capability: {capability}")
    
    async def _focus_window(self, params: dict) -> dict:
        """Focus a window by title."""
        title = params["title"]
        
        from pywinauto import Application
        app = Application().connect(title_re=f".*{title}.*")
        window = app.top_window()
        window.set_focus()
        
        return {"success": True, "window": window.window_text()}
    
    async def _minimize_window(self, params: dict) -> dict:
        """Minimize a window."""
        title = params["title"]
        
        from pywinauto import Application
        app = Application().connect(title_re=f".*{title}.*")
        app.top_window().minimize()
        
        return {"success": True}
    
    async def _maximize_window(self, params: dict) -> dict:
        """Maximize a window."""
        title = params["title"]
        
        from pywinauto import Application
        app = Application().connect(title_re=f".*{title}.*")
        app.top_window().maximize()
        
        return {"success": True}
    
    async def _excel_open(self, params: dict) -> dict:
        """Open Excel workbook."""
        file_path = params["file_path"]
        
        import openpyxl
        wb = openpyxl.load_workbook(file_path)
        
        # Store reference
        self._excel_workbook = wb
        self._excel_path = file_path
        
        return {
            "success": True,
            "sheets": wb.sheetnames,
            "active_sheet": wb.active.title
        }
    
    async def _excel_read_cell(self, params: dict) -> dict:
        """Read cell value."""
        sheet = params.get("sheet")
        cell = params["cell"]  # e.g., "A1"
        
        if not hasattr(self, "_excel_workbook"):
            raise ValueError("No workbook open")
        
        ws = self._excel_workbook[sheet] if sheet else self._excel_workbook.active
        value = ws[cell].value
        
        return {"success": True, "value": value}
    
    async def _excel_write_cell(self, params: dict) -> dict:
        """Write cell value."""
        sheet = params.get("sheet")
        cell = params["cell"]
        value = params["value"]
        
        if not hasattr(self, "_excel_workbook"):
            raise ValueError("No workbook open")
        
        ws = self._excel_workbook[sheet] if sheet else self._excel_workbook.active
        ws[cell] = value
        self._excel_workbook.save(self._excel_path)
        
        return {"success": True}
    
    async def _mouse_click(self, params: dict) -> dict:
        """Click at coordinates."""
        x = params["x"]
        y = params["y"]
        button = params.get("button", "left")
        
        import pyautogui
        pyautogui.click(x, y, button=button)
        
        return {"success": True}
    
    async def _keyboard_type(self, params: dict) -> dict:
        """Type text."""
        text = params["text"]
        interval = params.get("interval", 0.05)
        
        import pyautogui
        pyautogui.typewrite(text, interval=interval)
        
        return {"success": True}
    
    async def shutdown(self) -> None:
        """Cleanup."""
        if hasattr(self, "_excel_workbook"):
            self._excel_workbook.close()
```

---

## Section 4: Task Router

### Step 4: TaskRouter

```python
# src/aria/core/router/task_router.py
"""
Task Router for ARIA.

Routes tasks to appropriate domain/plugin:
- job_apply → JobApplyPlugin
- cursor → CursorPlugin  
- desktop → DesktopPlugin
"""

from typing import Any
from aria.plugins.base import PluginBase
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class TaskRouter:
    """
    Routes tasks to appropriate plugins.
    
    Features:
    - Intent classification
    - Domain routing
    - Multi-domain task handling
    """
    
    def __init__(self):
        self.plugins: dict[str, PluginBase] = {}
        self._intent_keywords = {
            "job_apply": ["apply", "job", "resume", "application", "linkedin", "indeed"],
            "cursor": ["code", "edit", "file", "commit", "push", "terminal", "git"],
            "desktop": ["window", "excel", "spreadsheet", "click", "type", "office"],
        }
    
    def register_plugin(self, domain: str, plugin: PluginBase) -> None:
        """Register plugin for domain."""
        self.plugins[domain] = plugin
        logger.info(f"Plugin registered: {domain}")
    
    def classify_intent(self, user_input: str) -> str:
        """
        Classify user intent to domain.
        
        Args:
            user_input: User's request
        
        Returns:
            Domain name (job_apply, cursor, desktop)
        """
        input_lower = user_input.lower()
        
        scores = {}
        for domain, keywords in self._intent_keywords.items():
            score = sum(1 for kw in keywords if kw in input_lower)
            scores[domain] = score
        
        if max(scores.values()) == 0:
            return "job_apply"  # Default
        
        return max(scores, key=scores.get)
    
    async def route(
        self,
        user_input: str,
        context: dict[str, Any] | None = None
    ) -> tuple[str, PluginBase]:
        """
        Route task to appropriate plugin.
        
        Args:
            user_input: User's request
            context: Additional context
        
        Returns:
            (domain, plugin)
        """
        # Check if context specifies domain
        if context and "domain" in context:
            domain = context["domain"]
        else:
            domain = self.classify_intent(user_input)
        
        plugin = self.plugins.get(domain)
        if not plugin:
            raise ValueError(f"No plugin for domain: {domain}")
        
        logger.info(f"Routed to: {domain}")
        return domain, plugin
    
    def get_available_domains(self) -> list[str]:
        """Get list of available domains."""
        return list(self.plugins.keys())


_router: TaskRouter | None = None

def get_task_router() -> TaskRouter:
    global _router
    if _router is None:
        _router = TaskRouter()
    return _router
```

---

## Section 5: Learning Safeguards

### Step 5: Confidence Decay

```python
# src/aria/core/learning/decay.py
"""
Confidence Decay for ARIA Learning.

Reduces confidence of locators/artifacts over time
if not used or failing.

Decay rate: 5% per week by default.
"""

from datetime import datetime, timedelta
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class ConfidenceDecayManager:
    """Manages confidence decay for artifacts."""
    
    def __init__(
        self,
        decay_rate_per_week: float = 0.05,
        min_confidence: float = 0.3
    ):
        self.decay_rate = decay_rate_per_week
        self.min_confidence = min_confidence
    
    def calculate_decay(
        self,
        current_confidence: float,
        last_success_at: datetime,
        now: datetime | None = None
    ) -> float:
        """
        Calculate decayed confidence.
        
        Args:
            current_confidence: Current confidence value
            last_success_at: Last successful use timestamp
            now: Current time (default: utcnow)
        
        Returns:
            New confidence value after decay
        """
        now = now or datetime.utcnow()
        days_since_success = (now - last_success_at).days
        weeks = days_since_success / 7
        
        # Apply decay
        decay_factor = (1 - self.decay_rate) ** weeks
        new_confidence = current_confidence * decay_factor
        
        return max(self.min_confidence, new_confidence)
    
    def reset_confidence(self, artifact_id: str) -> float:
        """Reset confidence to high value after success."""
        return 0.95
    
    async def decay_all_artifacts(self) -> int:
        """Apply decay to all artifacts."""
        from aria.core.learning.artifact_store import get_artifact_store
        
        store = get_artifact_store()
        updated = 0
        
        for artifact in store.list_all():
            if hasattr(artifact, 'confidence') and hasattr(artifact, 'last_success_at'):
                old_conf = artifact.confidence
                new_conf = self.calculate_decay(old_conf, artifact.last_success_at)
                
                if new_conf != old_conf:
                    artifact.confidence = new_conf
                    await store.update(artifact)
                    updated += 1
        
        logger.info(f"Decayed {updated} artifacts")
        return updated


def get_decay_manager() -> ConfidenceDecayManager:
    return ConfidenceDecayManager()
```

### Step 6: Rollback Mechanism

```python
# src/aria/core/learning/rollback.py
"""
Rollback Mechanism for ARIA Learning.

Triggers:
- success_rate_drop > 20%
- error_spike > 3x normal
- human_intervention_increase > 50%
"""

from datetime import datetime, timedelta
from dataclasses import dataclass
from typing import Any

from aria.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class RollbackTrigger:
    """Conditions that trigger rollback."""
    success_rate_drop_threshold: float = 0.20
    error_spike_multiplier: float = 3.0
    hitl_increase_threshold: float = 0.50


class RollbackManager:
    """
    Manages artifact rollbacks.
    
    Monitors artifact health and automatically
    rolls back to previous versions on regression.
    """
    
    def __init__(self, trigger: RollbackTrigger | None = None):
        self.trigger = trigger or RollbackTrigger()
    
    async def check_and_rollback(self, artifact_id: str) -> bool:
        """
        Check if artifact should be rolled back.
        
        Returns:
            True if rollback was performed
        """
        from aria.core.learning.artifact_store import get_artifact_store
        
        store = get_artifact_store()
        artifact = await store.get(artifact_id)
        
        if not artifact:
            return False
        
        # Get metrics
        metrics = await self._get_artifact_metrics(artifact_id)
        
        # Check triggers
        should_rollback = False
        reason = None
        
        if metrics["success_rate_change"] < -self.trigger.success_rate_drop_threshold:
            should_rollback = True
            reason = f"Success rate dropped by {abs(metrics['success_rate_change'])*100:.1f}%"
        
        if metrics["error_rate"] > metrics["baseline_error_rate"] * self.trigger.error_spike_multiplier:
            should_rollback = True
            reason = f"Error rate spiked to {metrics['error_rate']*100:.1f}%"
        
        if metrics["hitl_rate_change"] > self.trigger.hitl_increase_threshold:
            should_rollback = True
            reason = f"HITL rate increased by {metrics['hitl_rate_change']*100:.1f}%"
        
        if should_rollback:
            await self._perform_rollback(artifact_id, reason)
            return True
        
        return False
    
    async def _get_artifact_metrics(self, artifact_id: str) -> dict:
        """Get health metrics for artifact."""
        # Simplified - would query actual metrics
        return {
            "success_rate_change": 0.0,
            "error_rate": 0.0,
            "baseline_error_rate": 0.05,
            "hitl_rate_change": 0.0
        }
    
    async def _perform_rollback(self, artifact_id: str, reason: str) -> None:
        """Perform the rollback."""
        from aria.core.learning.artifact_store import get_artifact_store
        
        store = get_artifact_store()
        
        # Get previous version
        versions = await store.get_versions(artifact_id)
        if len(versions) < 2:
            logger.warning(f"No previous version for {artifact_id}")
            return
        
        previous = versions[-2]
        
        # Restore
        await store.restore_version(artifact_id, previous["version"])
        
        logger.warning(
            f"Rolled back artifact",
            artifact_id=artifact_id,
            reason=reason,
            restored_version=previous["version"]
        )
        
        # Alert
        await self._alert_maintainers(artifact_id, reason)
    
    async def _alert_maintainers(self, artifact_id: str, reason: str) -> None:
        """Send alert about rollback."""
        logger.critical(f"ROLLBACK: {artifact_id} - {reason}")


def get_rollback_manager() -> RollbackManager:
    return RollbackManager()
```

### Step 7: Anti-Poison Validation

```python
# src/aria/core/learning/validation.py
"""
Anti-Poison Safeguards for ARIA Learning.

Validates artifacts before accepting:
- Minimum confirmations (2-3)
- Domain trust verification
- Confidence threshold (> 0.8)
- Rate limiting (max N per day)
"""

from datetime import datetime, timedelta
from typing import Any

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class ArtifactValidator:
    """
    Validates artifacts before storing.
    
    Prevents poisoning attacks and bad data.
    """
    
    def __init__(
        self,
        min_confirmations: int = 2,
        confidence_threshold: float = 0.8,
        max_artifacts_per_day: int = 100,
        trusted_domains: list[str] | None = None
    ):
        self.min_confirmations = min_confirmations
        self.confidence_threshold = confidence_threshold
        self.max_per_day = max_artifacts_per_day
        self.trusted_domains = trusted_domains or [
            "linkedin.com",
            "indeed.com",
            "greenhouse.io",
            "lever.co",
        ]
        
        self._daily_counts: dict[str, int] = {}
        self._count_date: datetime | None = None
    
    def validate_ui_ref_update(
        self,
        ui_ref: dict[str, Any],
        source_domain: str,
        confirmation_count: int,
        confidence: float
    ) -> tuple[bool, str | None]:
        """
        Validate UI ref update before storing.
        
        Args:
            ui_ref: The UI reference data
            source_domain: Domain the ref came from
            confirmation_count: How many times confirmed
            confidence: Confidence score
        
        Returns:
            (is_valid, rejection_reason)
        """
        # Check minimum confirmations
        if confirmation_count < self.min_confirmations:
            return False, f"Needs {self.min_confirmations} confirmations, has {confirmation_count}"
        
        # Check domain trust
        if not self._is_domain_trusted(source_domain):
            return False, f"Untrusted domain: {source_domain}"
        
        # Check confidence
        if confidence < self.confidence_threshold:
            return False, f"Confidence {confidence} below threshold {self.confidence_threshold}"
        
        # Check rate limit
        if not self._check_rate_limit(source_domain):
            return False, f"Rate limit exceeded for {source_domain}"
        
        # Check for duplicates
        if self._is_duplicate(ui_ref):
            return False, "Duplicate UI ref"
        
        return True, None
    
    def _is_domain_trusted(self, domain: str) -> bool:
        """Check if domain is trusted."""
        for trusted in self.trusted_domains:
            if trusted in domain:
                return True
        return False
    
    def _check_rate_limit(self, domain: str) -> bool:
        """Check rate limit for domain."""
        today = datetime.utcnow().date()
        
        # Reset daily counts if new day
        if self._count_date != today:
            self._daily_counts = {}
            self._count_date = today
        
        current = self._daily_counts.get(domain, 0)
        if current >= self.max_per_day:
            return False
        
        self._daily_counts[domain] = current + 1
        return True
    
    def _is_duplicate(self, ui_ref: dict) -> bool:
        """Check for duplicate refs."""
        # Simplified - would check against existing refs
        return False


def get_artifact_validator() -> ArtifactValidator:
    return ArtifactValidator()
```

### Step 8: Continuous Monitoring

```python
# src/aria/core/learning/monitor.py
"""
Continuous Validation Monitor for ARIA Learning.

Monitors artifact health:
- Success rate tracking (7-day window)
- Regression detection
- Auto-demote on failure
"""

from datetime import datetime, timedelta
from typing import Any

from aria.utils.logging import get_logger

logger = get_logger(__name__)


class ArtifactHealthMonitor:
    """
    Monitors artifact health continuously.
    
    Features:
    - 7-day rolling success rate
    - Automatic demotion
    - Alert generation
    """
    
    def __init__(
        self,
        window_days: int = 7,
        min_success_rate: float = 0.70,
        demote_threshold: float = 0.50
    ):
        self.window_days = window_days
        self.min_success_rate = min_success_rate
        self.demote_threshold = demote_threshold
    
    async def monitor_artifact_health(self, artifact_id: str) -> dict:
        """
        Check health of an artifact.
        
        Returns:
            Health report with metrics and actions
        """
        # Get recent usage data
        usage = await self._get_usage_data(artifact_id)
        
        success_rate = usage["successes"] / usage["total"] if usage["total"] > 0 else 1.0
        
        report = {
            "artifact_id": artifact_id,
            "success_rate": success_rate,
            "total_uses": usage["total"],
            "status": "healthy",
            "action": None
        }
        
        if success_rate < self.demote_threshold:
            report["status"] = "critical"
            report["action"] = "demote"
            await self._demote_artifact(artifact_id)
            
        elif success_rate < self.min_success_rate:
            report["status"] = "warning"
            report["action"] = "alert"
            await self._send_alert(artifact_id, success_rate)
        
        return report
    
    async def _get_usage_data(self, artifact_id: str) -> dict:
        """Get usage data for window."""
        # Would query actual metrics
        return {"successes": 8, "total": 10}
    
    async def _demote_artifact(self, artifact_id: str) -> None:
        """Demote artifact to lower tier."""
        from aria.core.learning.artifact_store import get_artifact_store
        
        store = get_artifact_store()
        artifact = await store.get(artifact_id)
        
        if artifact:
            artifact.tier = "experimental"
            artifact.confidence = 0.5
            await store.update(artifact)
            logger.warning(f"Demoted artifact: {artifact_id}")
    
    async def _send_alert(self, artifact_id: str, success_rate: float) -> None:
        """Send alert about degraded artifact."""
        logger.warning(
            f"Artifact health warning",
            artifact_id=artifact_id,
            success_rate=success_rate
        )
    
    async def run_health_check(self) -> list[dict]:
        """Run health check on all artifacts."""
        from aria.core.learning.artifact_store import get_artifact_store
        
        store = get_artifact_store()
        reports = []
        
        for artifact in store.list_all():
            report = await self.monitor_artifact_health(artifact.id)
            reports.append(report)
        
        return reports


def get_health_monitor() -> ArtifactHealthMonitor:
    return ArtifactHealthMonitor()
```

---

## ✅ Phase Completion Checklist

### Code - MCP
- [ ] `src/aria/core/mcp/client.py` — ARIAMCPClient
- [ ] `src/aria/core/mcp/registry.py` — Tool registry
- [ ] `config/mcp_transports.yaml` — MCP config

### Code - Plugins
- [ ] `src/aria/plugins/cursor/plugin.py` — CursorPlugin
- [ ] `src/aria/plugins/cursor/mcp_server.py` — Cursor MCP Server
- [ ] `src/aria/plugins/desktop/plugin.py` — DesktopPlugin
- [ ] `src/aria/plugins/desktop/mcp_server.py` — Desktop MCP Server

### Code - Router
- [ ] `src/aria/core/router/task_router.py` — TaskRouter

### Code - Learning Safeguards
- [ ] `src/aria/core/learning/decay.py` — Confidence Decay
- [ ] `src/aria/core/learning/rollback.py` — Rollback Manager
- [ ] `src/aria/core/learning/validation.py` — Anti-Poison Validation
- [ ] `src/aria/core/learning/monitor.py` — Health Monitor

### Test
- [ ] `tests/unit/mcp/test_client.py`
- [ ] `tests/unit/plugins/test_cursor.py`
- [ ] `tests/unit/plugins/test_desktop.py`
- [ ] `tests/unit/learning/test_safeguards.py`

---

## 📤 Phase outputs

1. **MCP Integration** — Dynamic tool discovery
2. **Cursor Plugin** — IDE automation
3. **Desktop Plugin** — Windows automation
4. **Task Router** — Smart routing
5. **Learning Safeguards** — Safe artifact management

---

## 🔗 Next phase

[Phase 20: CLI, Deployment & Feature Flags →](phase-20-cli-deployment-flags.md)
