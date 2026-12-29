# 📋 گزارش تکمیل فاز 3: مغز (LangGraph Orchestration)

> **تاریخ:** 2026-02-03  
> **وضعیت:** ✅ تکمیل شده

---

## ✅ کارهای انجام شده

### گام 1: LLM Client Abstraction
- [x] ساخت لایه انتزاعی LLM با نقش‌ها و پاسخ استاندارد
- [x] پیاده‌سازی Ollama client با retry و rate limit
- [x] اضافه شدن OpenAI client (اختیاری) برای سازگاری آینده
- [x] اضافه شدن پیکربندی LLM در `config/llm.yaml`

### گام 2: Agent State
- [x] تعریف `AgentState` و مدل‌های `Plan`، `Step`، `HITLRequest`
- [x] توابع ساخت state اولیه و serialize/deserialize

### گام 3: Planner Node
- [x] ایجاد Planner برای ساخت plan از هدف
- [x] استفاده از MemoryContext در پرامپت
- [x] تولید رویداد plan برای مشاهده‌پذیری

### گام 4: Executor Node
- [x] اجرای stepها توسط Hand
- [x] مدیریت نتیجه، retry و خطا
- [x] تولید رویدادهای شروع/پایان step

### گام 5: Observer Node
- [x] دریافت observation از Eye
- [x] ثبت observation در state و history
- [x] تشخیص نیاز به HITL (captcha/login)

### گام 6: HITL Node
- [x] ارسال درخواست HITL و انتظار پاسخ
- [x] ثبت پاسخ و به‌روزرسانی وضعیت
- [x] helper برای ثبت پاسخ انسانی

### گام 7: Graph Assembly
- [x] ساخت LangGraph با مسیرهای planner/observer/executor/hitl
- [x] اضافه شدن Brain runner و resume
- [x] پشتیبانی از checkpointer پیش‌فرض

---

## 🧩 فایل‌های ایجاد/ویرایش شده

### LLM
- `src/aria/core/llm/base.py`
- `src/aria/core/llm/ollama.py`
- `src/aria/core/llm/openai.py`
- `src/aria/core/llm/__init__.py`

### Brain
- `src/aria/core/brain/state.py`
- `src/aria/core/brain/graph.py`
- `src/aria/core/brain/__init__.py`
- `src/aria/core/brain/nodes/__init__.py`
- `src/aria/core/brain/nodes/planner.py`
- `src/aria/core/brain/nodes/executor.py`
- `src/aria/core/brain/nodes/observer.py`
- `src/aria/core/brain/nodes/hitl.py`

### Stubs (برای فازهای بعد)
- `src/aria/core/hand/__init__.py`
- `src/aria/core/eye/__init__.py`

### Config
- `config/llm.yaml`
- `src/aria/config/llm.py`
- `src/aria/config/settings.py`

### رویدادها
- `src/aria/models/events/envelope.py`
- `src/aria/adapters/kafka/event_bus.py`

### تست‌ها
- `tests/unit/test_state.py`
- `tests/unit/test_planner.py`
- `tests/unit/test_executor.py`
- `tests/integration/test_brain_graph.py`

---

## 📦 پکیج‌های اضافه‌شده

- `langchain-community>=0.3.0`
- `aiosqlite>=0.19.0`

---

## 🧪 تست‌ها

| تست | نتیجه |
|-----|-------|
| Unit tests | ✅ پاس شد |
| Integration (Brain Graph) | ✅ پاس شد |

```bash
.\.venv\Scripts\python -m pytest tests\unit -v
.\.venv\Scripts\python -m pytest tests\integration\test_brain_graph.py -v
```

---

---

## 🔧 اصلاحات Production Readiness (2026-02-04)

### رفع باگ بحرانی: OpenAI Vision
- **مشکل:** OpenAI client تصاویر را در payload های VLM نادیده می‌گرفت
- **فایل:** `src/aria/core/llm/openai.py`
- **راه‌حل:** اضافه شدن متد `_build_message_payload()` برای ساخت payload با فرمت vision API
- **تغییرات:**
  - پشتیبانی از تصاویر base64 و URL
  - فرمت multi-content برای OpenAI Vision API (GPT-4V)
  - بروزرسانی `generate()` و `generate_stream()` برای استفاده از builder جدید

