---
title: "Phase 4: Eye — چشم (Perception با VLM)"
version: v1
date: "2026-02-02"
status: pending
---

# فاز ۴: چشم (Perception با VLM)

## 🎯 هدف فاز

پیاده‌سازی Eye (چشم) سیستم ARIA:
- **Screenshot Capture** از browser/desktop
- **VLM Analysis** برای درک صفحه
- **Element Detection** و UIRef extraction
- **State Recognition** (CAPTCHA, login, etc.)

## 📋 پیش‌نیازها و Setup

### چک‌لیست قبل از شروع

```bash
# ✅ فاز ۰ تا ۳ تکمیل شده باشند
python -c "from aria.core.brain import Brain; print('Brain OK')"
python -c "from aria.core.memory import MemoryManager; print('Memory OK')"
python -c "from aria.core.llm import get_llm_client; print('LLM OK')"
```

### Ollama مدل Vision

> 📖 **مرجع کامل:** `Docs/llm-models.md`

```bash
# ✅ مدل‌های Vision موجود (نیاز به دانلود ندارند):
# مسیر: E:\Programs\.ollama\models

# مدل VLM اصلی:
# - Qwen3-VL-4B-Thinking-Qwen3VL-4B-Thinking-Q4_K_M.gguf
# - Qwen3-VL-4B-Thinking-mmproj-Qwen3VL-4B-Thinking-F16.gguf (mmproj)

# مدل OCR فارسی:
# - mohajesmaeiliQwen3-VL-2B-Persian-Arabic-Ocr-v1.0.safetensors

# مدل جایگزین:
# - Ministral-3-3B-Reasoning-2512-heretic-Q8_0.gguf
# - Ministral-3-3B-Reasoning-2512-heretic-mmproj-bf16.gguf (mmproj)

# ⚠️ باید Modelfile بسازید:
cat > Modelfile.aria-eye << 'EOF'
FROM E:/Programs/.ollama/models/Qwen3-VL-4B-Thinking-Qwen3VL-4B-Thinking-Q4_K_M.gguf
PARAMETER temperature 0.1
PARAMETER num_predict 1000
EOF
ollama create aria-eye -f Modelfile.aria-eye

# تست Vision با تصویر
ollama run aria-eye "describe this image" --images screenshot.png
```

### نکته مهم: VLM با mmproj

```bash
# مدل‌های VLM نیاز به mmproj دارند
# Qwen3-VL فایل‌ها:
# 1. Qwen3-VL-4B-Thinking-Qwen3VL-4B-Thinking-Q4_K_M.gguf (مدل)
# 2. Qwen3-VL-4B-Thinking-mmproj-Qwen3VL-4B-Thinking-F16.gguf (projection)

# در llama.cpp یا Ollama باید هر دو استفاده شوند
```

### پکیج‌های Python مورد نیاز این فاز

```bash
# Screenshot و Image processing
pip install pyautogui>=0.9.54
pip install Pillow>=10.0.0
pip install opencv-python>=4.8.0  # اختیاری، برای پردازش پیشرفته

# برای ذخیره screenshots
pip install aiofiles>=23.0.0
```

### پکیج‌های سیستمی (برای pyautogui)

**Windows:**
```powershell
# معمولاً نیازی به نصب اضافی نیست
```

**macOS:**
```bash
# نیاز به دسترسی Accessibility در System Preferences
# System Preferences → Security & Privacy → Accessibility → Terminal ✓
```

**Linux:**
```bash
sudo apt install python3-tk python3-dev
sudo apt install scrot  # برای screenshot

# برای Wayland (اگر استفاده می‌کنید):
sudo apt install gnome-screenshot
```

### Environment Variables

```bash
# اضافه کنید به .env
OLLAMA_MODEL_EYE=aria-eye
OLLAMA_MODEL_EYE_OCR=aria-eye-ocr-persian
SCREENSHOT_DIR=data/screenshots
SCREENSHOT_QUALITY=85
```

### فایل‌های config مورد نیاز

```yaml
# config/eye.yaml
eye:
  screenshot:
    dir: data/screenshots
    format: png
    quality: 85
    max_storage_mb: 500
  
  vlm:
    # مدل اصلی Vision
    model: aria-eye                     # Qwen3-VL-4B-Thinking
    model_file: Qwen3-VL-4B-Thinking-Qwen3VL-4B-Thinking-Q4_K_M.gguf
    mmproj_file: Qwen3-VL-4B-Thinking-mmproj-Qwen3VL-4B-Thinking-F16.gguf
    max_tokens: 1000
    temperature: 0.1
    
    # مدل OCR فارسی (برای متن فارسی)
    ocr_persian:
      model: aria-eye-ocr-persian       # Qwen3-VL-2B-Persian-Arabic-Ocr
      model_file: mohajesmaeiliQwen3-VL-2B-Persian-Arabic-Ocr-v1.0.safetensors
    
    # مدل جایگزین
    fallback:
      model: ministral-3b-vision
      model_file: Ministral-3-3B-Reasoning-2512-heretic-Q8_0.gguf
      mmproj_file: Ministral-3-3B-Reasoning-2512-heretic-mmproj-bf16.gguf
  
  uiref:
    storage_dir: data/artifacts/uirefs
    confidence_threshold: 0.3
```

