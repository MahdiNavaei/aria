---
title: "Phase 5: Hand — دست (Execution Adapters)"
version: v1
date: "2026-02-02"
status: pending
---

# فاز ۵: دست (Execution Adapters)

## 🎯 هدف فاز

پیاده‌سازی Hand (دست) سیستم ARIA:
- **Browser Adapter** با Playwright و browser-use
- **Form Filling** با Skyvern
- **Desktop Adapter** با pyautogui/pywinauto
- **Capability Router** برای انتخاب adapter مناسب

## 📋 پیش‌نیازها و Setup

### چک‌لیست قبل از شروع

```bash
# ✅ فاز ۰ تا ۴ تکمیل شده باشند
python -c "from aria.core.brain import Brain; print('Brain OK')"
python -c "from aria.core.eye import Eye; print('Eye OK')"
python -c "from aria.core.llm import get_llm_client; print('LLM OK')"
```

### پکیج‌های Python مورد نیاز این فاز

```bash
# Browser Automation
pip install playwright>=1.40.0
pip install agentql>=1.0.0  # اختیاری، برای web element extraction

# Desktop Automation
pip install pyautogui>=0.9.54
pip install pywinauto>=0.6.8  # فقط Windows

# RPA Libraries
pip install rpaframework>=31.0.0

# نصب Playwright browsers
playwright install chromium
playwright install firefox  # اختیاری
```

### Clone کردن پروژه‌های Vendor

```bash
# ایجاد فولدر vendor
mkdir -p vendor
cd vendor

# Clone browser-use (77k stars)
git clone https://github.com/browser-use/browser-use.git
cd browser-use
rm -rf .git
cd ..

# Clone Skyvern (20k stars) - برای form filling
git clone https://github.com/Skyvern-AI/skyvern.git
cd skyvern
rm -rf .git
cd ..

# برگشت به root
cd ..

# بررسی
ls vendor/
# باید ببینید: browser-use/ skyvern/
```

### ایجاد ساختار aria_extensions

```bash
# برای browser-use
mkdir -p vendor/browser-use/aria_extensions
touch vendor/browser-use/aria_extensions/__init__.py
touch vendor/browser-use/aria_extensions/hitl_hooks.py
touch vendor/browser-use/aria_extensions/event_emitter.py
touch vendor/browser-use/UPSTREAM_VERSION.md

# برای skyvern
mkdir -p vendor/skyvern/aria_extensions
touch vendor/skyvern/aria_extensions/__init__.py
touch vendor/skyvern/aria_extensions/form_filler.py
touch vendor/skyvern/UPSTREAM_VERSION.md
```

### پکیج‌های سیستمی برای Playwright

**Windows:**
```powershell
# Playwright نصب می‌کند، ولی ممکن است نیاز باشد:
# Visual C++ Redistributable
```

**macOS:**
```bash
# معمولاً نیازی نیست
```

**Linux:**
```bash
# Dependencies برای Playwright
sudo apt install libnss3 libatk1.0-0 libatk-bridge2.0-0 \
    libcups2 libdrm2 libxkbcommon0 libxcomposite1 \
    libxdamage1 libxfixes3 libxrandr2 libgbm1 libasound2

# یا با playwright:
playwright install-deps
```

### پکیج‌های سیستمی برای Desktop Automation

**Windows (pywinauto):**
```powershell
# نیازی به نصب اضافی نیست
```

**macOS:**
```bash
# نیاز به دسترسی Accessibility
# System Preferences → Security & Privacy → Accessibility
```

**Linux:**
```bash
sudo apt install xdotool wmctrl
pip install python-xlib
```

### Environment Variables

```bash
# اضافه کنید به .env
BROWSER_HEADLESS=false          # برای دیدن browser در HITL
BROWSER_SLOW_MO=50              # میلی‌ثانیه تاخیر بین actions
PLAYWRIGHT_TIMEOUT=30000        # timeout پیش‌فرض
```

### فایل‌های config مورد نیاز

```yaml
# config/hand.yaml
hand:
  browser:
    headless: false
    slow_mo: 50
    timeout: 30000
    viewport:
      width: 1280
      height: 720
  
  desktop:
    fail_safe: true
    pause: 0.1
  
  adapters:
    - browser
    - desktop
    - ml
```

### به‌روزرسانی pyproject.toml

```toml
# اضافه کنید به [tool.setuptools.packages.find]
[tool.setuptools.packages.find]
where = ["src", "vendor"]
```

### فایل‌هایی که از فازهای قبل باید موجود باشند

```
WorkFinder/
├── src/aria/
│   ├── core/
│   │   ├── brain/          # از فاز ۳
│   │   ├── eye/            # از فاز ۴
│   │   ├── memory/         # از فاز ۲
│   │   ├── llm/            # از فاز ۳
│   │   └── hand/
│   │       └── __init__.py # ← پر می‌کنیم
│   ├── adapters/
│   │   ├── kafka/          # از فاز ۱
│   │   ├── redis/          # از فاز ۱
│   │   ├── browser/
│   │   │   └── __init__.py # ← ایجاد می‌کنیم
│   │   ├── desktop/
│   │   │   └── __init__.py # ← ایجاد می‌کنیم
│   │   └── ml/
│   │       └── __init__.py # ← ایجاد می‌کنیم
│   └── ...
├── vendor/
│   ├── browser-use/        # ← Clone می‌کنیم
│   │   ├── UPSTREAM_VERSION.md
│   │   └── aria_extensions/
│   └── skyvern/            # ← Clone می‌کنیم
│       ├── UPSTREAM_VERSION.md
│       └── aria_extensions/
├── config/
│   └── hand.yaml           # ← ایجاد می‌کنیم
└── .env
```

### تست سریع Playwright

```python
# تست کنید که Playwright کار می‌کند
python -c "
import asyncio
from playwright.async_api import async_playwright

async def test():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        await page.goto('https://example.com')
        print(await page.title())
        await browser.close()

asyncio.run(test())
"
```

### تست سریع Desktop

```python
# تست pyautogui
python -c "
import pyautogui
print(f'Screen size: {pyautogui.size()}')
print(f'Mouse position: {pyautogui.position()}')
"
```

## 🔗 پروژه‌های مرجع این فاز

| پروژه | نوع | کاربرد |
|-------|-----|--------|
| **browser-use** | 📦 Clone to `vendor/` | Browser automation (77k stars) |
| **Skyvern** | 📦 Clone to `vendor/` | Form filling با vision (20k stars) |
| **RPA Framework** | 📥 pip install | Desktop/Email/PDF libs (1.5k stars) |
| **Stagehand** | 💡 Idea | Self-healing patterns |
| **pyautogui** | 📥 pip install | Mouse/keyboard control |
| **pywinauto** | 📥 pip install | Windows UI automation |

---

