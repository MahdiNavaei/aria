# گزارش فاز ۳۷: Adaptive Routing + Continual QLoRA Loop

> تاریخ: 2026-02-09  
> وضعیت: تکمیل شده

---

## ✅ کارهای انجام‌شده

### 1) تحقیق جامع و تصمیم معماری
- تحقیق روی papers + docs + پروژه‌های متن‌باز انجام شد.
- تصمیم نهایی: ترکیب `online adaptive routing` + `offline continual QLoRA`.
- دلیل: رسیدن همزمان به سرعت بالا و کیفیت پایدار با ریسک کمتر نسبت به online fine-tune دائمی.

### 2) پیاده‌سازی Adaptive Selector در هسته LLM
- فایل جدید:
  - `src/aria/core/llm/adaptive_selector.py`
- قابلیت‌ها:
  - انتخاب کاندید مدل با امتیازدهی UCB-style
  - لحاظ success/latency/quality
  - exploration کنترل‌شده
  - persist state روی دیسک

### 3) اتصال selector به Router
- فایل:
  - `src/aria/core/llm/router.py`
- تغییرات:
  - router اکنون candidate list می‌سازد (primary + fallbacks)
  - انتخاب نهایی مدل از طریق adaptive selector انجام می‌شود
  - متد `observe_outcome(...)` اضافه شد تا مسیرهای اجرا بتوانند feedback ثبت کنند

### 4) اعمال واقعی تصمیم router در مسیر اجرا
- فایل‌ها:
  - `src/aria/core/brain/nodes/planner.py`
  - `src/aria/core/brain/nodes/reasoner.py`
- تغییرات:
  - علاوه بر role، مقدار `selected_model` و `fallback_models` به `llm.generate(...)` پاس می‌شود
  - latency اندازه‌گیری شده و outcome موفق/ناموفق در router ثبت می‌شود

### 5) اضافه‌کردن config رسمی برای adaptive routing
- فایل‌ها:
  - `src/aria/config/llm.py`
  - `config/llm.yaml`
- پارامترهای جدید:
  - `enabled`
  - `state_path`
  - `min_samples`
  - `exploration_rate`
  - `latency_budget_ms` (global + task-specific)

### 6) ابزار bootstrap از benchmark
- فایل جدید:
  - `scripts/llm/apply_benchmark_feedback.py`
- کاربرد:
  - ingest خروجی benchmark (`reports/llm-benchmark.json`)
  - تبدیل نتایج به سیگنال outcome و تزریق در adaptive state

### 7) تست‌های واحد جدید
- فایل جدید:
  - `tests/unit/core/test_adaptive_selector.py`
- سناریوها:
  - ترجیح مدل با کیفیت بهتر در latency مشابه
  - persistence state و بارگذاری مجدد

---

## 🧪 اعتبارسنجی و نتایج

### تست‌های واحد
```bash
.venv\Scripts\python.exe -m pytest tests\unit\core\test_llm_router.py tests\unit\core\test_adaptive_selector.py tests\unit\test_ollama_client_fallback.py -q
```
- نتیجه: `8 passed`

### اجرای ابزار bootstrap
```bash
.venv\Scripts\python.exe scripts\llm\apply_benchmark_feedback.py --input reports\llm-benchmark.json --repeat 1
```
- نتیجه: state موفق تولید/به‌روز شد:
  - `data/llm/adaptive_router_state.json`

---

## 📌 خروجی فنی نهایی فاز

- routing پروژه از حالت static صرف خارج شد و adaptive شد.
- تصمیم model selection واقعاً در call path planner/reasoner اعمال می‌شود.
- یک حلقه عملی برای تبدیل benchmark به policy state ایجاد شد.
- زیرساخت آماده اتصال به حلقه QLoRA آفلاین دوره‌ای است.

---

## 🔄 Update (2026-02-09) - اتصال به Pipeline عملی QLoRA

- فاز بعدی به‌صورت اجرایی اضافه شد:
  - `Docs/Persian/phases/phase-38-continual-qlora-pipeline.md`
  - `Docs/Persian/phases/reports/phase-38-report.md`
- pipeline عملی `plan/eval/promote` در کد پیاده‌سازی شد:
  - `src/aria/core/models/qlora_pipeline.py`
  - `scripts/llm/manage_qlora_pipeline.py`
- نتیجه:
  - Adaptive routing فاز ۳۷ اکنون مسیر promotion کنترل‌شده QLoRA در فاز ۳۸ را دارد.

---

## 🔗 منابع R&D

- QLoRA: https://arxiv.org/abs/2305.14314
- LoRA: https://arxiv.org/abs/2106.09685
- Self-Route: https://arxiv.org/abs/2501.17192
- FrugalGPT: https://arxiv.org/abs/2305.05176
- vLLM LoRA docs: https://docs.vllm.ai/en/v0.15.0/features/lora/
- vLLM repo: https://github.com/vllm-project/vllm
- TRL: https://github.com/huggingface/trl
- PEFT: https://github.com/huggingface/peft
- Axolotl: https://github.com/axolotl-ai-cloud/axolotl
- LLaMA-Factory: https://github.com/hiyouga/LLaMA-Factory
- Unsloth: https://github.com/unslothai/unsloth