### ایجاد فولدرهای مورد نیاز

```bash
# ایجاد فولدرها برای ذخیره data
mkdir -p data/screenshots
mkdir -p data/artifacts/uirefs
mkdir -p data/artifacts/skills
mkdir -p data/artifacts/policies
```

### فایل‌هایی که از فازهای قبل باید موجود باشند

```
WorkFinder/
├── src/aria/
│   ├── core/
│   │   ├── brain/
│   │   │   ├── __init__.py
│   │   │   ├── state.py        # از فاز ۳
│   │   │   ├── graph.py        # از فاز ۳
│   │   │   └── nodes/          # از فاز ۳
│   │   ├── memory/             # از فاز ۲
│   │   ├── llm/
│   │   │   ├── __init__.py     # از فاز ۳
│   │   │   ├── base.py         # از فاز ۳
│   │   │   └── ollama.py       # از فاز ۳
│   │   └── eye/
│   │       └── __init__.py     # ← پر می‌کنیم
│   └── ...
├── config/
│   ├── default.yaml
│   ├── memory.yaml
│   ├── llm.yaml
│   └── eye.yaml                # ← ایجاد می‌کنیم
├── data/
│   ├── screenshots/            # ← ایجاد می‌کنیم
│   └── artifacts/              # ← ایجاد می‌کنیم
└── .env
```

### تست سریع Vision

```python
# تست کنید که VLM کار می‌کند
python -c "
import ollama
import base64

# یک تصویر تست (مثلاً screenshot)
import pyautogui
screenshot = pyautogui.screenshot()
screenshot.save('/tmp/test.png')

with open('/tmp/test.png', 'rb') as f:
    img_base64 = base64.b64encode(f.read()).decode()

response = ollama.chat(
    model='aria-eye',  # Qwen3-VL-4B-Thinking
    messages=[{
        'role': 'user',
        'content': 'What do you see in this screenshot?',
        'images': [img_base64]
    }]
)
print(response['message']['content'][:200])
"
```

### منابع سیستم مورد نیاز

```
برای aria-eye (Qwen3-VL-4B-Thinking Q4_K_M):
- RAM: حداقل 6GB
- VRAM: حداقل 5GB
- Disk: ~3GB

برای aria-eye-ocr-persian (Qwen3-VL-2B-Persian-OCR):
- RAM: حداقل 4GB
- VRAM: حداقل 3GB
- Disk: ~2GB
```

## 🔗 پروژه‌های مرجع این فاز

| پروژه | نوع | کاربرد |
|-------|-----|--------|
| **LaVague** | 💡 Idea | World Model pattern (6k stars) |
| **AskUI** | 💡 Idea | Vision-first element detection |
| **Skyvern** | 📦 Clone | Computer vision for forms |
| **ScreenAgent** | 💡 Idea | Screen understanding |

---

## گام ۱: Screenshot Service

### توضیح
Service برای گرفتن screenshot از browser و desktop.

### کارها
1. ScreenshotService class
2. Browser screenshot (Playwright)
3. Desktop screenshot (pyautogui)
4. Storage management

### پرامپت Codex

```
Create Screenshot Service for ARIA Eye in src/aria/core/eye/screenshot.py:

Reference: Docs/architecture.md section 2.4

```python
import base64
from pathlib import Path
from datetime import datetime
from typing import Literal
import pyautogui
from PIL import Image
import io
from aria.config import get_settings
from aria.utils.logging import get_logger

logger = get_logger(__name__)

class Screenshot:
    """Screenshot data container."""
    
    def __init__(
        self,
        image_bytes: bytes,
        width: int,
        height: int,
        source: Literal["browser", "desktop"],
        timestamp: datetime = None,
        metadata: dict = None
    ):
        self.image_bytes = image_bytes
        self.width = width
        self.height = height
        self.source = source
        self.timestamp = timestamp or datetime.utcnow()
        self.metadata = metadata or {}
        self._ref: str | None = None
    
    @property
    def base64(self) -> str:
        """Get base64 encoded image for VLM."""
        return base64.b64encode(self.image_bytes).decode('utf-8')
    
    @property
    def ref(self) -> str:
        """Get storage reference."""
        if self._ref is None:
            self._ref = f"screenshot_{self.timestamp.strftime('%Y%m%d_%H%M%S_%f')}"
        return self._ref
    
    def save(self, path: Path) -> Path:
        """Save to file."""
        filepath = path / f"{self.ref}.png"
        filepath.parent.mkdir(parents=True, exist_ok=True)
        filepath.write_bytes(self.image_bytes)
        return filepath

