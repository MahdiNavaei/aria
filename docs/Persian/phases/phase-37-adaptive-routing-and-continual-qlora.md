---
title: "Phase 37: Adaptive Routing + Continual QLoRA Loop"
version: v1
date: "2026-02-09"
status: done
priority: critical
depends_on: ["phase-36"]
enables: ["phase-38"]
is_new: true
---

# فاز ۳۷: Adaptive Routing + Continual QLoRA Loop

## هدف

پیاده‌سازی یک مسیر حرفه‌ای برای افزایش همزمان:
- دقت (Accuracy)
- کیفیت (Quality)
- سرعت (Latency/Throughput)

با این اصل:
- **یادگیری آنلاین سبک در سطح انتخاب مدل (router policy)**
- **یادگیری آفلاین سنگین در سطح QLoRA adapters**

---

## مسئله

فقط routing ثابت یا فقط fine-tune دوره‌ای کافی نیست:
- routing ثابت، به drift و نوسان workload واکنش کندی دارد.
- fine-tune مداوم آنلاین ریسک ناپایداری و افت کیفیت دارد.

راه‌حل این فاز:
- Online adaptive selector برای انتخاب مدل در لحظه
- Offline QLoRA loop برای ارتقای کنترل‌شده adapters

---

## طراحی نهایی

### 1) Online Adaptive Selector (در runtime)
- ورودی: `task_type` + `language` + candidates
- سیگنال‌ها: success/failure، latency، quality
- الگوریتم: UCB-style scoring با جریمه latency و explore محدود
- persistence: فایل state نسخه‌دار

### 2) Continual QLoRA (خارج runtime)
- داده از traceهای موفق/ناموفق و teacher feedback
- train به‌صورت batch دوره‌ای
- gate اجباری benchmark قبل از promote
- rollout به شکل champion/challenger

---

## خروجی‌های پیاده‌سازی این فاز

- ماژول جدید:
  - `src/aria/core/llm/adaptive_selector.py`
- اتصال selector به router:
  - `src/aria/core/llm/router.py`
- enforce انتخاب مدل در مسیر واقعی planner/reasoner:
  - `src/aria/core/brain/nodes/planner.py`
  - `src/aria/core/brain/nodes/reasoner.py`
- تنظیمات تطبیقی:
  - `config/llm.yaml`
  - `src/aria/config/llm.py`
- اسکریپت ingest benchmark به state:
  - `scripts/llm/apply_benchmark_feedback.py`
- تست‌ها:
  - `tests/unit/core/test_adaptive_selector.py`

---

## معیار پذیرش فاز

- [x] انتخاب مدل دیگر صرفاً static نیست و از feedback استفاده می‌کند
- [x] تصمیم router واقعاً در فراخوانی LLM اعمال می‌شود (model/fallback)
- [x] state انتخاب‌گر persist می‌شود
- [x] ingest benchmark برای bootstrap یادگیری فعال است
- [x] تست‌های واحد مرتبط پاس می‌شوند

---

## R&D (منابع کلیدی)

### مقالات/مستندات پایه روش
- QLoRA:
  - https://arxiv.org/abs/2305.14314
- LoRA:
  - https://arxiv.org/abs/2106.09685
- Self-Route (routing برای مدل‌های فکرکننده):
  - https://arxiv.org/abs/2501.17192
- FrugalGPT (ترکیب چند مدل و بهینه‌سازی هزینه/کیفیت):
  - https://arxiv.org/abs/2305.05176

### ابزارها و پروژه‌های متن‌باز مرتبط
- vLLM (OpenAI-compatible serving + LoRA):
  - https://docs.vllm.ai/en/v0.15.0/features/lora/
  - https://github.com/vllm-project/vllm
- TRL (SFT/DPO/ORPO):
  - https://github.com/huggingface/trl
- PEFT:
  - https://github.com/huggingface/peft
- Axolotl:
  - https://github.com/axolotl-ai-cloud/axolotl
- LLaMA-Factory:
  - https://github.com/hiyouga/LLaMA-Factory
- Unsloth:
  - https://github.com/unslothai/unsloth

### نتیجه R&D برای این پروژه
- برای سیستم فعلی، بهترین trade-off:
  - runtime adaptive routing داخل پروژه (سبک و سریع)
  - QLoRA training دوره‌ای خارج runtime (کنترل‌پذیر و پایدار)
- fine-tune لحظه‌ای و پیوسته روی همه مدل‌ها توصیه نمی‌شود.

---

## برنامه عملیاتی بعدی

1. اضافه‌کردن pipeline train/eval/publish adapter با TRL+PEFT
2. اضافه‌کردن provider-level routing بین Ollama و vLLM
3. اضافه‌کردن gate استاندارد (FA/EN + code + reasoning + OCR) قبل از promote adapter