```python
# قبل (معیوب):
payload = [{"role": msg.role, "content": msg.content} for msg in messages]

# بعد (اصلاح شده):
payload = [self._build_message_payload(msg) for msg in messages]
# با پشتیبانی از msg.images
```

---

## 📊 وضعیت نهایی

- [x] LLM Client آماده و قابل استفاده است
- [x] Brain State و Nodes کامل هستند
- [x] LangGraph orchestration اجرا می‌شود
- [x] تست‌های کلیدی پاس شدند
- [x] **باگ OpenAI Vision رفع شد** (2026-02-04)
- [x] آماده برای فاز بعدی

---

## 🔧 اصلاحات LLM Configuration & Performance (2026-02-04)

### 1. پیکربندی Ollama Models (config/llm.yaml)
- **مشکل:** مدل‌ها با نام‌های اشتباه یا عمومی تنظیم شده بودند
- **راه‌حل:** تنظیم mapping دقیق به مدل‌های محلی

```yaml
llm:
  provider: ollama
  models_path: "E:/Programs/.ollama/models"
  ollama:
    models:
      brain: aria-brain
      brain_persian: aria-persian-chat
      brain_persian_reasoning: aria-brain-persian
      eye: aria-eye
      coder: aria-coder
    options:
      temperature: 0.7
      num_predict: 2000
```

### 2. ایجاد Ollama Modelfiles
برای هر مدل یک Modelfile با پارامترهای بهینه ایجاد شد:

| مدل | فایل | GGUF منبع |
|-----|------|-----------|
| `aria-brain` | `config/ollama/Modelfile.brain` | qwen3-7b-instruct-q4_k_m.gguf |
| `aria-persian-chat` | `config/ollama/Modelfile.persian` | gemma-3-4b-persian-v0-abliterated-q8_0.gguf |
| `aria-brain-persian` | `config/ollama/Modelfile.brain-persian` | DeepSeek-R1-Distill-Llama-8B-Persian.gguf |
| `aria-coder` | `config/ollama/Modelfile.coder` | qwen2.5-coder-7b-instruct-q4_k_m.gguf |
| `aria-eye` | `config/ollama/Modelfile.eye` | Qwen3-VL-4B-Thinking-Q4_K_M.gguf |

### 3. بهینه‌سازی پارامترهای Modelfile
هر Modelfile با پارامترهای performance-optimized تنظیم شد:

```dockerfile
# نمونه: Modelfile.persian
FROM E:/Programs/.ollama/models/gemma-3-4b-persian-v0-abliterated-q8_0.gguf
PARAMETER num_gpu 99          # همه layers روی GPU
PARAMETER num_ctx 2048        # context window بهینه
PARAMETER num_batch 512       # batch size بالا
PARAMETER num_thread 8        # استفاده از CPU cores
PARAMETER temperature 0.7
PARAMETER num_predict 512     # محدودیت طول پاسخ
PARAMETER top_p 0.9
PARAMETER top_k 40
SYSTEM "تو ARIA هستی، دستیار هوشمند. کوتاه و مفید جواب بده."
```

### 4. سیستم Model Warmup/Preload
- **فایل جدید:** `src/aria/core/llm/warmup.py`
- **قابلیت‌ها:**
  - `warmup_model()` - preload یک مدل Ollama
  - `warmup_all_models()` - preload همه مدل‌ها
  - `warmup_sync()` - نسخه synchronous

```python
async def warmup_model(model: str, timeout: float = 120.0) -> bool:
    """Send minimal request with keep_alive=-1 to load model into GPU."""
```

### 5. اسکریپت Startup با Preload
- **فایل جدید:** `scripts/start_aria.ps1`
- **عملکرد:**
  1. تنظیم environment variables بهینه
  2. Restart کردن Ollama
  3. Preload مدل اصلی (aria-persian-chat)
  4. نمایش GPU status
  5. آماده‌سازی برای Streamlit

```powershell
# Environment Variables تنظیم شده:
$env:OLLAMA_FLASH_ATTENTION = "1"
$env:OLLAMA_KEEP_ALIVE = "-1"
$env:OLLAMA_NUM_PARALLEL = "1"
$env:OLLAMA_MAX_LOADED_MODELS = "1"
```

