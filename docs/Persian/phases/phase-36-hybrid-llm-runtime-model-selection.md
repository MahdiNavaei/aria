---
title: "Phase 36: Hybrid LLM Runtime & Model Selection (FA/EN, GPU-First)"
version: v1
date: "2026-02-09"
status: pending
priority: critical
depends_on: ["phase-29", "phase-30", "phase-31", "phase-32", "phase-35"]
enables: ["phase-37"]
is_new: true
---

# فاز ۳۶: Hybrid LLM Runtime & Model Selection (FA/EN, GPU-First) 🆕

## 🎯 هدف فاز

این فاز برای حل حساس‌ترین مسئله پروژه تعریف می‌شود: **حداکثر کیفیت + حداکثر دقت + حداکثر سرعت** برای سناریوهای فارسی/انگلیسی با **اولویت استفاده واقعی از GPU**.

خروجی نهایی این فاز:
- انتخاب مدل‌های نهایی برای هر نقش (Brain/Coder/Vision/Embedding/ASR/OCR)
- معماری Hybrid Runtime (Ollama + vLLM + Transformers)
- معیارهای پذیرش کمی (Accuracy/Latency/GPU Utilization)
- مسیر اجرایی Production-ready با fallback و guardrail

---

## 🧠 مسئله کلیدی

الان بخشی از مدل‌های محلی شما در `E:\Programs\.ollama\models` به فرمت `safetensors` هستند. این مدل‌ها:
- لزوماً مستقیم داخل Ollama قابل اجرا نیستند
- اما با vLLM/Transformers قابل استفاده‌اند
- می‌توانند در بعضی نقش‌ها از مدل فعلی بهتر باشند، اگر runtime مناسب و benchmark واقعی داشته باشند

بنابراین پاسخ درست معماری این است:
- **Ollama-only** محدودکننده است
- **Hybrid Runtime** لازم است

---

## 📐 معماری پیشنهادی (Hybrid)

```text
                    ┌────────────────────────────┐
                    │        ARIA LLM Router      │
                    │  (role-aware + policy-aware)│
                    └──────────────┬─────────────┘
                                   │
         ┌─────────────────────────┼─────────────────────────┐
         │                         │                         │
         ▼                         ▼                         ▼
┌──────────────────┐      ┌──────────────────┐      ┌──────────────────┐
│ Ollama Runtime   │      │ vLLM Runtime     │      │ Transformers RT  │
│ GGUF/Q4 local    │      │ Safetensors/AWQ  │      │ niche pipelines  │
│ low-latency      │      │ high-throughput  │      │ OCR/ASR/Embed    │
└──────────────────┘      └──────────────────┘      └──────────────────┘
         │                         │                         │
         └───────────────┬─────────┴─────────┬──────────────┘
                         ▼                   ▼
                 Model Registry         Benchmark Harness
             (capability + license)   (quality/speed/GPU)
```

---

## 🧪 R&D جامع (منابع رسمی + وضعیت واقعی سیستم)

### A) وضعیت واقعی سیستم فعلی
- GPU: `NVIDIA GeForce RTX 2060 SUPER` با `8192 MiB VRAM`
- مدل‌های alias فعلی (`aria-*`) روی تست کوتاه عملاً با `100% GPU` load شدند (از `ollama ps`)
- مدل‌های safetensors موجود زیاد هستند، ولی فعلاً وارد runtime production نشده‌اند

### B) یافته‌های کلیدی R&D

1) **Qwen2.5-7B-Instruct**
- multilingual و 128K context
- روی این سخت‌افزار تعادل بسیار خوب کیفیت/سرعت می‌دهد
- منبع:
  - https://huggingface.co/Qwen/Qwen2.5-7B-Instruct
  - https://ollama.com/library/qwen2.5

2) **Qwen2.5-Coder-7B-Instruct**
- برای coding روی کارت 8GB گزینه پایدارتر production نسبت به مدل‌های خیلی بزرگ
- منبع:
  - https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct
  - https://ollama.com/library/qwen2.5-coder