## گام ۱: Clone Vendor Projects

### توضیح
Clone کردن browser-use و Skyvern به فولدر vendor.

### کارها
1. Clone browser-use
2. Clone Skyvern
3. Setup vendor structure
4. Create aria_extensions

### پرامپت Codex

```
Setup vendor projects for ARIA Hand:

Reference: Docs/project-structure.md section 13

Execute these commands to clone vendor projects:

```bash
# Create vendor directory
mkdir -p vendor

# Clone browser-use
cd vendor
git clone https://github.com/browser-use/browser-use.git
cd browser-use
git checkout v0.5.2  # or latest stable
rm -rf .git  # Remove git history
cd ..

# Clone Skyvern
git clone https://github.com/Skyvern-AI/skyvern.git
cd skyvern
git checkout v0.5.0  # or latest stable
rm -rf .git
cd ..

cd ..
```

Create vendor structure files:

1. vendor/README.md
```markdown
# Vendored Projects

These are forked/customized third-party projects.

## Projects

| Project | Upstream | Version | Purpose |
|---------|----------|---------|---------|
| browser-use | github.com/browser-use/browser-use | v0.5.2 | Browser automation |
| skyvern | github.com/Skyvern-AI/skyvern | v0.5.0 | Form filling with vision |

## Customization Pattern

Each project has an `aria_extensions/` folder with our custom code:
- HITL hooks
- Kafka event emission
- Custom adapters

## Updating

To update from upstream:
1. Check UPSTREAM_VERSION.md for current version
2. Fetch upstream changes
3. Merge carefully, preserving aria_extensions/
4. Update UPSTREAM_VERSION.md
```

2. vendor/browser-use/UPSTREAM_VERSION.md
```markdown
# Upstream Version

- **Repository**: https://github.com/browser-use/browser-use
- **Version**: v0.5.2
- **Commit**: [commit hash]
- **Date**: 2026-02-02

## Changes from Upstream

- Added `aria_extensions/` folder
- Added HITL hooks in agent
- Added Kafka event emission
```

3. vendor/browser-use/aria_extensions/__init__.py
   - Export custom extensions

4. vendor/browser-use/aria_extensions/hitl_hooks.py
   - HITL integration points

5. vendor/browser-use/aria_extensions/event_emitter.py
   - Kafka event emission

6. Similar structure for vendor/skyvern/
```

---

## گام ۲: Capability Interface

### توضیح
تعریف interface برای capabilities و نتایج.

### کارها
1. Capability enum
2. CapabilityResult model
3. Adapter interface

### پرامپت Codex

```
Create Capability interface for ARIA Hand in src/aria/core/hand/capability.py:

Reference: Docs/capability-catalog.md and Docs/tool-adapter-contract.md

```python
from abc import ABC, abstractmethod
from enum import Enum
from pydantic import BaseModel
from typing import Any, Optional
from datetime import datetime

class CapabilityCategory(str, Enum):
    WEB = "web"
    DESKTOP = "desktop"
    CURSOR = "cursor"
    ML = "ml"
    FILE = "file"

class Capability(str, Enum):
    """All available capabilities."""
    
    # Web capabilities
    WEB_NAVIGATE = "web.navigate"
    WEB_CLICK = "web.click"
    WEB_FILL = "web.fill"
    WEB_SELECT = "web.select"
    WEB_EXTRACT = "web.extract"
    WEB_SCREENSHOT = "web.screenshot"
    WEB_SCROLL = "web.scroll"
    WEB_WAIT = "web.wait"
    WEB_UPLOAD = "web.upload"
    
    # Desktop capabilities
    DESKTOP_CLICK = "desktop.click"
    DESKTOP_TYPE = "desktop.type"
    DESKTOP_HOTKEY = "desktop.hotkey"
    DESKTOP_SCREENSHOT = "desktop.screenshot"
    DESKTOP_FIND_WINDOW = "desktop.find_window"
    DESKTOP_FOCUS_WINDOW = "desktop.focus_window"
    
    # Cursor/IDE capabilities
    CURSOR_OPEN_FILE = "cursor.open_file"
    CURSOR_EDIT = "cursor.edit"
    CURSOR_RUN_COMMAND = "cursor.run_command"
    CURSOR_CHAT = "cursor.chat"
    
    # ML capabilities
    ML_MATCH_JOB = "ml.match_job"
    ML_GENERATE_COVER_LETTER = "ml.generate_cover_letter"
    ML_EXTRACT_JOB_INFO = "ml.extract_job_info"
    
    @property
    def category(self) -> CapabilityCategory:
        prefix = self.value.split(".")[0]
        return CapabilityCategory(prefix)

class CapabilityResult(BaseModel):
    """Result of capability execution."""
    success: bool
    data: dict[str, Any] | None = None
    error: str | None = None
    duration_ms: int = 0
    screenshot_ref: str | None = None
    metadata: dict[str, Any] = {}
    
    @classmethod
    def ok(cls, data: dict = None, **kwargs) -> "CapabilityResult":
        return cls(success=True, data=data or {}, **kwargs)
    
    @classmethod
    def fail(cls, error: str, **kwargs) -> "CapabilityResult":
        return cls(success=False, error=error, **kwargs)

class ExecutionContext(BaseModel):
    """Context passed to capability execution."""
    session_id: str
    domain: str
    step_id: str | None = None
    timeout: int = 30
    retry_count: int = 0
    metadata: dict[str, Any] = {}

class CapabilityAdapter(ABC):
    """
    Base class for capability adapters.
    
    Each adapter handles a category of capabilities.
    """
    
    @property
    @abstractmethod
    def category(self) -> CapabilityCategory:
        """Return the category this adapter handles."""
        pass
    
    @property
    @abstractmethod
    def capabilities(self) -> list[Capability]:
        """Return list of capabilities this adapter provides."""
        pass
    
    @abstractmethod
    async def execute(
        self,
        capability: Capability,
        parameters: dict[str, Any],
        context: ExecutionContext
    ) -> CapabilityResult:
        """Execute a capability with given parameters."""
        pass
    
    async def initialize(self) -> None:
        """Initialize the adapter (optional)."""
        pass
    
    async def cleanup(self) -> None:
        """Cleanup resources (optional)."""
        pass
```

---

## گام ۳: Browser Adapter

### توضیح
پیاده‌سازی adapter برای browser automation با Playwright.

### کارها
1. BrowserAdapter class
2. Playwright integration
3. browser-use integration
4. HITL hooks

### پرامپت Codex

```
Create Browser Adapter for ARIA Hand in src/aria/adapters/browser/adapter.py:

Reference: Docs/tool-adapter-contract.md and browser-use documentation

📦 Clone: browser-use from vendor/browser-use/