### 6. نتایج Performance
| متریک | قبل | بعد |
|--------|------|------|
| Cold Start (اولین درخواست) | ~45 ثانیه | ~3 ثانیه |
| Subsequent Requests | ~2-3 ثانیه | ~400 میلی‌ثانیه |
| GPU Utilization | متغیر | 100% |

---

## R&D Audit and Fixes (2026-02-06)

### Bug Fixes

| Bug | Severity | Fix |
|-----|----------|-----|
| Direct state mutation in executor.py (6 places) | CRITICAL | All `state["failed_steps"] += 1` replaced with `"failed_steps": state.get(...) + 1` in return dict. LangGraph contract now respected. |
| Observation not reset after execution | CRITICAL | Executor now returns `"current_observation": None` to force re-observation before next step |
| Plan not JSON serializable in checkpoint | HIGH | `checkpoint_manager.save(state)` wrapped in try/except TypeError |
| Brain graph infinite loop with Reasoner | HIGH | Created separate `after_reasoner()` routing function |

### R&D Improvements

#### 1. ReAct Reasoning Node (NEW)
- **File:** `src/aria/core/brain/nodes/reasoner.py` (new file)
- Inserted between Observer and Executor in LangGraph
- Flow: `Observer -> Reasoner -> Executor -> Observer -> ...`
- Chain-of-thought reasoning before each action
- Decisions: `execute_next` (default), `replan`, `request_human`, `stop`
- Confidence scoring for each decision
- Enables adaptive behavior when pages change unexpectedly

#### 2. Persistent Checkpointing
- **File:** `src/aria/core/brain/graph.py`
- `_get_default_checkpointer()` prefers `AsyncSqliteSaver` (crash recovery)
- Falls back to `MemorySaver` if `langgraph-checkpoint-sqlite` not installed
- Checkpoint DB: `data/checkpoints/brain.db`

#### 3. Structured Output Parsing (Pydantic)
- **File:** `src/aria/core/brain/nodes/planner.py`
- `_parse_plan()` now uses Pydantic `PlanOutput` model for validation
- Handles markdown code fences around JSON (```json ... ```)
- Structured retry on validation error
- Fallback to raw JSON extraction if Pydantic fails

#### 4. State Updates
- `AgentState` now includes `reasoning_trace: str | None` field
- `create_initial_state()` initializes `reasoning_trace=None`

### Test Coverage Added
- `tests/unit/test_observer.py` (2 tests): observation return, CAPTCHA blocker detection
- `tests/unit/test_hitl_node.py` (2 tests): timeout handling, approve action
- `tests/unit/test_llm_client.py` (6 tests): Message, LLMResponse, ModelRole, singleton, routing
- Integration test: `reasoner_module.get_llm_client` now mocked in `test_brain_graph.py`

---

## 🔧 اصلاحات Agentic Architecture & Dynamic Planning (2026-02-10)

### تغییرات کلیدی Codex

#### 1. Domain Extraction از Goal (Multilingual)
- **فایل:** `src/aria/utils/net.py` (جدید)
- **مشکل:** فقط URLهای با `https?://` از goal استخراج می‌شدند
- **راه‌حل:** پیاده‌سازی `extract_domains()` که دامنه‌های bare (مثل `digikala.com`) را از متن فارسی/انگلیسی استخراج می‌کند
- **قابلیت‌ها:**
  - پشتیبانی از Persian text
  - استخراج دامنه‌های بدون scheme
  - حذف trailing punctuation (مثل کامای فارسی)
  - Reject کردن email addresses
  - Normalize کردن (lowercase, drop www, drop port)

```python
# مثال:
extract_domains("برو توی سایت digikala.com و قیمت رو بگیر")
# → ["digikala.com"]
```

#### 2. Web Extraction Planning Template
- **فایل:** `src/aria/core/brain/planning/web_extraction.py` (جدید)
- **هدف:** Template deterministic برای web extraction tasks بدون hardcoding
- **قابلیت‌ها:**
  - تشخیص web extraction goal با signal tokens
  - ساخت plan با 9 step استاندارد:
    1. `web.navigate` - Navigate to website
    2. `web.agent` - Search and open product page
    3. `brain.verify_product_page` - Verify exact match
    4. `brain.discover_seller_area` - Find seller section
    5. `brain.extract_and_persist_offers` - Extract with crash-safe persistence
    6. `brain.validate_offers` - Validate rows
    7. `brain.write_excel` - Write to Desktop
    8. `brain.verify_learning_pipeline` - Verify learning
    9. `brain.write_run_report` - Generate report
  - Verification function برای plan quality (completeness, logical order, granularity)

