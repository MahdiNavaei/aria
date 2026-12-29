# 📋 گزارش جامع استفاده از پروژه‌های Vendor و .research

> **تاریخ تهیه:** 2026-02-18  
> **منابع:** `vendor/`، `.research/`، کد backend/frontend/UI  
> **روش بررسی:** جستجوی import، ارجاع مسیر، و تحلیل کد واقعی

---

## فهرست مطالب

1. [خلاصه اجرایی](#۱-خلاصه-اجرایی)
2. [فهرست پروژه‌های Vendor](#۲-فهرست-پروژه‌های-vendor)
3. [تحلیل تفصیلی هر پروژه](#۳-تحلیل-تفصیلی-هر-پروژه)
4. [وضعیت .research](#۴-وضعیت-research)
5. [توصیه‌ها و جمع‌بندی](#۵-توصیه‌ها-و-جمع‌بندی)

---

## ۱. خلاصه اجرایی

### آمار کلی

| دسته | تعداد | توضیح |
|------|-------|-------|
| **پروژه‌های Vendor** | ۲۱ | فولدرهای داخل `vendor/` |
| **استفاده runtime واقعی** | ۴ | browser-use، aihawk، skyvern (فقط aria_extensions)، openadapt (فقط aria_extensions) |
| **استفاده از pip به‌جای vendor** | ۲ | crawl4ai، rpaframework، pywinauto |
| **استفاده نشده / فقط مرجع** | ۱۵ | agentql، notte، mcp-playwright، playwright-mcp، WinAppDriver، Windows-MCP، promptfoo، open-operator-evals، python-sdk، browser-use-web-ui، UI-TARS، UI-TARS-desktop، pywinauto (vendor)، servers |
| **فولدر .research** | خالی/غیرفعال | در workspace فعلی وجود ندارد یا خالی است |

### خلاصه وضعیت استفاده

| وضعیت | پروژه‌ها |
|-------|----------|
| ✅ **استفاده runtime کامل** | browser-use، aihawk |
| ⚠️ **استفاده جزئی (فقط aria_extensions)** | skyvern، openadapt |
| 📦 **استفاده از pip (vendor تکراری)** | crawl4ai |
| ❌ **استفاده نشده** | agentql، notte، mcp-playwright، playwright-mcp، WinAppDriver، Windows-MCP، promptfoo، open-operator-evals، python-sdk، browser-use-web-ui، UI-TARS، UI-TARS-desktop، rpaframework (در vendor)، servers |

---

## ۲. فهرست پروژه‌های Vendor

```
vendor/
├── agentql
├── aihawk
├── browser_use          ← احتمالاً symlink یا duplicate از browser-use
├── browser-use
├── browser-use-web-ui
├── crawl4ai
├── mcp-playwright
├── notte
├── open-operator-evals
├── openadapt
├── playwright-mcp
├── promptfoo
├── python-sdk
├── pywinauto
├── rpaframework
├── servers
├── skyvern
├── UI-TARS
├── UI-TARS-desktop
└── WinAppDriver
    Windows-MCP
```

---

## ۳. تحلیل تفصیلی هر پروژه

### ۳.۱ browser-use ✅ باید استفاده شود

#### چرا مفید است؟
- **Fallback LLM-based:** وقتی Playwright با selector/DOM شکست می‌خورد، browser-use با LLM و natural language دستور را اجرا می‌کند.
- **هم‌راستا با ADR-007:** Vision/Eye فقط در مسیر failure فعال می‌شود؛ browser-use همین نقش را برای web دارد.
- **پوشش capabilityها:** WEB_CLICK، WEB_FILL، WEB_SELECT، WEB_EXTRACT، WEB_UPLOAD وقتی DOM-based شکست بخورد.

#### کجا باید استفاده شود؟
| بخش | فایل | کار دقیق |
|-----|------|----------|
| **Hand / Browser** | `src/aria/adapters/browser/adapter.py` | در `execute()` خطوط ۶۳۴–۶۵۳: وقتی `result.success` نباشد و capability در `browser_use_fallback_caps` باشد، `execute_natural_language()` صدا زده شود |
| **همان فایل** | `_init_browser_use_agent()` خط ۷۵۹ | راه‌اندازی Agent و BrowserSession از `browser_use.agent.service` |
| **همان فایل** | `execute_natural_language()` خط ۶۷۷ | اجرای دستور natural language با browser-use Agent |
| **Extensions** | `vendor/browser-use/aria_extensions/` | BrowserEventEmitter برای Kafka، HITLHooks برای HITL |

#### وضعیت فعلی
✅ **در حال استفاده** — fallback برای WEB_CLICK/FILL/SELECT/EXTRACT/UPLOAD فعال است.

---

### ۳.۲ aihawk ✅ باید استفاده شود

#### چرا مفید است؟
- **LinkedIn Easy Apply:** اپلای خودکار روی LinkedIn با فرم‌های پیچیده.
- **هدف اصلی Job Apply:** LinkedIn یکی از منابع اصلی آگهی شغلی.
- **HITL یکپارچه:** AIHawkHITL برای login و تأیید نهایی.

#### کجا باید استفاده شود؟
| بخش | فایل | کار دقیق |
|-----|------|----------|
| **Job Apply Plugin** | `src/aria/plugins/job_apply/service.py` | در `apply_to_job()` خط ۲۳۴: اگر job از LinkedIn باشد، `_apply_linkedin_aihawk()` صدا زده شود |
| **همان فایل** | `_apply_linkedin_aihawk()` خط ۲۴۱ | اجرای واقعی اپلای با AIHawk؛ ProfileAdapter برای تبدیل UserProfile به فرمت AIHawk |
| **همان فایل** | `_execute_aihawk_apply()` خط ۳۷۷ | فراخوانی AIHawk برای Easy Apply و فرم عمومی |
| **Extensions** | `vendor/aihawk/aria_extensions/` | ProfileAdapter، AIHawkHITL، AIHawkEventHooks |

#### وضعیت فعلی
✅ **در حال استفاده** — LinkedIn apply فعال است.

---

### ۳.۳ skyvern ⚠️ باید استفاده شود (فقط aria_extensions)

#### چرا مفید است؟
- **Form filling با Vision:** وقتی DOM-based fill شکست می‌خورد، Skyvern-style با VLM فرم را پر می‌کند.
- **۶۴٪ دقت روی WebBench:** Skyvern در form-filling state-of-the-art است.
- **مقاوم در برابر تغییر UI:** وابسته به XPath نیست.

#### کجا باید استفاده شود؟
| بخش | فایل | کار دقیق |
|-----|------|----------|
| **Form Filler** | `src/aria/adapters/browser/form_filler.py` | در `fill_form()` خط ۸۰–۸۵: وقتی `errors` وجود دارد و `_should_use_skyvern()` true باشد، `_fill_with_skyvern()` صدا زده شود |
| **همان فایل** | `_fill_with_skyvern()` خط ۲۲۵ | فراخوانی `get_skyvern_filler().fill_form()` با screenshot_ref و profile_data |
| **Extensions** | `vendor/skyvern/aria_extensions/form_filler.py` | SkyvernFormFiller با Eye+LLM — **فعلاً کد Skyvern اصلی import نمی‌شود** |

#### گزینه پیشنهادی
- **الف)** نگه‌داشتن aria_extensions و حذف بقیه vendor/skyvern (۲۰k+ خط).
- **ب)** استفاده از Skyvern Cloud API یا local SDK برای form filling واقعی در `vendor/skyvern/aria_extensions/form_filler.py` به‌جای پیاده‌سازی خودمان.

#### وضعیت فعلی
⚠️ **استفاده جزئی** — فقط aria_extensions؛ کد Skyvern استفاده نمی‌شود.

---

### ۳.۴ openadapt ⚠️ باید استفاده شود (با تکمیل recording)

#### چرا مفید است؟
- **Learn-by-demo:** ضبط mouse/keyboard و تبدیل به Skill.
- **openadapt-capture:** `CaptureSession` و `Recorder` برای mouse، keyboard، screenshots.
- **تبدیل به ARIA Skill:** OpenAdaptSkillConverter recording را به steps تبدیل می‌کند.

#### کجا باید استفاده شود؟
| بخش | فایل | کار دقیق |
|-----|------|----------|
| **Learning** | `src/aria/core/learning/skill_extractor.py` | در `extract_from_demonstration()` خط ۴۵۴: استفاده از RecordingBridge برای start/stop و OpenAdaptSkillConverter برای تبدیل |
| **Extensions** | `vendor/openadapt/aria_extensions/recording_bridge.py` | `_start_openadapt_capture()` و `_stop_openadapt_capture()` باید واقعاً `openadapt_capture` را صدا بزنند |
| **همان فایل** | خط ۱۲۴–۱۴۵ | جایگزینی placeholder با: `from openadapt_capture import CaptureSession, Recorder` و `recorder.start()` / `recorder.stop()` |

#### کد پیشنهادی برای wiring
```python
# در _start_openadapt_capture:
from openadapt_capture import CaptureSession, Recorder
self._capture_session = CaptureSession(name=f"aria_{recording_id}")
self._recorder = Recorder(self._capture_session)
self._recorder.start()
# در _stop_openadapt_capture:
self._recorder.stop()
actions = self._capture_session.get_actions()
# stream به record_action()
```

#### وضعیت فعلی
⚠️ **ناقص** — recording placeholder است؛ OpenAdapt واقعی صدا زده نمی‌شود.

---

### ۳.۵ crawl4ai ✅ باید استفاده شود (از pip، نه vendor)

#### چرا مفید است؟
- **Web crawling ساختاریافته:** AsyncWebCrawler با BrowserConfig برای استخراج محتوا.
- **Job extraction:** استخراج job از URL با markdown و CrawlerRunConfig.
- **ML adapter:** استخراج اطلاعات از صفحات وب برای matching.

#### کجا باید استفاده شود؟
| بخش | فایل | کار دقیق |
|-----|------|----------|
| **Job Extractor** | `src/aria/plugins/job_apply/extractor.py` | در `_crawl_with_crawl4ai()` خط ۶۷: `AsyncWebCrawler` و `CrawlerRunConfig` برای crawl URL و برگرداندن markdown |
| **ML Adapter** | `src/aria/adapters/ml/adapter.py` | در `ML_EXTRACT_JOB_INFO`: `AsyncWebCrawler` برای استخراج محتوای صفحه |

#### چرا vendor نباید استفاده شود؟
کد با `from crawl4ai import` از **pip** استفاده می‌کند. کلون در vendor **تکراری** است. **حذف vendor/crawl4ai** و ادامه با `pip install crawl4ai`.

---

### ۳.۶ rpaframework ✅ باید استفاده شود (در desktop adapter)

#### چرا مفید است؟
- **Office automation:** `RPA.Word.Application` برای باز کردن، ویرایش، ذخیره Word.
- **Excel:** `RPA.Excel.Files` برای خواندن/نوشتن Excel.
- **Windows-only:** برای سناریوهای Job Apply که رزومه Word/PDF تولید می‌کنند.

#### کجا باید استفاده شود؟
| بخش | فایل | کار دقیق |
|-----|------|----------|
| **Desktop Adapter** | `src/aria/adapters/desktop/adapter.py` | افزودن capabilityهای جدید: `desktop.word.open`، `desktop.word.write_text`، `desktop.word.save_as`، `desktop.excel.read` |
| **همان فایل** | متد جدید `_execute_office_capability()` | استفاده از `from RPA.Word.Application import Application` و `app.open_file()`, `app.write_text()`, `app.save_document_as()` |
| **Job Apply** | `src/aria/plugins/job_apply/service.py` | در `generate_cover_letter()` یا export: استفاده از RPA برای نوشتن رزومه در Word |

#### چرا vendor نباید استفاده شود؟
rpaframework از **pip** نصب می‌شود. کلون در vendor **اضافه** است. **حذف vendor/rpaframework**.

---

### ۳.۷ pywinauto ✅ باید استفاده شود (از pip، نه vendor)

#### چرا مفید است؟
- **Windows UI Automation:** `Application(backend="uia")` برای کنترل پنجره‌ها.
- **desktop.ui.\*:** DESKTOP_UI_FIND، DESKTOP_UI_CLICK، DESKTOP_UI_TYPE، DESKTOP_UI_TREE.
- **UIRef resolver:** برای resolve کردن عناصر Windows در `uiref_resolver.py`.

#### کجا باید استفاده شود؟
| بخش | فایل | کار دقیق |
|-----|------|----------|
| **Desktop Adapter** | `src/aria/adapters/desktop/adapter.py` | در `_execute_pywinauto_capability()` خط ۲۵۳: `Application`, `Desktop`, `ElementNotFoundError` برای window find/focus و UI element click/type |
| **UIRef Resolver** | `src/aria/core/hand/windows/uiref_resolver.py` | در `_init_pywinauto()`: `from pywinauto import Desktop` برای resolve کردن UIRef روی دسکتاپ |
| **Desktop Plugin** | `src/aria/plugins/desktop/plugin.py` | بررسی نصب pywinauto برای window management |

#### چرا vendor نباید استفاده شود؟
کد از **pip** استفاده می‌کند. **حذف vendor/pywinauto**.

---

### ۳.۸ agentql ✅ باید استفاده شود (نیاز به wiring)

#### چرا مفید است؟
- **Natural language element query:** `query_elements()` و `get_by_prompt()` برای یافتن عناصر با زبان طبیعی.
- **Self-healing:** کوئری‌ها با تغییر UI سازگار می‌شوند.
- **جایگزین selector شکننده:** وقتی CSS/XPath شکست می‌خورد، AgentQL با LLM عنصر را پیدا می‌کند.

#### کجا باید استفاده شود؟
| بخش | فایل | کار دقیق |
|-----|------|----------|
| **Browser Adapter** | `src/aria/adapters/browser/adapter.py` | در `_click()`, `_fill()`, `_select()`: قبل از Playwright، اگر selector شکست خورد، `agentql.query_elements("دکمه submit")` یا `get_by_prompt()` امتحان شود |
| **UIRef Resolver** | `src/aria/core/hand/uiref_resolver.py` | در `resolve_web()`: اگر locatorهای UIRef شکست خوردند، AgentQL به عنوان fallback برای یافتن عنصر با semantic_label |
| **Backend chain** | `src/aria/core/hand/hand.py` | در resolver backend: اگر `agentql` READY باشد، به عنوان گزینه قبل از browser-use در chain قرار گیرد |

#### کد پیشنهادی
```python
# در _click() وقتی locator شکست خورد:
from agentql import get_by_prompt
element = await get_by_prompt(page, parameters.get("hint", "clickable element"))
if element:
    await element.click()
```

---

### ۳.۹ notte ⚠️ باید ارزیابی شود (API/Licensing)

#### چرا می‌تواند مفید باشد؟
- **Browser Agents:** AI agents با planning، vision، و LLM برای taskهای چندمرحله‌ای.
- **Infrastructure:** headless/headfull، live view، stealth، captcha autosolving.
- **Python SDK:** از PyPI قابل نصب است.

#### کجا می‌تواند استفاده شود؟
| بخش | فایل | کار دقیق |
|-----|------|----------|
| **Browser Adapter** | `src/aria/adapters/browser/adapter.py` | به عنوان backend جایگزین یا fallback بعد از browser-use؛ وقتی `NOTTE_API_KEY` تنظیم باشد |
| **همان فایل** | در `_execute_capability()` | اگر Playwright و browser-use شکست خوردند، notte_sdk برای اجرای task با natural language |

#### چرا فعلاً نباید استفاده شود؟
- **Licensing:** نیاز به بررسی شرایط Notte (رایگان/تجاری).
- **وابستگی خارجی:** سرویس ابری Notte؛ برای self-hosted ممکن است محدودیت داشته باشد.
- **اولویت پایین:** browser-use و Playwright فعلاً کافی هستند.

---

### ۳.۱۰ mcp-playwright ✅ باید استفاده شود (برای MCP integration)

#### چرا مفید است؟
- **MCP + Playwright:** Model Context Protocol برای اتصال LLM به browser.
- **Cursor/IDE integration:** وقتی ARIA_MCP_ENDPOINT به cursor-mcp-server اشاره کند، mcp-playwright می‌تواند browser را کنترل کند.
- **جایگزین stdio:** به‌جای tools/cursor-mcp-server.js می‌توان از vendor/mcp-playwright/dist/index.js استفاده کرد.

#### کجا باید استفاده شود؟
| بخش | فایل | کار دقیق |
|-----|------|----------|
| **MCP Endpoint** | `src/aria/core/mcp/endpoint.py` | در `_resolve_stdio_command()`: اگر endpoint `cursor-mcp-server` باشد و فایل وجود نداشت، fallback به `vendor/mcp-playwright/dist/index.js` |
| **همان فایل** | خط ۲۰۲–۲۱۵ | اطمینان از اینکه `vendor_script = project_root / "vendor" / "mcp-playwright" / "dist" / "index.js"` به‌درستی resolve شود و در command قرار گیرد |
| **Config** | `config/mcp.yaml` یا env | `ARIA_MCP_CMD=node` و `ARIA_MCP_ARGS=vendor/mcp-playwright/dist/index.js` |

#### وضعیت فعلی
⚠️ **ارجاع شده** — فقط در hint خطا؛ باید به‌طور پیش‌فرض در resolve قرار گیرد.

---

### ۳.۱۱ playwright-mcp ❌ نباید استفاده شود (overlap)

#### چرا نباید استفاده شود؟
- **Overlap با mcp-playwright:** هر دو MCP server برای Playwright هستند.
- **یک منبع کافی است:** mcp-playwright در endpoint.py ارجاع شده؛ playwright-mcp احتمالاً duplicate است.
- **اقدام:** حذف یکی از آن‌ها یا ادغام؛ **حذف vendor/playwright-mcp** اگر محتوای یکسان باشد.

---

### ۳.۱۲ WinAppDriver ✅ باید استفاده شود (برای desktop.ui.\* قوی‌تر)

#### چرا مفید است؟
- **Microsoft UI Automation:** WinAppDriver با WebDriver protocol برای کنترل اپلیکیشن‌های Windows.
- **دقت بالاتر از pyautogui:** برای عناصر UI با accessibility tree.
- **desktop.ui.\*:** وقتی pywinauto کافی نباشد، WinAppDriver می‌تواند fallback باشد.

#### کجا باید استفاده شود؟
| بخش | فایل | کار دقیق |
|-----|------|----------|
| **Desktop Adapter** | `src/aria/adapters/desktop/adapter.py` | در `_execute_pywinauto_capability()`: اگر `WINAPPDRIVER_URL` تنظیم و reachable باشد، برای DESKTOP_UI_FIND/CLICK/TYPE از Selenium + WinAppDriver استفاده شود |
| **همان فایل** | متد جدید `_execute_winappdriver_capability()` | `from selenium import webdriver` با `webdriver.Remote(command_executor=WINAPPDRIVER_URL, desired_capabilities={"app": "..."})` |
| **Config** | `config/hand.yaml` یا env | `WINAPPDRIVER_URL=http://127.0.0.1:4723` |

#### پیش‌نیاز
WinAppDriver باید به‌صورت جداگانه نصب و اجرا شود: `WinAppDriver.exe` روی پورت ۴۷۲۳.

---

### ۳.۱۳ Windows-MCP ⚠️ باید ارزیابی شود

#### چرا می‌تواند مفید باشد؟
- **MCP برای Windows:** احتمالاً MCP server برای کنترل دسکتاپ Windows.
- **یکپارچه با Cursor:** مثل mcp-playwright برای web.

#### کجا می‌تواند استفاده شود؟
| بخش | فایل | کار دقیق |
|-----|------|----------|
| **Desktop Adapter** | `src/aria/adapters/desktop/adapter.py` | به عنوان backend وقتی MCP transport فعال باشد؛ برای click/type/hotkey/move/screenshot از طریق MCP |

#### چرا فعلاً نباید استفاده شود؟
- **مستندات ناقص:** محتوای vendor/Windows-MCP نامشخص است.
- **اولویت:** pywinauto و WinAppDriver اولویت دارند.

---

### ۳.۱۴ promptfoo ✅ باید استفاده شود (در CI، نه runtime)

#### چرا مفید است؟
- **LLM evaluation:** ارزیابی promptها و مدل‌ها با `promptfoo eval`.
- **CI/CD:** GitHub Actions، quality gates، regression detection.
- **Red-teaming:** `promptfoo redteam run` برای امنیت.

#### کجا باید استفاده شود؟
| بخش | فایل/مسیر | کار دقیق |
|-----|------------|----------|
| **CI** | `.github/workflows/eval.yml` یا `scripts/ci/run_evals.sh` | اجرای `npx promptfoo@latest eval -c promptfooconfig.yaml` قبل از merge |
| **API Evals** | `src/aria/api/routes/evals.py` | اگر endpoint `POST /api/evals/run` وجود دارد، subprocess برای `promptfoo eval` با config مشخص |
| **Config** | `promptfooconfig.yaml` در root | تعریف promptها، providers، و test cases برای Brain/Planner |

#### چرا در runtime backend استفاده نمی‌شود؟
promptfoo ابزار **eval و CI** است، نه runtime. در **GitHub Actions** یا **pre-commit** اجرا می‌شود.

---

### ۳.۱۵ open-operator-evals ⚠️ باید استفاده شود (در CI/benchmark)

#### چرا مفید است؟
- **Benchmark برای agents:** ارزیابی agentهای automation.
- **pattern_adopted:** الگوها برای بهبود Planner و Hand.

#### کجا باید استفاده شود؟
| بخش | فایل | کار دقیق |
|-----|------|----------|
| **CI** | `scripts/ci/run_benchmark.py` | استفاده از سناریوهای open-operator-evals برای regression testing |
| **Learning** | `src/aria/core/learning/` | الگوبرداری از metricها و assertionها |

#### چرا در runtime استفاده نمی‌شود؟
ابزار **benchmark و CI** است. **pattern_adopted** یعنی فقط الگو، نه import مستقیم.

---

### ۳.۱۶ python-sdk ❌ نباید استفاده شود (نامشخص)

#### چرا نباید استفاده شود؟
- **نامشخص:** python-sdk کدام سرویس است؟ احتمالاً Notte یا سرویس دیگر.
- **بدون ارجاع:** هیچ import یا config در کد وجود ندارد.
- **اقدام:** حذف یا انتقال به .research با mode pattern_adopted.

---

### ۳.۱۷ browser-use-web-ui ❌ نباید در production استفاده شود

#### چرا نباید استفاده شود؟
- **فقط dev diagnostics:** طبق phase-42، intentional در chain runtime mount نشده.
- **deferred_with_reason:** ابزار debug برای توسعه‌دهندگان، نه کاربر نهایی.
- **اقدام:** نگه‌داری برای dev؛ حذف از production build یا جدا کردن در optional dev dependencies.

---

### ۳.۱۸ UI-TARS ❌ نباید در runtime استفاده شود (فقط مرجع)

#### چرا نباید استفاده شود؟
- **مرجع معماری:** برای task decomposition و System-2 reasoning در docs ذکر شده.
- **Python runtime نیست:** UI-TARS احتمالاً مدل/مقاله است، نه کتابخانه.
- **اقدام:** نگه‌داری در Docs؛ **حذف از vendor** و فقط لینک در references-and-tools.md.

---

### ۳.۱۹ UI-TARS-desktop ❌ نباید در runtime استفاده شود (فقط مرجع)

#### چرا نباید استفاده شود؟
- **مرجع MCP:** در servers/README به MCP browser اشاره شده.
- **TypeScript/Electron:** stack متفاوت از ARIA (Python).
- **اقدام:** **حذف از vendor**؛ در صورت نیاز فقط الگو از docs.

---

### ۳.۲۰ servers ✅ باید استفاده شود — مخزن رسمی MCP

#### چرا خیلی مفید است؟
- **مخزن رسمی MCP:** از [modelcontextprotocol.io](https://modelcontextprotocol.io) — مرجع اصلی Model Context Protocol.
- **Reference implementations:** سرورهای نمونه با SDK رسمی:
  - **Fetch** (`src/fetch`) — واکشی محتوای وب و تبدیل به markdown برای LLM
  - **Filesystem** (`src/filesystem`) — عملیات امن فایل با access control
  - **Git** (`src/git`) — خواندن، جستجو و دستکاری repository
  - **Memory** (`src/memory`) — حافظه پایدار مبتنی بر knowledge graph
  - **Sequential Thinking** (`src/sequentialthinking`) — حل مسئله با thought sequences
  - **Time** (`src/time`) — تبدیل timezone
  - **Everything** (`src/everything`) — سرور تست با prompts، resources، tools
- **فهرست غول‌پیکر MCP servers:** README با ۱۶۰۰+ خط — index صدها سرور community شامل:
  - AgentQL، Browserbase، Playwright، browser-use MCP، UI-TARS Browser، Firecrawl، Puppeteer vision، و غیره.

#### کجا باید استفاده شود؟
| بخش | فایل/مسیر | کار دقیق |
|-----|------------|----------|
| **MCP Integration** | `src/aria/core/mcp/endpoint.py` | در `_discover_default_stdio_command()`: fallback به `vendor/servers/src/filesystem` یا `vendor/servers/src/fetch` وقتی cursor-mcp-server موجود نباشد |
| **Job Extraction** | `src/aria/plugins/job_apply/extractor.py` | استفاده از **Fetch** MCP برای واکشی محتوای وب به‌جای یا در کنار crawl4ai — `npx @modelcontextprotocol/server-fetch` |
| **Artifact Store** | `src/aria/core/learning/` | استفاده از **Filesystem** MCP برای دسترسی امن به artifactها (skills، policies، ui_refs) |
| **Memory** | `src/aria/core/memory/` | الگوبرداری از **Memory** MCP برای knowledge graph — مکمل Mem0 |
| **مرجع انتخاب** | `vendor/servers/README.md` | منبع برای پیدا کردن MCP servers مناسب (مثل AgentQL، Playwright، browser-use) |

#### کد پیشنهادی برای wiring
```python
# در endpoint.py - _discover_default_stdio_command():
vendor_servers = root / "vendor" / "servers"
# Fallback 1: Fetch برای web content
fetch_server = vendor_servers / "src" / "fetch" / "dist" / "index.js"
if fetch_server.exists():
    return MCPResolvedEndpoint(..., command=["node", str(fetch_server)], ...)
# Fallback 2: Filesystem برای file ops
fs_server = vendor_servers / "src" / "filesystem" / "dist" / "index.js"
...
```

#### یا از npm packages:
```bash
npx @modelcontextprotocol/server-fetch
npx @modelcontextprotocol/server-filesystem
```

#### وضعیت فعلی
❌ **استفاده نشده** — ولی **بسیار ارزشمند**. قبلاً اشتباه «نامشخص» قلمداد شده بود.

---

### ۳.۲۱ browser_use (با underscore) ❌ نباید استفاده شود

#### چرا نباید استفاده شود؟
- **Duplicate:** احتمالاً symlink یا کپی از browser-use.
- **اقدام:** **حذف** اگر duplicate تأیید شود.

---

## ۴. وضعیت .research

| جنبه | توضیح |
|------|-------|
| **وجود فولدر** | در workspace فعلی وجود ندارد یا خالی است |
| **گزارش phase-42** | ۴۲ repo در `.research` با mode `pattern_adopted` |
| **استفاده در کد** | `research_patterns.py` در phase-42 ذکر شده؛ فایل در `src/` یافت نشد |
| **نتیجه** | `.research` یا هنوز پر نشده یا در branch دیگری است. |

---

## ۵. توصیه‌ها و جمع‌بندی

### ۵.۱ پروژه‌های نگه‌دار (مهم‌تر)

| پروژه | دلیل | فایل/بخش اصلی |
|-------|------|----------------|
| **browser-use** | Fallback اصلی برای web automation؛ ADR-007 | `adapter.py` خطوط ۶۳۴–۶۵۳ |
| **aihawk** | LinkedIn Job Apply | `service.py` خطوط ۲۳۴–۳۷۷ |
| **skyvern** | فقط `aria_extensions/` — form fill با Vision | `form_filler.py` خطوط ۸۰–۸۵ |
| **openadapt** | فقط `aria_extensions/` — learn-by-demo | `skill_extractor.py` + `recording_bridge.py` |
| **crawl4ai** | از pip استفاده می‌شود — **vendor را حذف کنید** | `extractor.py`، `ml/adapter.py` |
| **servers** | مخزن رسمی MCP؛ Fetch/Filesystem/Memory؛ index سرورها | `endpoint.py`، `extractor.py`؛ README به‌عنوان مرجع |

### ۵.۲ پروژه‌های قابل حذف (کاهش حجم)

| پروژه | دلیل حذف |
|-------|----------|
| **crawl4ai** (vendor) | تکراری با pip |
| **pywinauto** (vendor) | تکراری با pip |
| **rpaframework** (vendor) | pip کافی است |
| **browser-use-web-ui** | deferred؛ فقط dev |
| **UI-TARS** | فقط مرجع |
| **UI-TARS-desktop** | فقط مرجع |
| **python-sdk** | نامشخص |
| **playwright-mcp** | overlap با mcp-playwright |
| **browser_use** (underscore) | duplicate |

**نکته:** `servers` **نباید حذف شود** — مخزن رسمی MCP؛ نگه‌دار و wiring شود.

### ۵.۳ پروژه‌های نیازمند wiring

| پروژه | فایل هدف | کار دقیق |
|-------|----------|----------|
| **agentql** | `adapter.py`، `uiref_resolver.py` | fallback قبل از browser-use در _click/_fill/_select |
| **notte** | `adapter.py` | ارزیابی API؛ fallback بعد از browser-use |
| **mcp-playwright** | `endpoint.py` | fallback در resolve برای cursor-mcp-server |
| **servers** | `endpoint.py`، `extractor.py` | Fetch/Filesystem MCP برای web + file ops؛ README به‌عنوان index سرورها |
| **WinAppDriver** | `desktop/adapter.py` | متد `_execute_winappdriver_capability()` برای desktop.ui.\* |
| **rpaframework** | `desktop/adapter.py` | متد `_execute_office_capability()` برای Word/Excel |
| **openadapt** | `recording_bridge.py` | جایگزینی placeholder با openadapt_capture |

### ۵.۴ جمع‌بندی نهایی

- **۴ پروژه** (browser-use، aihawk، skyvern، openadapt) به‌طور واقعی در runtime یا learning استفاده می‌شوند.
- **۲ پروژه** (crawl4ai، pywinauto) از pip استفاده می‌کنند و vendor کلون آن‌ها تکراری است.
- **۱۵ پروژه** در runtime استفاده نمی‌شوند و می‌توانند حذف، کوچک‌سازی یا به حالت pattern_adopted منتقل شوند.
- **Skyvern** و **OpenAdapt** فقط از `aria_extensions` استفاده می‌کنند؛ کد اصلی آن‌ها در ARIA import نمی‌شود.
- **OpenAdapt** recording هنوز placeholder است و اتصال واقعی به OpenAdapt ندارد.

### ۵.۵ جدول خلاصه: چرا مفید / چرا نباید

| پروژه | باید استفاده شود؟ | دلیل مفید بودن | دلیل عدم استفاده |
|-------|-------------------|----------------|-------------------|
| browser-use | ✅ بله | Fallback LLM-based برای web؛ ADR-007 | — |
| aihawk | ✅ بله | LinkedIn Easy Apply؛ هدف اصلی Job Apply | — |
| skyvern | ⚠️ فقط aria_ext | Form fill با Vision؛ ۶۴٪ WebBench | کد اصلی Skyvern import نمی‌شود |
| openadapt | ⚠️ با تکمیل | Learn-by-demo؛ recording → Skill | recording placeholder است |
| crawl4ai | ✅ از pip | Job extraction؛ web crawling | vendor تکراری |
| rpaframework | ✅ در desktop | Office (Word/Excel) automation | wiring نشده |
| pywinauto | ✅ از pip | Windows UI؛ desktop.ui.\* | vendor تکراری |
| agentql | ✅ با wiring | Natural language element query؛ self-healing | wiring نشده |
| notte | ⚠️ ارزیابی | Browser agents؛ infrastructure | API/licensing نامشخص |
| mcp-playwright | ✅ با wiring | MCP + Playwright برای Cursor | فقط در hint خطا |
| playwright-mcp | ❌ خیر | — | overlap با mcp-playwright |
| WinAppDriver | ✅ با wiring | Windows UI؛ desktop.ui.\* قوی‌تر | wiring نشده |
| Windows-MCP | ⚠️ ارزیابی | MCP برای Windows | مستندات ناقص |
| promptfoo | ✅ در CI | LLM eval؛ quality gates | runtime نیست |
| open-operator-evals | ✅ در CI | Benchmark agents | pattern_adopted |
| python-sdk | ❌ خیر | — | نامشخص |
| browser-use-web-ui | ❌ در runtime | — | فقط dev؛ deferred |
| UI-TARS | ❌ خیر | — | فقط مرجع |
| UI-TARS-desktop | ❌ خیر | — | فقط مرجع |
| servers | ✅ بله | مخزن رسمی MCP؛ Fetch/Filesystem/Memory؛ index صدها سرور | wiring نشده؛ قبلاً اشتباه «نامشخص» قلمداد شده |
| browser_use | ❌ خیر | — | duplicate |

---

**پایان گزارش**