```python
import asyncio
from playwright.async_api import async_playwright, Page, Browser
from typing import Any
from aria.core.hand.capability import (
    CapabilityAdapter, CapabilityCategory, Capability,
    CapabilityResult, ExecutionContext
)
from aria.core.eye import get_eye
from aria.utils.logging import get_logger
from aria.utils.events import EventEmitter, EventType
import time

logger = get_logger(__name__)

class BrowserAdapter(CapabilityAdapter):
    """
    Browser automation adapter using Playwright.
    
    Handles all web.* capabilities.
    """
    
    def __init__(self):
        self._playwright = None
        self._browser: Browser | None = None
        self._page: Page | None = None
        self._eye = None
    
    @property
    def category(self) -> CapabilityCategory:
        return CapabilityCategory.WEB
    
    @property
    def capabilities(self) -> list[Capability]:
        return [
            Capability.WEB_NAVIGATE,
            Capability.WEB_CLICK,
            Capability.WEB_FILL,
            Capability.WEB_SELECT,
            Capability.WEB_EXTRACT,
            Capability.WEB_SCREENSHOT,
            Capability.WEB_SCROLL,
            Capability.WEB_WAIT,
            Capability.WEB_UPLOAD,
        ]
    
    async def initialize(self) -> None:
        """Start browser."""
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(
            headless=False  # Visible for HITL
        )
        self._page = await self._browser.new_page()
        
        # Connect Eye to browser
        self._eye = await get_eye()
        self._eye.set_browser_page(self._page)
        
        logger.info("Browser adapter initialized")
    
    async def cleanup(self) -> None:
        """Close browser."""
        if self._page:
            await self._page.close()
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
        logger.info("Browser adapter cleaned up")
    
    async def execute(
        self,
        capability: Capability,
        parameters: dict[str, Any],
        context: ExecutionContext
    ) -> CapabilityResult:
        """Execute browser capability."""
        start_time = time.time()
        
        # Emit start event
        await EventEmitter.emit(
            EventType.HAND_EXECUTION_STARTED,
            {
                "capability": capability.value,
                "parameters": parameters,
                "step_id": context.step_id
            }
        )
        
        try:
            result = await self._execute_capability(capability, parameters, context)
            duration_ms = int((time.time() - start_time) * 1000)
            result.duration_ms = duration_ms
            
            # Emit completion event
            await EventEmitter.emit(
                EventType.HAND_EXECUTION_COMPLETED,
                {
                    "capability": capability.value,
                    "success": result.success,
                    "duration_ms": duration_ms
                }
            )
            
            return result
            
        except Exception as e:
            logger.exception("Browser execution failed", capability=capability.value)
            duration_ms = int((time.time() - start_time) * 1000)
            
            await EventEmitter.emit(
                EventType.HAND_EXECUTION_FAILED,
                {
                    "capability": capability.value,
                    "error": str(e),
                    "duration_ms": duration_ms
                }
            )
            
            return CapabilityResult.fail(str(e), duration_ms=duration_ms)
    
    async def _execute_capability(
        self,
        capability: Capability,
        parameters: dict[str, Any],
        context: ExecutionContext
    ) -> CapabilityResult:
        """Internal capability execution."""
        
        if capability == Capability.WEB_NAVIGATE:
            return await self._navigate(parameters)
        
        elif capability == Capability.WEB_CLICK:
            return await self._click(parameters)
        
        elif capability == Capability.WEB_FILL:
            return await self._fill(parameters)
        
        elif capability == Capability.WEB_SELECT:
            return await self._select(parameters)
        
        elif capability == Capability.WEB_EXTRACT:
            return await self._extract(parameters)
        
        elif capability == Capability.WEB_SCREENSHOT:
            return await self._screenshot(parameters)
        
        elif capability == Capability.WEB_SCROLL:
            return await self._scroll(parameters)
        
        elif capability == Capability.WEB_WAIT:
            return await self._wait(parameters)
        
        elif capability == Capability.WEB_UPLOAD:
            return await self._upload(parameters)
        
        return CapabilityResult.fail(f"Unknown capability: {capability}")
    
    async def _navigate(self, params: dict) -> CapabilityResult:
        """Navigate to URL."""
        url = params.get("url")
        if not url:
            return CapabilityResult.fail("URL required")
        
        await self._page.goto(url, wait_until="domcontentloaded")
        
        return CapabilityResult.ok({
            "url": self._page.url,
            "title": await self._page.title()
        })
    
    async def _click(self, params: dict) -> CapabilityResult:
        """Click element."""
        selector = params.get("selector")
        text = params.get("text")
        
        if selector:
            await self._page.click(selector, timeout=params.get("timeout", 5000))
        elif text:
            await self._page.get_by_text(text).click(timeout=params.get("timeout", 5000))
        else:
            return CapabilityResult.fail("selector or text required")
        
        return CapabilityResult.ok({"clicked": selector or text})
    
    async def _fill(self, params: dict) -> CapabilityResult:
        """Fill input field."""
        selector = params.get("selector")
        value = params.get("value", "")
        
        if not selector:
            return CapabilityResult.fail("selector required")
        
        await self._page.fill(selector, value)
        
        return CapabilityResult.ok({"filled": selector, "value": value})
    
    async def _select(self, params: dict) -> CapabilityResult:
        """Select from dropdown."""
        selector = params.get("selector")
        value = params.get("value")
        
        if not selector or not value:
            return CapabilityResult.fail("selector and value required")
        
        await self._page.select_option(selector, value)
        
        return CapabilityResult.ok({"selected": value})
    
    async def _extract(self, params: dict) -> CapabilityResult:
        """Extract text from element."""
        selector = params.get("selector")
        
        if not selector:
            return CapabilityResult.fail("selector required")
        
        element = await self._page.query_selector(selector)
        if element:
            text = await element.inner_text()
            return CapabilityResult.ok({"text": text})
        
        return CapabilityResult.fail(f"Element not found: {selector}")
    
    async def _screenshot(self, params: dict) -> CapabilityResult:
        """Take screenshot."""
        full_page = params.get("full_page", False)
        
        screenshot = await self._eye.screenshot_service.capture_browser(
            full_page=full_page
        )
        
        return CapabilityResult.ok({
            "screenshot_ref": screenshot.ref
        }, screenshot_ref=screenshot.ref)
    
    async def _scroll(self, params: dict) -> CapabilityResult:
        """Scroll page."""
        direction = params.get("direction", "down")
        amount = params.get("amount", 300)
        
        if direction == "down":
            await self._page.evaluate(f"window.scrollBy(0, {amount})")
        elif direction == "up":
            await self._page.evaluate(f"window.scrollBy(0, -{amount})")
        
        return CapabilityResult.ok({"scrolled": direction, "amount": amount})
    
    async def _wait(self, params: dict) -> CapabilityResult:
        """Wait for condition."""
        selector = params.get("selector")
        timeout = params.get("timeout", 5000)
        
        if selector:
            await self._page.wait_for_selector(selector, timeout=timeout)
            return CapabilityResult.ok({"waited_for": selector})
        
        # Simple time wait
        await asyncio.sleep(timeout / 1000)
        return CapabilityResult.ok({"waited_ms": timeout})
    
    async def _upload(self, params: dict) -> CapabilityResult:
        """Upload file."""
        selector = params.get("selector")
        file_path = params.get("file_path")
        
        if not selector or not file_path:
            return CapabilityResult.fail("selector and file_path required")
        
        await self._page.set_input_files(selector, file_path)
        
        return CapabilityResult.ok({"uploaded": file_path})
    
    @property
    def page(self) -> Page:
        """Get current page."""
        return self._page
```