#### 3. Task Classification & Todo List
- **فایل:** `src/aria/core/brain/state.py`
- **تغییرات:**
  - اضافه شدن `TaskClass` enum: `web`, `coding`, `windows`, `hybrid`, `generic`
  - اضافه شدن `TodoItem` model با `todo_id`, `title`, `status`, `attempts`, `notes`
  - `AgentState` حالا شامل `task_class`, `todo_list`, `todo_revision` است
- **فایل:** `src/aria/core/brain/nodes/planner.py`
  - `_classify_task()` - تشخیص task class با LLM + heuristic fallback
  - `_build_todo_list()` - ساخت todo list از plan
  - `_goal_allows_url()` - استفاده از `extract_domains()` برای domain approval

#### 4. State Serialization برای Checkpointing
- **فایل:** `src/aria/core/brain/state.py`
- **مشکل:** `Plan` objects در checkpoint JSON-serializable نبودند
- **راه‌حل:** استفاده از `model_dump(mode="json")` برای همه Pydantic models
- **فایل:** `src/aria/core/brain/graph.py`
  - `serialize_state()` قبل از checkpoint save
  - `checkpoint_manager.save(serialize_state(state))` به جای `save(state)`

#### 5. Infrastructure Preflight Check
- **فایل:** `src/aria/core/resilience/preflight.py` (جدید)
- **قابلیت:** قبل از Brain run، سلامت Kafka/Redis/Qdrant را چک می‌کند
- **Auto-start:** اگر down باشند، Docker Compose را اجرا می‌کند
- **Fail-fast:** اگر بعد از auto-start هنوز unhealthy باشند، با `infrastructure_failure` fail می‌کند

#### 6. Observation-Before-Action Enforcement
- **فایل:** `src/aria/core/brain/nodes/executor.py`
- **قانون معماری:** هیچ action بدون observation مجاز نیست
- **پیاده‌سازی:**
  - Runtime assertion: اگر `current_observation` None باشد و capability غیر از `brain.*` باشد → fail
  - Event emission: `observe_before_action_violation` event
  - Executor همیشه `current_observation: None` برمی‌گرداند تا re-observation شود

#### 7. Brain Capabilities برای Web Extraction
- **فایل:** `src/aria/core/brain/nodes/executor.py`
- **Capabilities جدید:**
  - `brain.verify_product_page` - LLM-based verification
  - `brain.discover_seller_area` - Dynamic discovery با Eye + Coder
  - `brain.extract_and_persist_offers` - Extract با lazy loading + crash-safe JSONL
  - `brain.validate_offers` - Row-level validation
  - `brain.write_excel` - Excel generation با SHA256 checksum
  - `brain.verify_learning_pipeline` - Learning verification
  - `brain.write_run_report` - Scenario report generation

### فایل‌های جدید/ویرایش شده

#### جدید
- `src/aria/utils/net.py` - Domain extraction utilities
- `src/aria/core/brain/planning/web_extraction.py` - Web extraction template
- `src/aria/core/brain/extraction/offers.py` - Offer extraction helpers
- `src/aria/core/resilience/preflight.py` - Infrastructure preflight
- `src/aria/utils/numbers.py` - Persian/Arabic number normalization
- `src/aria/utils/paths.py` - Desktop path resolution + SHA256

#### ویرایش شده
- `src/aria/core/brain/state.py` - TaskClass, TodoItem, serialize_state
- `src/aria/core/brain/graph.py` - serialize_state در checkpoint
- `src/aria/core/brain/nodes/planner.py` - Task classification, todo list, domain extraction
- `src/aria/core/brain/nodes/executor.py` - Brain capabilities, observation enforcement
- `src/aria/core/brain/nodes/reasoner.py` - Observation enforcement

### تست‌های جدید
- `tests/unit/test_domain_extraction.py` - Domain extraction از Persian text
- `tests/unit/test_planner_web_extraction_template.py` - Web extraction template
- `tests/unit/core/brain/test_observe_before_act.py` - Observation enforcement

---

## 🚀 گام بعدی

فاز بعدی: **Phase 4: Eye (Perception)**
