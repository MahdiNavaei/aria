# گزارش فاز ۳۶: Hybrid LLM Runtime & Model Selection (FA/EN, GPU-First)

> تاریخ: 2026-02-09  
> وضعیت: تکمیل فاز اجرایی (R&D + پیاده‌سازی + benchmark)

---

## ✅ کارهای انجام‌شده

### 1) R&D جامع منابع رسمی
- جمع‌آوری و بررسی Model Card/Docs برای مدل‌های کلیدی:
  - Qwen2.5 / Qwen2.5-Coder / Qwen2.5-VL
  - Qwen3 / Qwen3-Coder / Qwen3-Coder-Next
  - Gemma3
  - Dorna2
  - Aya Expanse
- بررسی رسمی مسیر استفاده از `safetensors` با vLLM/Transformers.

### 2) Audit واقعی سیستم فعلی
- سخت‌افزار خوانده شد:
  - `RTX 2060 SUPER 8GB`
- وضعیت Ollama مدل‌ها بررسی شد.
- تست load عملی روی aliasهای اصلی انجام شد و برای مدل‌های active مقدار `100% GPU` در `ollama ps` مشاهده شد.

### 3) تدوین سند فاز جدید
- سند فاز ایجاد شد:
  - `Docs/Persian/phases/phase-36-hybrid-llm-runtime-model-selection.md`
- سند شامل:
  - معماری Hybrid Runtime
  - ماتریس تصمیم مدل‌ها برای فارسی/انگلیسی
  - برنامه اجرایی گام‌به‌گام
  - Release Gate و معیارهای پذیرش کمی

### 4) دانلود/آماده‌سازی مدل‌های جدید (بدون دانلود تکراری)
- پس از inventory کامل `E:\Programs\.ollama\models`، فقط مدل‌های کمبود دریافت شد:
  - `qwen3:8b`
  - `deepseek-r1:7b`
  - `qwen3-vl:4b`
- مدل‌های موجود قبلی دوباره دانلود نشدند (مانند `aya-expanse:8b`, `qwen2.5-coder:7b`, `qwen2.5vl:3b`).

### 5) پیاده‌سازی عملی Hybrid Routing در کد
- فایل‌های تغییر یافته:
  - `src/aria/core/llm/router.py`
  - `config/llm.yaml`
  - `config/ollama/Modelfile.reasoning` (جدید)
  - `scripts/llm/rebuild_ollama_models.ps1`
- alias جدید ساخته شد:
  - `aria-reasoning` (بر پایه `deepseek-r1:7b`)
- نکته تصمیم‌گیری production:
  - با تست واقعی endpoint، `deepseek-r1:7b` در برخی درخواست‌ها خروجی نهایی خالی داد؛
  - بنابراین به عنوان fallback نگه داشته شد و primary reasoning روی `aria-brain-persian` باقی ماند.

---

## 📌 تصمیم‌های کلیدی نهایی

- معماری نهایی پروژه Hybrid است، اما مسیر production فعلی Ollama-first باقی می‌ماند.
- مدل‌های جدید وارد runtime شدند و در fallback chain قرار گرفتند.
- برای `safetensors`های تخصصی، مسیر حرفه‌ای همچنان vLLM/Transformers است.

---

## 🧪 اعتبارسنجی انجام‌شده

```bash
.venv\Scripts\python.exe -m pytest tests\unit\core\test_llm_router.py tests\unit\test_ollama_client_fallback.py tests\unit\core\test_health_checks.py -q
```
- نتیجه: `8 passed`

```bash
.venv\Scripts\python.exe scripts\llm\benchmark_runtime_models.py --model aria-brain --model qwen3:8b --model deepseek-r1:7b --json-output reports\llm-benchmark-routing-upgrade.json --md-output reports\llm-benchmark-routing-upgrade.md
```
- artifactها:
  - `reports/llm-benchmark-routing-upgrade.json`
  - `reports/llm-benchmark-routing-upgrade.md`
- برنده benchmark عمومی فعلی: `aria-brain`

---

## ⏭️ گام بعدی پیشنهادشده

1. benchmark سناریو-محور FA/EN روی دیتاست واقعی پروژه (نه prompt کوتاه)
2. اضافه کردن provider-level router (Ollama + vLLM) برای safetensors تخصصی
3. rollout تدریجی با champion/challenger و SLO gate

---

## 🔗 منابع

- https://huggingface.co/Qwen/Qwen2.5-7B-Instruct
- https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct
- https://huggingface.co/Qwen/Qwen3-Coder-Next
- https://huggingface.co/Qwen/Qwen3-Coder-30B-A3B-Instruct
- https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct
- https://huggingface.co/google/gemma-3-4b-it
- https://huggingface.co/PartAI/Dorna2-Llama3.1-8B-Instruct
- https://huggingface.co/CohereForAI/aya-expanse-8b
- https://huggingface.co/docs/safetensors/index
- https://docs.vllm.ai/usage/quantization/
- https://docs.vllm.ai/serving/openai_compatible_server.html
- https://docs.ollama.com/faq
- https://docs.ollama.com/gpu
- https://huggingface.co/Qwen/Qwen3-8B
- https://huggingface.co/deepseek-ai/DeepSeek-R1-Distill-Qwen-7B
- https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct
- https://huggingface.co/deepseek-ai/DeepSeek-OCR-2