Also create src/aria/adapters/browser/__init__.py
```

---

## گام ۴: Desktop Adapter

### توضیح
پیاده‌سازی adapter برای desktop automation.

### کارها
1. DesktopAdapter class
2. pyautogui integration
3. pywinauto integration
4. Screen capture

### پرامپت Codex

```
Create Desktop Adapter for ARIA Hand in src/aria/adapters/desktop/adapter.py:

Reference: Docs/tool-adapter-contract.md section Desktop RPA

📥 pip install: pyautogui, pywinauto

```python
import pyautogui
import pywinauto
from pywinauto import Application
import time
from typing import Any
from aria.core.hand.capability import (
    CapabilityAdapter, CapabilityCategory, Capability,
    CapabilityResult, ExecutionContext
)
from aria.utils.logging import get_logger
from aria.utils.events import EventEmitter, EventType

logger = get_logger(__name__)

# Safety settings
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.1

class DesktopAdapter(CapabilityAdapter):
    """
    Desktop automation adapter using pyautogui and pywinauto.
    
    Handles all desktop.* capabilities.
    """
    
    def __init__(self):
        self._current_app: Application | None = None
    
    @property
    def category(self) -> CapabilityCategory:
        return CapabilityCategory.DESKTOP
    
    @property
    def capabilities(self) -> list[Capability]:
        return [
            Capability.DESKTOP_CLICK,
            Capability.DESKTOP_TYPE,
            Capability.DESKTOP_HOTKEY,
            Capability.DESKTOP_SCREENSHOT,
            Capability.DESKTOP_FIND_WINDOW,
            Capability.DESKTOP_FOCUS_WINDOW,
        ]
    
    async def initialize(self) -> None:
        """No initialization needed for desktop."""
        logger.info("Desktop adapter initialized")
    
    async def cleanup(self) -> None:
        """No cleanup needed."""
        pass
    
    async def execute(
        self,
        capability: Capability,
        parameters: dict[str, Any],
        context: ExecutionContext
    ) -> CapabilityResult:
        """Execute desktop capability."""
        start_time = time.time()
        
        await EventEmitter.emit(
            EventType.HAND_EXECUTION_STARTED,
            {
                "capability": capability.value,
                "parameters": parameters,
                "step_id": context.step_id
            }
        )
        
        try:
            result = await self._execute_capability(capability, parameters, context)
            duration_ms = int((time.time() - start_time) * 1000)
            result.duration_ms = duration_ms
            
            await EventEmitter.emit(
                EventType.HAND_EXECUTION_COMPLETED,
                {
                    "capability": capability.value,
                    "success": result.success,
                    "duration_ms": duration_ms
                }
            )
            
            return result
            
        except Exception as e:
            logger.exception("Desktop execution failed", capability=capability.value)
            duration_ms = int((time.time() - start_time) * 1000)
            
            await EventEmitter.emit(
                EventType.HAND_EXECUTION_FAILED,
                {
                    "capability": capability.value,
                    "error": str(e),
                    "duration_ms": duration_ms
                }
            )
            
            return CapabilityResult.fail(str(e), duration_ms=duration_ms)
    
    async def _execute_capability(
        self,
        capability: Capability,
        parameters: dict[str, Any],
        context: ExecutionContext
    ) -> CapabilityResult:
        """Internal capability execution."""
        
        if capability == Capability.DESKTOP_CLICK:
            return await self._click(parameters)
        
        elif capability == Capability.DESKTOP_TYPE:
            return await self._type(parameters)
        
        elif capability == Capability.DESKTOP_HOTKEY:
            return await self._hotkey(parameters)
        
        elif capability == Capability.DESKTOP_SCREENSHOT:
            return await self._screenshot(parameters)
        
        elif capability == Capability.DESKTOP_FIND_WINDOW:
            return await self._find_window(parameters)
        
        elif capability == Capability.DESKTOP_FOCUS_WINDOW:
            return await self._focus_window(parameters)
        
        return CapabilityResult.fail(f"Unknown capability: {capability}")
    
    async def _click(self, params: dict) -> CapabilityResult:
        """Click at coordinates or on element."""
        x = params.get("x")
        y = params.get("y")
        button = params.get("button", "left")
        clicks = params.get("clicks", 1)
        
        if x is not None and y is not None:
            pyautogui.click(x, y, clicks=clicks, button=button)
            return CapabilityResult.ok({"clicked_at": (x, y)})
        
        return CapabilityResult.fail("x and y coordinates required")
    
    async def _type(self, params: dict) -> CapabilityResult:
        """Type text."""
        text = params.get("text", "")
        interval = params.get("interval", 0.05)
        
        pyautogui.typewrite(text, interval=interval)
        
        return CapabilityResult.ok({"typed": text[:50]})
    
    async def _hotkey(self, params: dict) -> CapabilityResult:
        """Press key combination."""
        keys = params.get("keys", [])
        
        if not keys:
            return CapabilityResult.fail("keys list required")
        
        pyautogui.hotkey(*keys)
        
        return CapabilityResult.ok({"pressed": "+".join(keys)})
    
    async def _screenshot(self, params: dict) -> CapabilityResult:
        """Take desktop screenshot."""
        region = params.get("region")  # (left, top, width, height)
        
        from aria.core.eye import get_eye
        eye = await get_eye()
        screenshot = await eye.screenshot_service.capture_desktop(region=region)
        
        return CapabilityResult.ok({
            "screenshot_ref": screenshot.ref
        }, screenshot_ref=screenshot.ref)
    
    async def _find_window(self, params: dict) -> CapabilityResult:
        """Find window by title."""
        title = params.get("title")
        
        if not title:
            return CapabilityResult.fail("title required")
        
        try:
            windows = pyautogui.getWindowsWithTitle(title)
            if windows:
                win = windows[0]
                return CapabilityResult.ok({
                    "found": True,
                    "title": win.title,
                    "position": (win.left, win.top),
                    "size": (win.width, win.height)
                })
            return CapabilityResult.ok({"found": False})
        except Exception as e:
            return CapabilityResult.fail(str(e))
    
    async def _focus_window(self, params: dict) -> CapabilityResult:
        """Focus/activate window."""
        title = params.get("title")
        
        if not title:
            return CapabilityResult.fail("title required")
        
        try:
            windows = pyautogui.getWindowsWithTitle(title)
            if windows:
                windows[0].activate()
                return CapabilityResult.ok({"focused": title})
            return CapabilityResult.fail(f"Window not found: {title}")
        except Exception as e:
            return CapabilityResult.fail(str(e))
```