3) **Qwen3-Coder-Next / Qwen3-Coder-30B-A3B**
- کیفیت agentic بسیار بالا، اما local واقعی روی 8GB برای حالت کامل سنگین است
- "3B active" به معنی کم شدن کامل نیاز حافظه نیست؛ وزن کل/kv-cache/context هنوز تعیین‌کننده است
- مناسب برای vLLM روی GPU قوی‌تر یا endpoint remote
- منبع:
  - https://huggingface.co/Qwen/Qwen3-Coder-Next
  - https://huggingface.co/Qwen/Qwen3-Coder-30B-A3B-Instruct
  - https://ollama.com/library/qwen3-coder

4) **Gemma 3 4B (Vision/Text)**
- برای vision سبک روی local قابل استفاده و عملیاتی
- منبع:
  - https://ollama.com/library/gemma3
  - https://huggingface.co/google/gemma-3-4b-it

5) **Qwen2.5-VL-3B-Instruct**
- در OCR/vision benchmarkها قوی، اما runtime باید با تنظیمات دقیق memory انجام شود
- منبع:
  - https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct

6) **Dorna2-Llama3.1-8B-Instruct**
- برای فارسی ارزش بررسی دارد، ولی به دلیل شاردهای safetensors و footprint بالاتر، باید با vLLM/Transformers و benchmark واقعی تصمیم‌گیری شود، نه حدسی
- منبع:
  - https://huggingface.co/PartAI/Dorna2-Llama3.1-8B-Instruct

7) **Aya Expanse 8B**
- multilingual بسیار خوب (شامل Persian)، ولی License آن برای استفاده تجاری محدودیت دارد (CC-BY-NC)
- منبع:
  - https://huggingface.co/CohereForAI/aya-expanse-8b
  - https://ollama.com/library/aya-expanse

8) **Safetensors و vLLM**
- safetensors کاملاً قابل استفاده است، ولی با runtime مناسب (vLLM/Transformers)
- vLLM quantization (AWQ/GGUF/GPTQ/...) را پشتیبانی می‌کند
- منبع:
  - https://huggingface.co/docs/safetensors/index
  - https://docs.vllm.ai/usage/quantization/
  - https://docs.vllm.ai/serving/openai_compatible_server.html

9) **GPU-first در Ollama**
- معیار قطعی اجرای GPU: خروجی `ollama ps` و ستون `PROCESSOR`
- تنظیمات parallel/loaded-model/context روی VRAM اثر مستقیم دارد
- منبع:
  - https://docs.ollama.com/faq
  - https://docs.ollama.com/gpu

---

## ✅ تصمیم پیشنهادی مدل‌ها (برای سخت‌افزار فعلی)

### Tier A (Production Now - Local 8GB)
- Brain (FA/EN): `qwen2.5:7b`
- Coder: `qwen2.5-coder:7b`
- Vision: `gemma3:4b` (fallback: `moondream`)
- Reasoning-Persian: `qwen2.5:7b` با system prompt تخصصی

### Tier B (Controlled Upgrade)
- Persian specialist candidate: `Dorna2-Llama3.1-8B-Instruct` via vLLM
- Vision/OCR candidate: `Qwen2.5-VL-3B-Instruct` via vLLM/Transformers
- Coder advanced candidate: `Qwen3-Coder-Next-AWQ-4bit` via vLLM (نه local Ollama مستقیم)

### Tier C (Not fit for this machine as local primary)
- `qwen3-coder:30b` / `qwen3-coder-next` full local path روی 8GB برای production پایدار توصیه نمی‌شود
- علت: footprint عملیاتی + context + KV cache + concurrency

---

## 🧭 برنامه اجرای فاز (Step-by-step)

## گام ۱: Model Registry استاندارد

- ایجاد/تکمیل registry مرکزی برای هر مدل:
  - role
  - language fitness (FA/EN)
  - quality score
  - latency class
  - runtime (`ollama|vllm|transformers`)
  - min_vram
  - license/commercial flag

خروجی:
- `config/models/registry.yaml`
- `config/models/policies.yaml`

## گام ۲: Provider Router چند-رانتایمی

- توسعه router که بر اساس role + policy + hardware route کند:
  - default: Ollama
  - heavy safetensors/AWQ: vLLM
  - niche OCR/ASR/embedding: Transformers