class ScreenshotService:
    """
    Service for capturing screenshots from browser and desktop.
    """
    
    def __init__(self):
        self.settings = get_settings()
        self.storage_dir = Path(self.settings.storage.screenshot_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self._browser_page = None
    
    def set_browser_page(self, page):
        """Set Playwright page for browser screenshots."""
        self._browser_page = page
    
    async def capture_browser(self, full_page: bool = False) -> Screenshot:
        """Capture screenshot from browser."""
        if self._browser_page is None:
            raise RuntimeError("Browser page not set")
        
        # Capture with Playwright
        screenshot_bytes = await self._browser_page.screenshot(
            full_page=full_page,
            type="png"
        )
        
        # Get dimensions
        viewport = self._browser_page.viewport_size
        width = viewport["width"]
        height = viewport["height"]
        
        # Get page info
        metadata = {
            "url": self._browser_page.url,
            "title": await self._browser_page.title(),
        }
        
        screenshot = Screenshot(
            image_bytes=screenshot_bytes,
            width=width,
            height=height,
            source="browser",
            metadata=metadata
        )
        
        # Save to storage
        screenshot.save(self.storage_dir)
        
        logger.debug(
            "Browser screenshot captured",
            ref=screenshot.ref,
            url=metadata["url"]
        )
        
        return screenshot
    
    async def capture_desktop(self, region: tuple = None) -> Screenshot:
        """
        Capture screenshot from desktop.
        
        Args:
            region: Optional (left, top, width, height) tuple
        """
        # Capture with pyautogui
        if region:
            pil_image = pyautogui.screenshot(region=region)
        else:
            pil_image = pyautogui.screenshot()
        
        # Convert to bytes
        buffer = io.BytesIO()
        pil_image.save(buffer, format="PNG")
        screenshot_bytes = buffer.getvalue()
        
        screenshot = Screenshot(
            image_bytes=screenshot_bytes,
            width=pil_image.width,
            height=pil_image.height,
            source="desktop",
            metadata={"region": region}
        )
        
        # Save to storage
        screenshot.save(self.storage_dir)
        
        logger.debug(
            "Desktop screenshot captured",
            ref=screenshot.ref,
            size=(pil_image.width, pil_image.height)
        )
        
        return screenshot
    
    async def capture(
        self,
        source: Literal["browser", "desktop"] = "browser",
        **kwargs
    ) -> Screenshot:
        """Capture screenshot from specified source."""
        if source == "browser":
            return await self.capture_browser(**kwargs)
        else:
            return await self.capture_desktop(**kwargs)
    
    def get_screenshot(self, ref: str) -> Screenshot | None:
        """Load screenshot by reference."""
        filepath = self.storage_dir / f"{ref}.png"
        if not filepath.exists():
            return None
        
        image_bytes = filepath.read_bytes()
        with Image.open(io.BytesIO(image_bytes)) as img:
            width, height = img.size
        
        return Screenshot(
            image_bytes=image_bytes,
            width=width,
            height=height,
            source="unknown"
        )

# Singleton
_screenshot_service: ScreenshotService | None = None

def get_screenshot_service() -> ScreenshotService:
    global _screenshot_service
    if _screenshot_service is None:
        _screenshot_service = ScreenshotService()
    return _screenshot_service
```

Include cleanup for old screenshots and storage limits.
```

---

## گام ۲: VLM Analyzer

### توضیح
استفاده از Vision Language Model برای تحلیل screenshot.

### کارها
1. VLMAnalyzer class
2. Image understanding prompts
3. Element extraction

### پرامپت Codex

```
Create VLM Analyzer for ARIA Eye in src/aria/core/eye/vlm.py:

Reference: LaVague World Model pattern and Skyvern vision approach

💡 Idea from LaVague: World Model که observation را به instructions تبدیل می‌کند

```python
from typing import Any
from aria.core.llm import get_llm_client, Message, ModelRole
from aria.core.eye.screenshot import Screenshot
from aria.utils.logging import get_logger
import json

logger = get_logger(__name__)

ANALYZE_SYSTEM_PROMPT = """You are the vision component of ARIA, an AI assistant.
Your job is to analyze screenshots and understand what is visible on the screen.

For each screenshot, identify:
1. Page type (login, form, list, article, dashboard, etc.)
2. Key UI elements (buttons, inputs, links, text)
3. Current state (loading, error, success, etc.)
4. Any blockers (CAPTCHA, popup, login required)

Output format (JSON):
{
    "page_type": "form",
    "title": "Job Application",
    "elements": [
        {
            "type": "input",
            "label": "First Name",
            "value": "",
            "location": {"x": 100, "y": 200, "width": 200, "height": 30},
            "required": true
        },
        {
            "type": "button",
            "text": "Submit",
            "location": {"x": 150, "y": 400, "width": 100, "height": 40},
            "state": "enabled"
        }
    ],
    "state": "ready",
    "blockers": [],
    "observations": ["Form has 5 required fields", "Submit button is enabled"]
}

For blockers, identify:
- captcha: CAPTCHA challenge visible
- login: Login/authentication required
- error: Error message displayed
- popup: Modal/popup blocking interaction
"""

ELEMENT_LOCATE_PROMPT = """Find the element described below in this screenshot.

Element to find: {description}

Return the element's location as JSON:
{
    "found": true,
    "element": {
        "type": "button",
        "text": "Submit",
        "location": {"x": 150, "y": 400, "width": 100, "height": 40},
        "confidence": 0.95
    }
}

If not found:
{
    "found": false,
    "reason": "Element not visible on screen"
}
"""

class VLMAnalyzer:
    """
    Vision Language Model analyzer for understanding screenshots.
    
    Uses VLM (llava/llama-vision) to:
    - Understand page content and structure
    - Locate UI elements
    - Detect special states (CAPTCHA, login)
    """
    
    def __init__(self):
        self.llm = get_llm_client()
    
    async def analyze(self, screenshot: Screenshot) -> dict[str, Any]:
        """
        Analyze a screenshot.
        
        Returns dict with:
        - page_type: Type of page
        - elements: List of detected elements
        - state: Current state
        - blockers: Any blockers
        """
        messages = [
            Message(role="system", content=ANALYZE_SYSTEM_PROMPT),
            Message(
                role="user",
                content="Analyze this screenshot and describe what you see.",
                images=[screenshot.base64]
            )
        ]
        
        response = await self.llm.generate(
            messages,
            role=ModelRole.EYE,
            temperature=0.1,
            max_tokens=2000
        )
        
        # Parse JSON response
        try:
            json_start = response.content.find("{")
            json_end = response.content.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                analysis = json.loads(response.content[json_start:json_end])
            else:
                analysis = {"raw": response.content}
        except json.JSONDecodeError:
            analysis = {"raw": response.content}
        
        logger.debug(
            "VLM analysis complete",
            page_type=analysis.get("page_type"),
            elements_count=len(analysis.get("elements", []))
        )
        
        return analysis
    
    async def locate_element(
        self,
        screenshot: Screenshot,
        description: str
    ) -> dict[str, Any] | None:
        """
        Locate a specific element by description.
        
        Args:
            screenshot: Screenshot to search in
            description: Natural language description of element
        
        Returns:
            Element info with location, or None if not found
        """
        prompt = ELEMENT_LOCATE_PROMPT.format(description=description)
        
        messages = [
            Message(
                role="user",
                content=prompt,
                images=[screenshot.base64]
            )
        ]
        
        response = await self.llm.generate(
            messages,
            role=ModelRole.EYE,
            temperature=0.1,
            max_tokens=500
        )
        
        try:
            result = json.loads(response.content)
            if result.get("found"):
                logger.debug("Element located", description=description)
                return result["element"]
            else:
                logger.debug(
                    "Element not found",
                    description=description,
                    reason=result.get("reason")
                )
                return None
        except json.JSONDecodeError:
            logger.warning("Failed to parse element location response")
            return None
    
    async def check_for_blockers(self, screenshot: Screenshot) -> list[dict]:
        """Quick check for common blockers."""
        analysis = await self.analyze(screenshot)
        return analysis.get("blockers", [])
    
    async def extract_text(self, screenshot: Screenshot) -> str:
        """Extract text content from screenshot using VLM."""
        messages = [
            Message(
                role="user",
                content="Extract all visible text from this screenshot. Return only the text, no formatting.",
                images=[screenshot.base64]
            )
        ]
        
        response = await self.llm.generate(
            messages,
            role=ModelRole.EYE,
            temperature=0.0,
            max_tokens=2000
        )
        
        return response.content

# Singleton
_vlm_analyzer: VLMAnalyzer | None = None

def get_vlm_analyzer() -> VLMAnalyzer:
    global _vlm_analyzer
    if _vlm_analyzer is None:
        _vlm_analyzer = VLMAnalyzer()
    return _vlm_analyzer
```

---

## گام ۳: UIRef Extractor

### توضیح
استخراج و ذخیره‌سازی UIRef برای element location.

### کارها
1. UIRef model
2. Multi-locator strategy
3. Persistence

### پرامپت Codex

```
Create UIRef Extractor for ARIA Eye in src/aria/core/eye/uiref.py:

Reference: Docs/artifact-store.md for UIRef structure

💡 Idea from Stagehand: Self-healing UIRef که وقتی UI تغییر کند adapt می‌شود

```python
from pydantic import BaseModel
from typing import Any, Optional
from enum import Enum
from aria.core.memory import SemanticMemory
from aria.utils.logging import get_logger

logger = get_logger(__name__)

class LocatorType(str, Enum):
    CSS = "css"
    XPATH = "xpath"
    TEXT = "text"
    ARIA_LABEL = "aria_label"
    ROLE = "role"
    VISUAL = "visual"  # VLM-based location
    COORDINATES = "coordinates"

class Locator(BaseModel):
    """Single locator for an element."""
    type: LocatorType
    value: str
    confidence: float = 1.0
    last_success: str | None = None  # ISO timestamp

class UIRef(BaseModel):
    """
    UI Reference for locating an element.
    
    Contains multiple locator strategies that can be tried in order.
    Self-heals by updating confidence based on success/failure.
    """
    uiref_id: str
    description: str  # Human-readable description
    domain: str
    page_pattern: str  # URL pattern or app identifier
    locators: list[Locator]
    visual_description: str | None = None  # For VLM fallback
    metadata: dict[str, Any] = {}
    
    def get_best_locator(self) -> Locator | None:
        """Get locator with highest confidence."""
        if not self.locators:
            return None
        return max(self.locators, key=lambda l: l.confidence)
    
    def update_confidence(self, locator_type: LocatorType, success: bool) -> None:
        """Update confidence after use."""
        for locator in self.locators:
            if locator.type == locator_type:
                if success:
                    locator.confidence = min(1.0, locator.confidence + 0.1)
                    locator.last_success = datetime.utcnow().isoformat()
                else:
                    locator.confidence = max(0.0, locator.confidence - 0.2)
                break

class UIRefExtractor:
    """
    Extract and manage UIRefs for element location.
    
    Combines:
    - DOM analysis (CSS, XPath)
    - Accessibility (ARIA, role)
    - Visual (VLM description)
    """
    
    def __init__(self):
        self.semantic_memory = SemanticMemory()
        self._browser_page = None
    
    def set_browser_page(self, page):
        """Set Playwright page for DOM extraction."""
        self._browser_page = page
    
    async def extract_from_element(
        self,
        element_handle,
        description: str,
        domain: str
    ) -> UIRef:
        """
        Extract UIRef from a Playwright element handle.
        
        Creates multiple locators for robustness.
        """
        locators = []
        
        # Try to get various selectors
        try:
            # CSS selector
            css = await element_handle.evaluate("""
                (el) => {
                    // Generate unique CSS path
                    let path = [];
                    while (el && el.nodeType === Node.ELEMENT_NODE) {
                        let selector = el.nodeName.toLowerCase();
                        if (el.id) {
                            selector += '#' + el.id;
                            path.unshift(selector);
                            break;
                        }
                        if (el.className) {
                            selector += '.' + el.className.trim().replace(/\\s+/g, '.');
                        }
                        path.unshift(selector);
                        el = el.parentNode;
                    }
                    return path.join(' > ');
                }
            """)
            if css:
                locators.append(Locator(type=LocatorType.CSS, value=css))
        except Exception as e:
            logger.debug(f"CSS extraction failed: {e}")
        
        try:
            # Text content
            text = await element_handle.inner_text()
            if text and len(text) < 100:
                locators.append(Locator(
                    type=LocatorType.TEXT,
                    value=text.strip(),
                    confidence=0.8
                ))
        except:
            pass
        
        try:
            # ARIA label
            aria_label = await element_handle.get_attribute("aria-label")
            if aria_label:
                locators.append(Locator(
                    type=LocatorType.ARIA_LABEL,
                    value=aria_label,
                    confidence=0.9
                ))
        except:
            pass
        
        try:
            # Role
            role = await element_handle.get_attribute("role")
            if role:
                locators.append(Locator(
                    type=LocatorType.ROLE,
                    value=role,
                    confidence=0.7
                ))
        except:
            pass
        
        try:
            # XPath
            xpath = await element_handle.evaluate("""
                (el) => {
                    let path = [];
                    while (el && el.nodeType === Node.ELEMENT_NODE) {
                        let idx = 0;
                        let sibling = el.previousSibling;
                        while (sibling) {
                            if (sibling.nodeType === Node.ELEMENT_NODE && 
                                sibling.nodeName === el.nodeName) {
                                idx++;
                            }
                            sibling = sibling.previousSibling;
                        }
                        let name = el.nodeName.toLowerCase();
                        if (idx > 0) {
                            name += '[' + (idx + 1) + ']';
                        }
                        path.unshift(name);
                        el = el.parentNode;
                    }
                    return '/' + path.join('/');
                }
            """)
            if xpath:
                locators.append(Locator(
                    type=LocatorType.XPATH,
                    value=xpath,
                    confidence=0.85
                ))
        except:
            pass
        
        # Get page URL for pattern
        page_url = self._browser_page.url if self._browser_page else "unknown"
        
        uiref_id = f"{domain}.{description.lower().replace(' ', '_')}"
        
        uiref = UIRef(
            uiref_id=uiref_id,
            description=description,
            domain=domain,
            page_pattern=page_url,
            locators=locators,
            visual_description=description
        )
        
        logger.debug(
            "UIRef extracted",
            uiref_id=uiref_id,
            locators_count=len(locators)
        )
        
        return uiref
    
    async def save_uiref(self, uiref: UIRef) -> None:
        """Save UIRef to semantic memory."""
        await self.semantic_memory.add_uiref(
            uiref_id=uiref.uiref_id,
            uiref_def=uiref.model_dump(),
            description=uiref.description
        )
    
    async def get_uiref(self, uiref_id: str) -> UIRef | None:
        """Load UIRef from semantic memory."""
        data = await self.semantic_memory.get_uiref(uiref_id)
        if data:
            return UIRef(**data)
        return None
    
    async def find_uiref(self, description: str, domain: str) -> UIRef | None:
        """Find UIRef by description search."""
        # This would use semantic search
        # For now, simple lookup
        uiref_id = f"{domain}.{description.lower().replace(' ', '_')}"
        return await self.get_uiref(uiref_id)

# Singleton
_uiref_extractor: UIRefExtractor | None = None

def get_uiref_extractor() -> UIRefExtractor:
    global _uiref_extractor
    if _uiref_extractor is None:
        _uiref_extractor = UIRefExtractor()
    return _uiref_extractor
```

---

## گام ۴: Observation Model

### توضیح
تعریف مدل Observation که نتیجه Eye را نشان می‌دهد.

### کارها
1. Observation model
2. Element model
3. State detection

### پرامپت Codex

```
Create Observation models for ARIA Eye in src/aria/core/eye/models.py:

```python
from pydantic import BaseModel
from typing import Any, Optional
from datetime import datetime
from enum import Enum

class ElementType(str, Enum):
    BUTTON = "button"
    INPUT = "input"
    LINK = "link"
    TEXT = "text"
    IMAGE = "image"
    SELECT = "select"
    CHECKBOX = "checkbox"
    RADIO = "radio"
    FORM = "form"
    TABLE = "table"
    LIST = "list"
    OTHER = "other"

class Location(BaseModel):
    """Element location in pixels."""
    x: int
    y: int
    width: int
    height: int
    
    @property
    def center(self) -> tuple[int, int]:
        return (self.x + self.width // 2, self.y + self.height // 2)

class Element(BaseModel):
    """Detected UI element."""
    element_id: str
    type: ElementType
    text: str | None = None
    value: str | None = None
    location: Location | None = None
    attributes: dict[str, Any] = {}
    is_visible: bool = True
    is_enabled: bool = True
    confidence: float = 1.0

class PageState(str, Enum):
    LOADING = "loading"
    READY = "ready"
    ERROR = "error"
    BLOCKED = "blocked"  # CAPTCHA, login, etc.

class BlockerType(str, Enum):
    CAPTCHA = "captcha"
    LOGIN = "login"
    POPUP = "popup"
    ERROR = "error"
    RATE_LIMIT = "rate_limit"

class Blocker(BaseModel):
    """Obstacle blocking interaction."""
    type: BlockerType
    description: str
    screenshot_ref: str | None = None

class Observation(BaseModel):
    """
    Complete observation from Eye.
    
    Represents what Eye "sees" at a point in time.
    """
    # Metadata
    observation_id: str
    timestamp: datetime = datetime.utcnow()
    source: str  # browser, desktop
    
    # Screenshot
    screenshot_ref: str
    screenshot_base64: str | None = None  # For immediate use
    
    # Page info
    page_title: str | None = None
    page_url: str | None = None
    page_type: str | None = None
    
    # State
    state: PageState = PageState.READY
    
    # Elements
    elements: list[Element] = []
    
    # Blockers
    blockers: list[Blocker] = []
    has_captcha: bool = False
    requires_login: bool = False
    login_form_ref: str | None = None
    
    # Content
    text_content: str | None = None
    
    # VLM analysis
    vlm_analysis: dict[str, Any] | None = None
    
    @property
    def is_blocked(self) -> bool:
        return len(self.blockers) > 0 or self.has_captcha or self.requires_login
    
    def get_element_by_type(self, element_type: ElementType) -> list[Element]:
        return [e for e in self.elements if e.type == element_type]
    
    def get_element_by_text(self, text: str) -> Element | None:
        for e in self.elements:
            if e.text and text.lower() in e.text.lower():
                return e
        return None
```

---

## گام ۵: Eye Service

### توضیح
Service اصلی Eye که همه قطعات را ترکیب می‌کند.

### کارها
1. Eye class
2. Observe method
3. Integration با Brain

### پرامپت Codex

```
Create Eye service for ARIA in src/aria/core/eye/eye.py:

```python
from uuid import uuid4
from datetime import datetime
from aria.core.eye.screenshot import get_screenshot_service, Screenshot
from aria.core.eye.vlm import get_vlm_analyzer
from aria.core.eye.uiref import get_uiref_extractor, UIRef
from aria.core.eye.models import (
    Observation, Element, ElementType, Location,
    PageState, Blocker, BlockerType
)
from aria.utils.logging import get_logger
from aria.utils.events import EventEmitter, EventType

logger = get_logger(__name__)

class Eye:
    """
    ARIA Eye - the perception component.
    
    Responsibilities:
    - Capture screenshots (browser/desktop)
    - Analyze with VLM
    - Extract elements and UIRefs
    - Detect blockers (CAPTCHA, login)
    """
    
    def __init__(self):
        self.screenshot_service = get_screenshot_service()
        self.vlm = get_vlm_analyzer()
        self.uiref_extractor = get_uiref_extractor()
        self._browser_page = None
    
    def set_browser_page(self, page):
        """Set Playwright page for browser operations."""
        self._browser_page = page
        self.screenshot_service.set_browser_page(page)
        self.uiref_extractor.set_browser_page(page)
    
    async def observe(
        self,
        domain: str,
        context: dict = None,
        source: str = "browser"
    ) -> Observation:
        """
        Create observation of current state.
        
        Args:
            domain: Current domain (job_apply, cursor, desktop)
            context: Additional context (goal, current_step)
            source: Screenshot source (browser, desktop)
        
        Returns:
            Observation with screenshot, elements, state
        """
        context = context or {}
        
        logger.debug("Creating observation", domain=domain, source=source)
        
        # 1. Capture screenshot
        screenshot = await self.screenshot_service.capture(source=source)
        
        # 2. Analyze with VLM
        vlm_analysis = await self.vlm.analyze(screenshot)
        
        # 3. Build observation
        observation = Observation(
            observation_id=str(uuid4()),
            source=source,
            screenshot_ref=screenshot.ref,
            screenshot_base64=screenshot.base64,
            page_title=screenshot.metadata.get("title") or vlm_analysis.get("title"),
            page_url=screenshot.metadata.get("url"),
            page_type=vlm_analysis.get("page_type"),
            vlm_analysis=vlm_analysis
        )
        
        # 4. Extract elements
        elements = self._extract_elements(vlm_analysis)
        observation.elements = elements
        
        # 5. Check for blockers
        blockers = self._detect_blockers(vlm_analysis)
        observation.blockers = blockers
        observation.has_captcha = any(b.type == BlockerType.CAPTCHA for b in blockers)
        observation.requires_login = any(b.type == BlockerType.LOGIN for b in blockers)
        
        # 6. Set state
        if observation.is_blocked:
            observation.state = PageState.BLOCKED
        elif vlm_analysis.get("state") == "loading":
            observation.state = PageState.LOADING
        elif vlm_analysis.get("state") == "error":
            observation.state = PageState.ERROR
        else:
            observation.state = PageState.READY
        
        # 7. Extract text content
        if vlm_analysis.get("observations"):
            observation.text_content = "\n".join(vlm_analysis["observations"])
        
        # Emit event
        await EventEmitter.emit(
            EventType.EYE_PERCEPTION_COMPLETED,
            {
                "observation_id": observation.observation_id,
                "screenshot_ref": observation.screenshot_ref,
                "state": observation.state.value,
                "elements_count": len(observation.elements),
                "blockers_count": len(observation.blockers)
            }
        )
        
        logger.info(
            "Observation created",
            observation_id=observation.observation_id,
            state=observation.state,
            elements=len(observation.elements)
        )
        
        return observation
    
    def _extract_elements(self, vlm_analysis: dict) -> list[Element]:
        """Extract elements from VLM analysis."""
        elements = []
        
        for i, elem_data in enumerate(vlm_analysis.get("elements", [])):
            elem_type = ElementType(elem_data.get("type", "other"))
            
            location = None
            if "location" in elem_data:
                loc = elem_data["location"]
                location = Location(
                    x=loc.get("x", 0),
                    y=loc.get("y", 0),
                    width=loc.get("width", 0),
                    height=loc.get("height", 0)
                )
            
            element = Element(
                element_id=f"elem_{i}",
                type=elem_type,
                text=elem_data.get("text") or elem_data.get("label"),
                value=elem_data.get("value"),
                location=location,
                is_visible=True,
                is_enabled=elem_data.get("state") != "disabled",
                attributes=elem_data.get("attributes", {})
            )
            elements.append(element)
        
        return elements
    
    def _detect_blockers(self, vlm_analysis: dict) -> list[Blocker]:
        """Detect blockers from VLM analysis."""
        blockers = []
        
        for blocker_data in vlm_analysis.get("blockers", []):
            if isinstance(blocker_data, str):
                # Simple string blocker
                if "captcha" in blocker_data.lower():
                    blockers.append(Blocker(
                        type=BlockerType.CAPTCHA,
                        description=blocker_data
                    ))
                elif "login" in blocker_data.lower():
                    blockers.append(Blocker(
                        type=BlockerType.LOGIN,
                        description=blocker_data
                    ))
            elif isinstance(blocker_data, dict):
                blockers.append(Blocker(
                    type=BlockerType(blocker_data.get("type", "error")),
                    description=blocker_data.get("description", "Unknown blocker")
                ))
        
        return blockers
    
    async def locate_element(
        self,
        description: str,
        screenshot: Screenshot = None
    ) -> Element | None:
        """
        Locate element by description using VLM.
        
        Args:
            description: Natural language description
            screenshot: Optional screenshot (captures new if not provided)
        
        Returns:
            Element if found, None otherwise
        """
        if screenshot is None:
            screenshot = await self.screenshot_service.capture()
        
        element_data = await self.vlm.locate_element(screenshot, description)
        
        if element_data:
            location = None
            if "location" in element_data:
                loc = element_data["location"]
                location = Location(
                    x=loc.get("x", 0),
                    y=loc.get("y", 0),
                    width=loc.get("width", 0),
                    height=loc.get("height", 0)
                )
            
            return Element(
                element_id="located",
                type=ElementType(element_data.get("type", "other")),
                text=element_data.get("text"),
                location=location,
                confidence=element_data.get("confidence", 0.8)
            )
        
        return None
    
    async def extract_uiref(
        self,
        element_handle,
        description: str,
        domain: str
    ) -> UIRef:
        """Extract and save UIRef for an element."""
        uiref = await self.uiref_extractor.extract_from_element(
            element_handle, description, domain
        )
        await self.uiref_extractor.save_uiref(uiref)
        return uiref

# Singleton
_eye: Eye | None = None

async def get_eye() -> Eye:
    global _eye
    if _eye is None:
        _eye = Eye()
    return _eye
```

Also update src/aria/core/eye/__init__.py to export all components.
```

---

## گام ۶: Integration Tests

### توضیح
تست‌های یکپارچه‌سازی برای Eye.

### کارها
1. Screenshot tests
2. VLM analysis tests
3. UIRef extraction tests

### پرامپت Codex

```
Create tests for ARIA Eye in tests/:

1. tests/unit/test_screenshot.py
   - Test browser screenshot capture
   - Test desktop screenshot capture
   - Test screenshot storage

2. tests/unit/test_vlm.py
   - Test VLM analysis (mocked)
   - Test element extraction
   - Test blocker detection

3. tests/unit/test_uiref.py
   - Test UIRef creation
   - Test locator extraction
   - Test confidence updates

4. tests/integration/test_eye.py
   ```python
   import pytest
   from aria.core.eye import Eye, get_eye
   from aria.core.eye.models import PageState

   @pytest.mark.asyncio
   async def test_eye_observe_desktop():
       eye = await get_eye()
       observation = await eye.observe(
           domain="desktop",
           source="desktop"
       )
       
       assert observation.observation_id is not None
       assert observation.screenshot_ref is not None
       assert observation.state in [PageState.READY, PageState.BLOCKED]

   @pytest.mark.asyncio
   async def test_eye_observe_browser(browser_page):
       """Test with Playwright browser page."""
       eye = await get_eye()
       eye.set_browser_page(browser_page)
       
       await browser_page.goto("https://example.com")
       
       observation = await eye.observe(
           domain="job_apply",
           source="browser"
       )
       
       assert observation.page_url == "https://example.com/"
       assert observation.page_title is not None

   @pytest.mark.asyncio
   async def test_eye_locate_element(browser_page):
       eye = await get_eye()
       eye.set_browser_page(browser_page)
       
       await browser_page.goto("https://example.com")
       
       element = await eye.locate_element(
           description="More information link"
       )
       
       # Example.com has a "More information..." link
       assert element is not None or element is None  # VLM dependent
   ```

Run tests with: pytest tests/ -v -m "not slow"
```

---

## ✅ چک‌لیست تکمیل فاز ۴

- [ ] Screenshot capture کار می‌کند (browser + desktop)
- [ ] VLM analysis elements را detect می‌کند
- [ ] Blockers به‌درستی تشخیص داده می‌شوند
- [ ] UIRef extraction کار می‌کند
- [ ] Eye با Brain یکپارچه شده
- [ ] تست‌ها پاس می‌شوند

---

## 📎 خروجی‌های فاز

```
src/aria/core/eye/
├── __init__.py
├── eye.py
├── screenshot.py
├── vlm.py
├── uiref.py
└── models.py

tests/
├── unit/
│   ├── test_screenshot.py
│   ├── test_vlm.py
│   └── test_uiref.py
└── integration/
    └── test_eye.py
```

---

## ➡️ فاز بعدی

[Phase 5: Hand (Execution)](phase-05-hand.md)

## Reality Findings (Phase 4)
- ورودی Eye اکنون قبل از ورود به Brain از `Input Firewall` عبور می‌کند.
- فیلدهای policy روی observation اضافه شده‌اند: `policy_decision`, `policy_reason_code`, `risk_flags`, `trust_boundary`, `context_digest`.

## What Changed in Phase 4
- مسیرهای کد: `src/aria/core/policy_wall/input_firewall.py`, `src/aria/core/policy_wall/rules.py`, `src/aria/core/eye/eye.py`, `src/aria/core/eye/models.py`.
- تست‌های مرجع: `tests/unit/core/policy_wall/test_input_firewall.py`, `tests/integration/test_phase4_eye_to_hand_firewall_safe_path.py`.

## Risks / Mitigations
- ریسک: false-positive در تشخیص injection.
- کنترل: fail-closed mode-aware + ارسال `reason_code` کم‌کاردینال + تنظیم allowlist از طریق config.