Also create src/aria/adapters/desktop/__init__.py
```

---

## گام ۵: Form Filler (Skyvern Integration)

### توضیح
یکپارچه‌سازی Skyvern برای form filling هوشمند.

### کارها
1. FormFillerAdapter
2. Skyvern integration
3. Vision-based filling

### پرامپت Codex

```
Create Form Filler adapter using Skyvern in src/aria/adapters/browser/form_filler.py:

Reference: vendor/skyvern/ and Skyvern documentation

📦 Clone: Skyvern from vendor/skyvern/

💡 Idea: Use Skyvern's vision-based form detection for complex forms

```python
from typing import Any
from aria.core.hand.capability import CapabilityResult
from aria.core.eye import get_eye
from aria.utils.logging import get_logger

logger = get_logger(__name__)

class FormFiller:
    """
    Intelligent form filler using Skyvern's approach.
    
    Uses vision to:
    - Detect form fields
    - Map data to fields
    - Fill in correct order
    - Handle complex layouts
    """
    
    def __init__(self, browser_adapter):
        self.browser = browser_adapter
        self._eye = None
    
    async def fill_form(
        self,
        form_data: dict[str, Any],
        context: dict = None
    ) -> CapabilityResult:
        """
        Fill a form intelligently.
        
        Args:
            form_data: Dict mapping field names/descriptions to values
                e.g., {"First Name": "John", "Email": "john@example.com"}
            context: Additional context (page type, etc.)
        
        Returns:
            CapabilityResult with filled fields
        """
        if self._eye is None:
            self._eye = await get_eye()
        
        # Get current observation
        observation = await self._eye.observe(
            domain="job_apply",
            source="browser"
        )
        
        # Extract form fields from observation
        form_fields = self._extract_form_fields(observation)
        
        # Map data to fields
        field_mapping = self._map_data_to_fields(form_data, form_fields)
        
        filled_fields = []
        errors = []
        
        for field_name, (selector, value) in field_mapping.items():
            try:
                # Fill the field
                if selector:
                    await self.browser.page.fill(selector, str(value))
                    filled_fields.append(field_name)
                    logger.debug(f"Filled field: {field_name}")
            except Exception as e:
                errors.append(f"{field_name}: {str(e)}")
                logger.warning(f"Failed to fill {field_name}: {e}")
        
        if errors:
            return CapabilityResult(
                success=len(filled_fields) > 0,
                data={
                    "filled": filled_fields,
                    "errors": errors
                },
                error="; ".join(errors) if not filled_fields else None
            )
        
        return CapabilityResult.ok({
            "filled": filled_fields,
            "total": len(field_mapping)
        })
    
    def _extract_form_fields(self, observation) -> list[dict]:
        """Extract form fields from VLM observation."""
        fields = []
        
        for element in observation.elements:
            if element.type.value in ["input", "select", "checkbox", "radio"]:
                fields.append({
                    "type": element.type.value,
                    "label": element.text or "",
                    "location": element.location,
                    "attributes": element.attributes
                })
        
        # Also check VLM analysis
        if observation.vlm_analysis:
            for elem in observation.vlm_analysis.get("elements", []):
                if elem.get("type") in ["input", "select", "checkbox", "radio"]:
                    if not any(f["label"] == elem.get("label") for f in fields):
                        fields.append(elem)
        
        return fields
    
    def _map_data_to_fields(
        self,
        data: dict[str, Any],
        fields: list[dict]
    ) -> dict[str, tuple[str | None, Any]]:
        """
        Map form data to detected fields.
        
        Uses fuzzy matching on labels.
        """
        mapping = {}
        
        for data_key, value in data.items():
            best_match = None
            best_score = 0
            
            for field in fields:
                label = field.get("label", "").lower()
                data_key_lower = data_key.lower()
                
                # Simple matching
                if data_key_lower in label or label in data_key_lower:
                    score = len(set(data_key_lower) & set(label))
                    if score > best_score:
                        best_score = score
                        best_match = field
            
            if best_match:
                # Try to get selector
                selector = None
                if best_match.get("attributes", {}).get("id"):
                    selector = f"#{best_match['attributes']['id']}"
                elif best_match.get("attributes", {}).get("name"):
                    selector = f"[name='{best_match['attributes']['name']}']"
                
                mapping[data_key] = (selector, value)
            else:
                # No match found, will need VLM-based location
                mapping[data_key] = (None, value)
        
        return mapping
    
    async def fill_with_vision(
        self,
        field_description: str,
        value: str
    ) -> CapabilityResult:
        """
        Fill a field using VLM to locate it.
        
        Fallback when DOM selectors fail.
        """
        # Use Eye to locate element
        element = await self._eye.locate_element(field_description)
        
        if element and element.location:
            # Click on element center
            x, y = element.location.center
            await self.browser.page.mouse.click(x, y)
            
            # Type value
            await self.browser.page.keyboard.type(value)
            
            return CapabilityResult.ok({
                "filled_by_vision": field_description,
                "location": (x, y)
            })
        
        return CapabilityResult.fail(f"Could not locate field: {field_description}")
```

---

## گام ۶: ML Adapter

### توضیح
پیاده‌سازی adapter برای ML capabilities (job matching, etc.).

### کارها
1. MLAdapter class
2. Job matching
3. Cover letter generation

### پرامپت Codex

```
Create ML Adapter for ARIA Hand in src/aria/adapters/ml/adapter.py:

Reference: Docs/capability-catalog.md ML capabilities

```python
from typing import Any
from aria.core.hand.capability import (
    CapabilityAdapter, CapabilityCategory, Capability,
    CapabilityResult, ExecutionContext
)
from aria.core.llm import get_llm_client, Message, ModelRole
from aria.utils.logging import get_logger

logger = get_logger(__name__)