خروجی:
- `src/aria/core/llm/router.py`
- `src/aria/core/llm/providers/vllm.py`
- `src/aria/core/llm/providers/transformers_local.py`

## گام ۳: GPU Scheduling واقعی

- اضافه کردن health check و telemetry برای:
  - GPU residency
  - fallback reason
  - queue depth
  - OOM/backoff

خروجی:
- `src/aria/core/resilience/checks.py` (extend)
- `src/aria/observability/*` (metrics)

## گام ۴: Benchmark Harness قطعی

- تعریف suite برای FA/EN + coding + OCR + latency
- ثبت نتیجه در artifact نسخه‌دار

خروجی:
- `scripts/bench/run_llm_matrix.ps1`
- `reports/llm-benchmark-phase-36.json`
- `reports/llm-benchmark-phase-36.md`

## گام ۵: Release Gate

- اگر هر role زیر آستانه باشد: release block

آستانه‌ها:
- Brain FA/EN accuracy >= 0.90
- Coder pass@unit >= 0.75
- Vision/OCR extraction F1 >= 0.80
- P95 latency (Brain/Coder) <= 4.0s (local target)
- GPU residency >= 90% برای مسیرهای local

---

## 🧷 پرسش‌های حساس که این فاز پاسخ می‌دهد

1) آیا safetensors قابل استفاده است؟
- بله؛ با vLLM/Transformers، نه الزاماً Ollama مستقیم.

2) آیا "3B active" یعنی همیشه سبک؟
- خیر؛ active params فقط بخشی از واقعیت است. وزن مدل، context، KV-cache و parallelism مهم هستند.

3) آیا Dorna2 ارزش تست دارد؟
- بله، به‌عنوان candidate فارسی در مسیر controlled benchmark.

4) آیا باید فقط Ollama باشد؟
- خیر. برای کیفیت نهایی باید Hybrid Runtime داشته باشیم.

---

## 📋 چک‌لیست تکمیل فاز

- [ ] Model registry + license gate تکمیل شد
- [ ] Router چند-رانتایمی پیاده‌سازی شد
- [ ] Benchmark matrix رسمی اجرا شد
- [ ] بهترین مدل هر role با داده واقعی انتخاب شد
- [ ] GPU-first policy اعمال و verify شد
- [ ] گزارش فاز در `Docs/Persian/phases/reports/phase-36-report.md` ثبت شد
- [ ] UI status panel برای model/provider فعال شد (اگر UI از status API می‌خواند)

---

## 🔗 منابع رسمی

- Qwen2.5 Instruct: https://huggingface.co/Qwen/Qwen2.5-7B-Instruct
- Qwen2.5 Coder: https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct
- Qwen3: https://ollama.com/library/qwen3
- Qwen3 Coder: https://ollama.com/library/qwen3-coder
- Qwen3-Coder-Next: https://huggingface.co/Qwen/Qwen3-Coder-Next
- Qwen3-Coder-30B-A3B: https://huggingface.co/Qwen/Qwen3-Coder-30B-A3B-Instruct
- Qwen2.5-VL-3B: https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct
- Gemma3: https://ollama.com/library/gemma3
- Gemma 3 4B IT: https://huggingface.co/google/gemma-3-4b-it
- Dorna2: https://huggingface.co/PartAI/Dorna2-Llama3.1-8B-Instruct
- Aya Expanse 8B: https://huggingface.co/CohereForAI/aya-expanse-8b
- Safetensors docs: https://huggingface.co/docs/safetensors/index
- vLLM quantization: https://docs.vllm.ai/usage/quantization/
- vLLM OpenAI server: https://docs.vllm.ai/serving/openai_compatible_server.html
- Ollama FAQ: https://docs.ollama.com/faq
- Ollama GPU support: https://docs.ollama.com/gpu

---

## 🏁 خروجی مورد انتظار پایان فاز

در پایان فاز ۳۶، پروژه یک **LLM Stack مهندسی‌شده و قابل دفاع** خواهد داشت:
- انتخاب مدل‌ها بر مبنای benchmark واقعی
- بیشینه استفاده از GPU روی مسیرهای local
- استفاده هدفمند از safetensors از طریق runtime درست
- کیفیت پایدار فارسی/انگلیسی در production
