# گزارش فاز ۳۸: Continual QLoRA Pipeline + Release Gate

> تاریخ: 2026-02-09  
> وضعیت: تکمیل شده

---

## ✅ کارهای انجام‌شده

### 1) پیاده‌سازی Pipeline QLoRA
- فایل جدید:
  - `src/aria/core/models/qlora_pipeline.py`
- قابلیت‌ها:
  - `create_run`
  - `build_training_command`
  - `mark_trained`
  - `evaluate`
  - `promote`

### 2) اتصال به Model Lifecycle موجود
- از کامپوننت‌های موجود پروژه استفاده شد:
  - `ModelRegistry`
  - `ModelDeployer`
  - `ModelSlot`
- promotion فقط بعد از gate پاس‌شده انجام می‌شود.

### 3) ابزار CLI برای عملیات روزمره
- فایل جدید:
  - `scripts/llm/manage_qlora_pipeline.py`
- subcommandها:
  - `create`
  - `build-train-cmd`
  - `mark-trained`
  - `evaluate`
  - `promote`
  - `list`

### 4) تنظیمات gate
- فایل جدید:
  - `config/qlora.yaml`
- thresholdهای پیش‌فرض:
  - `overall_min: 0.72`
  - `coding_min: 0.70`
  - `english_min: 0.75`
  - `persian_min: 0.75`

### 5) تست‌های واحد
- فایل جدید:
  - `tests/unit/core/test_qlora_pipeline.py`
- سناریوها:
  - promotion موفق برای run کدنویسی
  - بلوک promotion برای run ناموفق
  - چرخه failure/requeue
  - ترتیب priority در صف
  - پیشرفت chunk تا trained
  - pause مبتنی بر فشار runtime
  - یکتابودن `run_id` در enqueue سریع
  - صحت quoting در ویندوز برای path دارای فاصله
  - استفاده از Python فعال (`sys.executable`) در command ساخت‌شده

---

## 🧪 اعتبارسنجی

### تست‌های فاز
```bash
.venv\Scripts\python.exe -m pytest tests\unit\core\test_qlora_pipeline.py -q
```
- نتیجه: `9 passed`

### تست‌های تجمیعی مرتبط
```bash
.venv\Scripts\python.exe -m pytest tests\unit\core\test_llm_router.py tests\unit\core\test_adaptive_selector.py tests\unit\core\test_qlora_pipeline.py tests\unit\core\test_model_lifecycle.py -q
```
- نتیجه: `19 passed`

### Smoke واقعی CLI
```bash
.venv\Scripts\python.exe scripts\llm\manage_qlora_pipeline.py create --role coder --base-model aria-coder --adapter-name aria-coder-qlora --dataset data\llm\feedback\coder.jsonl
.venv\Scripts\python.exe scripts\llm\manage_qlora_pipeline.py list --json
```
- نتیجه: run جدید ساخته و در state ذخیره شد:
  - `data/qlora/runs.json`

---

## 📌 نتیجه نهایی

- pipeline QLoRA از حالت ایده به مسیر اجرایی تبدیل شد.
- release gate قبل از promotion enforce می‌شود.
- مدیریت lifecycle adapterها قابل trace و audit است.

---

## 🔄 Update (2026-02-09) - Background Orchestration

- برای اجرای user-invisible در runtime، فاز ۳۹ اضافه و اجرا شد:
  - `Docs/Persian/phases/phase-39-background-qlora-orchestrator.md`
  - `Docs/Persian/phases/reports/phase-39-report.md`
- خروجی:
  - worker پس‌زمینه idle-aware
  - policy مبتنی بر CPU/RAM/GPU/VRAM
  - auto-pause مبتنی بر process allow/deny list برای IDE/game سنگین
  - retry/backoff برای failure

---

## 🔎 Audit تکمیلی (2026-02-10)

### ✅ موارد مهم بررسی و harden شده

1. **Collision در `run_id` (Critical)**
- ایجاد چند run در فاصله کمتر از یک ثانیه می‌توانست overwrite ایجاد کند.
- رفع شد با تولید id یکتا (microsecond + fallback امن).

2. **پایداری command train روی ویندوز (High)**
- مسیرهای دارای space در command string ممکن بود شکننده شوند.
- رفع شد با تولید command سازگار ویندوز و افزودن تست اختصاصی.

3. **اجرای امن‌تر training در worker (High)**
- مسیر phase-38 اکنون با argv امن و `shell=False` در worker phase-39 اجرا می‌شود.
- خروجی `build_training_command` همچنان برای reproducibility/audit در دسترس است.

### 🧪 اعتبارسنجی نهایی audit

```bash
.venv\Scripts\python.exe -m pytest tests\unit\core\test_qlora_pipeline.py -q
```
- نتیجه: `9 passed`

```bash
.venv\Scripts\python.exe -m pytest tests\unit\core\test_llm_router.py tests\unit\core\test_adaptive_selector.py tests\unit\core\test_qlora_pipeline.py tests\unit\core\test_model_lifecycle.py -q
```
- نتیجه: `19 passed`

```bash
.venv\Scripts\python.exe scripts\llm\manage_qlora_pipeline.py create --role coder --base-model aria-coder --adapter-name aria-coder-qlora-audit --dataset data\llm\feedback\coder.jsonl
.venv\Scripts\python.exe scripts\llm\manage_qlora_pipeline.py list --json
```
- نتیجه: smoke CLI موفق؛ run ساخته و در state دیده شد (در audit، فایل state به snapshot قبلی restore شد).