class MLAdapter(CapabilityAdapter):
    """
    ML capabilities adapter.
    
    Handles:
    - Job matching
    - Cover letter generation
    - Information extraction
    """
    
    def __init__(self):
        self.llm = get_llm_client()
    
    @property
    def category(self) -> CapabilityCategory:
        return CapabilityCategory.ML
    
    @property
    def capabilities(self) -> list[Capability]:
        return [
            Capability.ML_MATCH_JOB,
            Capability.ML_GENERATE_COVER_LETTER,
            Capability.ML_EXTRACT_JOB_INFO,
        ]
    
    async def execute(
        self,
        capability: Capability,
        parameters: dict[str, Any],
        context: ExecutionContext
    ) -> CapabilityResult:
        """Execute ML capability."""
        try:
            if capability == Capability.ML_MATCH_JOB:
                return await self._match_job(parameters)
            
            elif capability == Capability.ML_GENERATE_COVER_LETTER:
                return await self._generate_cover_letter(parameters)
            
            elif capability == Capability.ML_EXTRACT_JOB_INFO:
                return await self._extract_job_info(parameters)
            
            return CapabilityResult.fail(f"Unknown capability: {capability}")
            
        except Exception as e:
            logger.exception("ML execution failed")
            return CapabilityResult.fail(str(e))
    
    async def _match_job(self, params: dict) -> CapabilityResult:
        """Match job to user profile."""
        job_data = params.get("job_data", {})
        profile = params.get("profile", {})
        
        prompt = f"""Analyze this job posting and user profile.
        
Job:
Title: {job_data.get('title', 'Unknown')}
Company: {job_data.get('company', 'Unknown')}
Description: {job_data.get('description', '')[:2000]}
Requirements: {job_data.get('requirements', [])}

Profile:
Skills: {profile.get('skills', [])}
Experience: {profile.get('experience_years', 0)} years
Preferences: {profile.get('preferences', {})}

Rate the match from 0-100 and explain why.
Output JSON: {{"score": 85, "reasons": ["...", "..."], "missing": ["..."]}}
"""
        
        response = await self.llm.generate(
            [Message(role="user", content=prompt)],
            role=ModelRole.BRAIN,
            temperature=0.3
        )
        
        # Parse response
        import json
        try:
            result = json.loads(response.content)
        except:
            result = {"score": 50, "raw": response.content}
        
        return CapabilityResult.ok(result)
    
    async def _generate_cover_letter(self, params: dict) -> CapabilityResult:
        """Generate personalized cover letter."""
        job_data = params.get("job_data", {})
        profile = params.get("profile", {})
        style = params.get("style", "professional")
        
        prompt = f"""Write a {style} cover letter for this job application.

Job:
Title: {job_data.get('title')}
Company: {job_data.get('company')}
Key Requirements: {job_data.get('requirements', [])}

Applicant:
Name: {profile.get('name')}
Experience: {profile.get('experience_summary', '')}
Key Skills: {profile.get('skills', [])}

Write a compelling cover letter (3-4 paragraphs) that:
1. Shows enthusiasm for the role
2. Highlights relevant experience
3. Addresses key requirements
4. Includes a strong closing
"""
        
        response = await self.llm.generate(
            [Message(role="user", content=prompt)],
            role=ModelRole.BRAIN,
            temperature=0.7
        )
        
        return CapabilityResult.ok({
            "cover_letter": response.content,
            "word_count": len(response.content.split())
        })
    
    async def _extract_job_info(self, params: dict) -> CapabilityResult:
        """Extract structured info from job posting."""
        text = params.get("text", "")
        url = params.get("url", "")
        
        # If URL provided, use Crawl4AI
        if url and not text:
            try:
                from crawl4ai import AsyncWebCrawler
                async with AsyncWebCrawler() as crawler:
                    result = await crawler.arun(url=url)
                    text = result.markdown
            except Exception as e:
                logger.warning(f"Crawl4AI failed: {e}")
        
        prompt = f"""Extract job information from this posting:

{text[:4000]}

Output JSON:
{{
    "title": "Job Title",
    "company": "Company Name",
    "location": "City, State or Remote",
    "salary_range": "if mentioned",
    "job_type": "Full-time/Part-time/Contract",
    "experience_required": "X years",
    "skills_required": ["skill1", "skill2"],
    "responsibilities": ["resp1", "resp2"],
    "benefits": ["benefit1"],
    "application_deadline": "if mentioned"
}}
"""
        
        response = await self.llm.generate(
            [Message(role="user", content=prompt)],
            role=ModelRole.BRAIN,
            temperature=0.1
        )
        
        import json
        try:
            result = json.loads(response.content)
        except:
            result = {"raw": response.content}
        
        return CapabilityResult.ok(result)
```

---

## گام ۷: Hand Service

### توضیح
Service اصلی Hand که همه adapters را مدیریت می‌کند.

### کارها
1. Hand class
2. Adapter registry
3. Capability routing
4. Error handling

### پرامپت Codex

```
Create Hand service for ARIA in src/aria/core/hand/hand.py:

Reference: Docs/architecture.md section 2.3

```python
from typing import Any
from aria.core.hand.capability import (
    Capability, CapabilityAdapter, CapabilityCategory,
    CapabilityResult, ExecutionContext
)
from aria.adapters.browser import BrowserAdapter
from aria.adapters.desktop import DesktopAdapter
from aria.adapters.ml import MLAdapter
from aria.utils.logging import get_logger

logger = get_logger(__name__)

class Hand:
    """
    ARIA Hand - the execution component.
    
    Responsibilities:
    - Route capabilities to appropriate adapters
    - Manage adapter lifecycle
    - Handle errors and retries
    """
    
    def __init__(self):
        self._adapters: dict[CapabilityCategory, CapabilityAdapter] = {}
        self._initialized = False
    
    async def initialize(self) -> None:
        """Initialize all adapters."""
        if self._initialized:
            return
        
        # Register adapters
        self._adapters[CapabilityCategory.WEB] = BrowserAdapter()
        self._adapters[CapabilityCategory.DESKTOP] = DesktopAdapter()
        self._adapters[CapabilityCategory.ML] = MLAdapter()
        
        # Initialize each
        for adapter in self._adapters.values():
            await adapter.initialize()
        
        self._initialized = True
        logger.info("Hand initialized with adapters", adapters=list(self._adapters.keys()))
    
    async def cleanup(self) -> None:
        """Cleanup all adapters."""
        for adapter in self._adapters.values():
            await adapter.cleanup()
        self._adapters.clear()
        self._initialized = False
    
    def register_adapter(self, adapter: CapabilityAdapter) -> None:
        """Register a custom adapter."""
        self._adapters[adapter.category] = adapter
    
    def get_adapter(self, capability: Capability) -> CapabilityAdapter | None:
        """Get adapter for capability."""
        return self._adapters.get(capability.category)
    
    async def execute(
        self,
        capability: str | Capability,
        parameters: dict[str, Any],
        context: dict | ExecutionContext = None
    ) -> CapabilityResult:
        """
        Execute a capability.
        
        Args:
            capability: Capability name or enum
            parameters: Parameters for the capability
            context: Execution context
        
        Returns:
            CapabilityResult with success/failure and data
        """
        if not self._initialized:
            await self.initialize()
        
        # Convert string to enum
        if isinstance(capability, str):
            try:
                capability = Capability(capability)
            except ValueError:
                return CapabilityResult.fail(f"Unknown capability: {capability}")
        
        # Convert context
        if context is None:
            context = ExecutionContext(
                session_id="unknown",
                domain="unknown"
            )
        elif isinstance(context, dict):
            context = ExecutionContext(**context)
        
        # Get adapter
        adapter = self.get_adapter(capability)
        if adapter is None:
            return CapabilityResult.fail(
                f"No adapter for capability category: {capability.category}"
            )
        
        logger.debug(
            "Executing capability",
            capability=capability.value,
            adapter=adapter.__class__.__name__
        )
        
        # Execute
        return await adapter.execute(capability, parameters, context)
    
    async def execute_with_retry(
        self,
        capability: str | Capability,
        parameters: dict[str, Any],
        context: dict | ExecutionContext = None,
        max_retries: int = 3,
        retry_delay: float = 1.0
    ) -> CapabilityResult:
        """Execute with automatic retry on failure."""
        import asyncio
        
        last_result = None
        for attempt in range(max_retries):
            result = await self.execute(capability, parameters, context)
            
            if result.success:
                return result
            
            last_result = result
            
            if attempt < max_retries - 1:
                logger.warning(
                    "Capability failed, retrying",
                    capability=capability if isinstance(capability, str) else capability.value,
                    attempt=attempt + 1,
                    error=result.error
                )
                await asyncio.sleep(retry_delay * (attempt + 1))
        
        return last_result or CapabilityResult.fail("Max retries exceeded")
    
    @property
    def browser_adapter(self) -> BrowserAdapter:
        """Get browser adapter for direct access."""
        return self._adapters.get(CapabilityCategory.WEB)

# Singleton
_hand: Hand | None = None

async def get_hand() -> Hand:
    global _hand
    if _hand is None:
        _hand = Hand()
        await _hand.initialize()
    return _hand
```

Also update src/aria/core/hand/__init__.py to export:
- Hand, get_hand
- Capability, CapabilityResult, ExecutionContext
- All adapter classes
```

---

## گام ۸: Integration Tests

### توضیح
تست‌های یکپارچه‌سازی برای Hand.

### کارها
1. Browser adapter tests
2. Desktop adapter tests
3. Hand routing tests

### پرامپت Codex

```
Create tests for ARIA Hand in tests/:

1. tests/unit/test_capability.py
   - Test Capability enum
   - Test CapabilityResult creation
   - Test ExecutionContext

2. tests/integration/test_browser_adapter.py
   ```python
   import pytest
   from aria.adapters.browser import BrowserAdapter
   from aria.core.hand.capability import Capability, ExecutionContext

   @pytest.fixture
   async def browser():
       adapter = BrowserAdapter()
       await adapter.initialize()
       yield adapter
       await adapter.cleanup()

   @pytest.mark.asyncio
   async def test_navigate(browser):
       result = await browser.execute(
           Capability.WEB_NAVIGATE,
           {"url": "https://example.com"},
           ExecutionContext(session_id="test", domain="test")
       )
       assert result.success
       assert "example.com" in result.data["url"]

   @pytest.mark.asyncio
   async def test_screenshot(browser):
       await browser.execute(
           Capability.WEB_NAVIGATE,
           {"url": "https://example.com"},
           ExecutionContext(session_id="test", domain="test")
       )
       
       result = await browser.execute(
           Capability.WEB_SCREENSHOT,
           {},
           ExecutionContext(session_id="test", domain="test")
       )
       assert result.success
       assert result.screenshot_ref is not None
   ```

3. tests/integration/test_hand.py
   ```python
   import pytest
   from aria.core.hand import Hand, get_hand
   from aria.core.hand.capability import Capability

   @pytest.mark.asyncio
   async def test_hand_initialization():
       hand = Hand()
       await hand.initialize()
       assert hand._initialized
       await hand.cleanup()

   @pytest.mark.asyncio
   async def test_capability_routing():
       hand = await get_hand()
       
       # Test web capability routes to browser
       adapter = hand.get_adapter(Capability.WEB_NAVIGATE)
       assert adapter is not None
       
       # Test ML capability routes to ML adapter
       adapter = hand.get_adapter(Capability.ML_MATCH_JOB)
       assert adapter is not None

   @pytest.mark.asyncio
   async def test_execute_ml():
       hand = await get_hand()
       
       result = await hand.execute(
           "ml.extract_job_info",
           {"text": "Software Engineer at Google. 5 years experience required."},
           {"session_id": "test", "domain": "job_apply"}
       )
       
       assert result.success
       assert "title" in result.data or "raw" in result.data
   ```

4. tests/integration/test_form_filler.py
   - Test form detection
   - Test field mapping
   - Test vision fallback
```

---

## ✅ چک‌لیست تکمیل فاز ۵

- [ ] vendor/browser-use/ cloned و customized
- [ ] vendor/skyvern/ cloned و customized
- [ ] BrowserAdapter همه web.* را handle می‌کند
- [ ] DesktopAdapter همه desktop.* را handle می‌کند
- [ ] MLAdapter همه ml.* را handle می‌کند
- [ ] FormFiller فرم‌ها را هوشمند پر می‌کند
- [ ] Hand routing درست کار می‌کند
- [ ] تست‌ها پاس می‌شوند

---

## 📎 خروجی‌های فاز

```
vendor/
├── browser-use/
│   ├── UPSTREAM_VERSION.md
│   └── aria_extensions/
└── skyvern/
    ├── UPSTREAM_VERSION.md
    └── aria_extensions/

src/aria/
├── core/hand/
│   ├── __init__.py
│   ├── hand.py
│   └── capability.py
└── adapters/
    ├── browser/
    │   ├── __init__.py
    │   ├── adapter.py
    │   └── form_filler.py
    ├── desktop/
    │   ├── __init__.py
    │   └── adapter.py
    └── ml/
        ├── __init__.py
        └── adapter.py
```

---

## 🔧 تغییرات Dynamic Browser Automation (2026-02-10)

### حذف Hardcoded Selectors
- **Browser Adapter:** جایگزینی CSS/XPath با Playwright semantic locators (`get_by_role`, `get_by_text`, `get_by_label`, `get_by_placeholder`)
- **Dynamic:** همه interactions حالا semantic-based هستند

### Dynamic Search Surface Detection
- **قابلیت:** `_open_search_surface()` - JavaScript evaluation برای scoring و ranking elements
- **Fallback:** Keyboard shortcuts (Control+K, /)

### Dynamic Overlay Dismissal
- **قابلیت:** `_dismiss_overlay()` - JavaScript evaluation برای پیدا کردن close buttons
- **Fallback:** Escape key

### Persian Number Normalization
- **فایل جدید:** `src/aria/utils/numbers.py`
- **قابلیت:** `normalize_price_to_int()` - تبدیل اعداد فارسی/عربی به integer
- **پشتیبانی:** Persian numerals, Arabic-Indic, comma separators, currency words

### Page Snapshot & Visual Context
- **قابلیت:** `_collect_page_snapshot()` و `_collect_visual_context()` برای Brain decision-making

### Browser Launch Resilience
- **Fallback:** System Chrome/Edge اگر Playwright browsers نصب نباشند
- **Auto-install:** تلاش برای نصب Playwright browsers

---

## ➡️ فاز بعدی

[Phase 6: Job Apply Plugin](phase-06-job-apply.md)

## Reality Findings (Phase 4)
- قبل از اجرای capability، `Action Firewall` الزاماً اجرا می‌شود.
- تصمیم policy به‌صورت evidence در خروجی Hand ضمیمه می‌شود (`policy_evaluation`).

## What Changed in Phase 4
- مسیرهای کد: `src/aria/core/policy_wall/action_firewall.py`, `src/aria/core/hand/executor.py`, `src/aria/core/hand/hand.py`.
- کنترل‌ها: command/path deny, captcha->ASK_USER, gate برای high-impact actions, runtime domain policy.
- تست‌های مرجع: `tests/unit/core/policy_wall/test_action_firewall.py`, `tests/unit/core/policy_wall/test_captcha_policy.py`, `tests/integration/test_phase4_replay_cannot_bypass_policy.py`.

## Risks / Mitigations
- ریسک: افزایش ASK_USER در مسیرهای بدون metadata.
- کنترل: metadata صریح برای automation + allowlist مدیریت‌شده با PR.

## Reality Findings (Phase 5)
- Hand اکنون برای execution خارجی evidence pack استاندارد تولید می‌کند (`src/aria/core/hand/evidence_pack.py`).
- قبل از execution واقعی، sandbox policy در `src/aria/core/hand/sandbox.py` ارزیابی و در `src/aria/core/hand/executor.py` enforce می‌شود.
- trust score runtime در `src/aria/core/hand/trust_score.py` ثبت/به‌روزرسانی می‌شود و در نتیجه اجرای Hand قابل مشاهده است.
- مسیر delegation ایزوله برای remote runner در `src/aria/core/hand/remote_runner.py` فعال شده (feature-flagged).

## What changed in Phase 5
- کدهای جدید/اصلی:
  - `src/aria/core/hand/evidence_pack.py`
  - `src/aria/core/hand/sandbox.py`
  - `src/aria/core/hand/trust_score.py`
  - `src/aria/core/hand/remote_runner.py`
  - `src/aria/core/hand/adapter_contract.py`
  - `src/aria/core/hand/executor.py` (wiring و enforcement)
- قراردادها:
  - `contracts/execution_evidence/v1/schema.json`
  - `contracts/execution_evidence/v1/examples/valid.json`

## Risks / Mitigations (Phase 5)
- ریسک: اگر `network_allowlist_domains` ناقص باشد، executionهای مجاز هم block می‌شوند.
  - کنترل: مدیریت allowlist از مسیر config و review governance.
- ریسک: trust score محافظه‌کار باعث افزایش نیاز به confirmation/judge.
  - کنترل: به‌روزرسانی score با شواهد runtime معتبر و audit دوره‌ای.

## Test Evidence (Phase 5)
- `tests/unit/core/hand/test_evidence_pack_phase5.py`
- `tests/unit/core/hand/test_sandbox_phase5.py`
- `tests/unit/core/hand/test_trust_score_phase5.py`
- `tests/unit/core/hand/test_remote_runner_phase5.py`
- `tests/unit/core/hand/test_adapter_contract_phase5.py`
- `tests/integration/test_phase5_sandbox_block_and_evidence.py`
- `tests/integration/test_phase5_high_risk_confirmation_gate.py`
- `tests/integration/test_phase5_remote_runner_isolation.py`
- `tests/e2e/test_phase5_safe_external_action.py`
- `tests/e2e/test_phase5_unsafe_action_blocked.py`

## Reality Findings (Phase 6)
- امنیت remote runner برای rollout/promotion یادگیری با gate اختصاصی validate می‌شود (mTLS + identity + signed receipt).
- اجرای hand همچنان decision owner نیست؛ فقط enforcement/evidence را ارائه می‌دهد.

## What changed in Phase 6
- `src/aria/core/hand/remote_runner.py`
- `src/aria/core/hand/executor.py`
- `src/aria/config/tooling_execution.py`
- `config/tooling_execution.yaml`

## Risks / Mitigations
- ریسک: runner غیرمجاز با identity جعلی.
  - کنترل: `validate_remote_runner_security` در `promotion.py` + تست unauthorized.

## Evidence
- `tests/integration/test_phase6_remote_runner_security.py`

## Reality Findings (Phase 6.1)
- مسیر اجرای remote runner قبل از هر side-effect یک preflight policy اجرا می‌کند و در production بدون allowlist معتبر fail-closed می‌شود.
- تطابق `expected_runner_identity` با هویت پاسخ‌دهنده اجباری است و mismatch باعث reject می‌شود.

## What changed in Phase 6.1
- کدها:
  - `src/aria/core/hand/remote_runner.py`
  - `src/aria/config/tooling_execution.py`
  - `src/aria/config/settings.py`
  - `config/tooling_execution.yaml`
- runbook:
  - `Docs/learning-remote-runner-allowlist-runbook.md`

## Risks / Mitigations (Phase 6.1)
- ریسک: چرخش هویت runner بدون overlap باعث قطع موقت سرویس.
  - کنترل: rotation دو مرحله‌ای با overlap و validation در staging.

## Evidence (Phase 6.1)
- `tests/integration/test_phase6_1_remote_runner_allowlist.py`
- `scripts/ci/check_phase6_1_learning_prod_hardening.py` (production misconfig => fail-closed)

## به‌روزرسانی هم‌راستا با Phase 9 (Golden Path + Kill Switch)
### Reality Findings
- در مرز اجرای Hand، kill-switchهای Phase 9 به صورت fail-closed enforce شدند.
- مسیرهای `disable_hand_execution` و `force_safe_mode_confirm` در Runtime فعال شدند.

### What changed in Phase 9
- `src/aria/core/hand/executor.py`
- `src/aria/core/hand/hand.py`
- `src/aria/core/config/feature_flags.py`
- `scripts/drills/run_kill_switch_drill.py`

### Risks / Mitigations
- Risk: هشدارهای noisy در drill context.
- Mitigation: اجرای drill اتوماتیک + gate `check_phase9_kill_switch_readiness.py`.

### Code/Test References
- `tests/integration/test_phase9_kill_switch_drill.py`
- `tests/e2e/phase9/test_phase9_error_recovery.py`
- `evidence/phase9/phase9_exec_10.log`
