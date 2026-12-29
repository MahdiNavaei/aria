---
title: "Runtime Model Stack (Local / Ollama)"
version: v3
date: "2026-02-02"
---

# Runtime Model Stack (Local / Ollama)

این سند **مدل‌های LLM/VLM لوکال** محیط اجرا را به نقش‌های معماری (Brain / Eye / Coder / ML) نگاشت می‌کند. **تمام مدل‌های پیشنهادی در این سند لوکال هستند** (Ollama یا GGUF/llama.cpp روی ماشین توسعه‌دهنده). استفاده از API ابری یا سرویس خارجی در scope این پیکربندی نیست.

**مرجع معماری:** [Architecture Overview](architecture.md) — Brain فقط capability می‌فرستد؛ Eye فقط در fallback؛ نقش‌ها از هم جدا هستند.

**محدودیت‌های سخت‌افزار:** رجوع به [system-specs.md](system-specs.md) برای RAM/GPU و تعداد مدل هم‌زمان.

---

## 1) نقش‌ها و مدل‌های پیشنهادی (همه لوکال)

| نقش | مسئولیت | مدل پیشنهادی (ARIA Standard) | توضیح کوتاه |
|-----|---------|------------------------|-------------|
| **Brain (Reasoning/Planner)** | برنامه‌ریزی، policy evaluation، skill selection، تصمیم retry/vision/human | **aria-brain** (qwen3-7b-instruct) | مدل instruct سبک؛ مناسب برای plan و تصمیم‌گیری |
| **Brain (فارسی)** 🆕 | چت فارسی، Cover Letter فارسی | **aria-persian-chat** (aya-expanse-8b) | بهترین چندزبانه برای فارسی |
| **Coder (اختیاری)** | تولید selector، snippet، یا macro در صورت نیاز | **aria-coder** (qwen2.5-coder-7b) | وقتی Brain بخواهد کد/selector تولید کند |
| **Eye (Perception / Vision fallback)** | تشخیص عنصر UI روی screenshot، bbox، semantic_label | **aria-eye** (Qwen3-VL-4B-Thinking) | فقط در مسیر failure/ambiguity؛ ADR-007 |
| **ML (Matching / Profile)** | JD↔Resume matching، استخراج پروفایل از رزومه | **aria-brain** (همان) | برای `ml.match_job_to_profile` و `profile.ingest_resume` |
| **فارسی (Chat)** 🆕 | چت فارسی، Cover Letter فارسی | **aya-expanse-8b** | بهترین مدل چندزبانه برای فارسی (Cohere Labs) |
| **فارسی (جایگزین)** | UI یا JD فارسی، متن‌های محلی | **gemma-3-4b-persian** یا مدل‌های فارسی دیگر | وقتی aya-expanse موجود نیست |
| **Embedding** 🆕 | Vector Search، Semantic Similarity | **Tooka-SBERT-V2-Large** | بهترین SBERT فارسی؛ 1024 dims |
| **STT فارسی** 🆕 | Voice Commands، Transcription | **whisper-persian-v4** | بهترین STT فارسی (WER: 8.73%) |
| **Audio** 🆕 | Audio Understanding، Voice Chat | **Qwen2-Audio-7B-Instruct** | درک صوتی چندمنظوره |

**نکته:** مدل‌های `aya-expanse-8b`، `Tooka-SBERT-V2-Large` و `whisper-persian-v4` فرمت **safetensors** هستند و با Ollama مستقیماً کار نمی‌کنند. رجوع به `Docs/llm-models.md` برای روش استفاده.

---

## 2) مشخصات و منبع هر مدل (لوکال)

### 2.1 Dorna2-Llama3.1-8B-Instruct (Brain / ML — فارسی‌پسند)

| مورد | مقدار |
|------|--------|
| **منبع** | Hugging Face: [PartAI/Dorna2-Llama3.1-8B-Instruct](https://huggingface.co/PartAI/Dorna2-Llama3.1-8B-Instruct) |
| **پایه** | Meta Llama 3.1 8B Instruct؛ فاین‌تیون روی دادهٔ فارسی توسط PartAI (Part DP AI) |
| **زبان** | فارسی و انگلیسی |
| **فرمت لوکال** | Safetensors روی Hugging Face؛ نسخهٔ GGUF (مثلاً [irmma/Dorna2-Llama3.1-8B-Instruct-Q6_K-GGUF](https://huggingface.co/irmma/Dorna2-Llama3.1-8B-Instruct-Q6_K-GGUF)) برای llama.cpp/Ollama در صورت پشتیبانی |
| **پارامتر / حجم تقریبی** | ~8B پارامتر؛ GGUF Q6_K حدود ۶.۶ GB |
| **کاربرد در WorkFinder** | Brain (plan، policy، skill selection) یا ML (match، profile) وقتی ورودی/خروجی فارسی مهم است |
| **لایسنس** | Llama 3.1 Community License؛ شرایط Hugging Face را بپذیرید |

**نکته:** در Ollama ممکن است با نامی مثل `dorna2-llama3.1-8b-instruct` یا نام مدل import‌شده موجود باشد؛ با `ollama list` بررسی شود. در صورت نبود، از GGUF و llama.cpp یا بارگذاری از Hugging Face با Transformers استفاده شود.

### 2.2 Qwen2.5 7B Instruct (Brain / ML)

| مورد | مقدار |
|------|--------|
| **منبع** | Ollama: [qwen2.5:7b-instruct](https://ollama.com/library/qwen2.5:7b-instruct) · Hugging Face / کد: [QwenLM/Qwen2.5](https://github.com/QwenLM/Qwen2.5) |
| **پایه** | Alibaba Qwen2.5؛ پیش‌آموزش روی ~۱۸T توکن |
| **زبان** | چندزبانه (۲۹+ زبان از جمله انگلیسی و چینی) |
| **پارامتر / حجم** | ۷.۶۲B پارامتر؛ Ollama Q4_K_M حدود ۴.۷ GB |
| **Context** | تا ۱۲۸K توکن |
| **کاربرد در WorkFinder** | Brain یا ML وقتی نیازی به اولویت فارسی نیست؛ مناسب plan و match و JSON/structured output |
| **لایسنس** | Apache 2.0 |

### 2.3 Qwen2.5 Coder 7B Instruct (Coder — اختیاری)

| مورد | مقدار |
|------|--------|
| **منبع** | Ollama: [qwen2.5-coder:7b-instruct](https://ollama.com/library/qwen2.5-coder:7b-instruct) |
| **پایه** | Qwen 2.5 Coder؛ آموزش روی کد و دادهٔ ترکیبی (~۵.۵T توکن) |
| **زبان** | ۴۰+ زبان برنامه‌نویسی |
| **پارامتر / حجم** | ۷.۶۲B؛ Q4_K_M حدود ۴.۷ GB، Q5_K_M حدود ۵.۴ GB |
| **Context** | تا ۳۲K (در مستندات؛ نسخه‌های بزرگ‌تر ۱۲۸K) |
| **کاربرد در WorkFinder** | تولید selector، snippet یا macro وقتی Hand/Adapter به کد/selector نیاز دارد |
| **لایسنس** | Apache 2.0 |

### 2.4 Eye (VLM) — مدل‌های Vision لوکال

**Ollama (ترجیح برای یکپارچگی):**

| مدل | منبع | توضیح |
|-----|------|--------|
| **qwen2.5vl** | [Ollama: qwen2.5vl](https://ollama.com/library/qwen2.5vl) | Qwen2.5-VL؛ سایزهای ۳B، ۷B، ۳۲B، ۷۲B؛ context تا ۱۲۵K؛ نیاز Ollama 0.7.0+ |
| **qwen3-vl** | [Ollama: qwen3-vl](https://ollama.com/library/qwen3-vl) · [وبلاگ Ollama](https://ollama.com/blog/qwen3-vl) | جدیدتر؛ سایز ۲B تا ۲۳۵B؛ context تا ۲۵۶K (قابل گسترش)؛ OCR ۳۲ زبان؛ نیاز Ollama 0.12.7+ |

**Fallback وقتی VLM در Ollama نصب نیست یا سخت‌افزار کافی نیست:**

- **گزینه ۱:** نصب یکی از مدل‌های بالا در Ollama (`ollama pull qwen2.5vl` یا `ollama pull qwen3-vl`) و استفاده از همان برای Eye.
- **گزینه ۲:** استفاده از مدل VLM سبک (مثلاً Qwen2-VL-2B) از Hugging Face داخل یک **container یا اسکریپت جدا** که screenshot_ref را می‌گیرد و proposals (bbox، semantic_label، confidence) برمی‌گرداند؛ Eye این سرویس را صدا می‌زند به‌جای Ollama. در این حالت مدل همچنان **لوکال** است (روی همان ماشین یا شبکهٔ داخلی).
- **گزینه ۳ (موقت):** غیرفعال کردن Eye و تکیهٔ کامل روی human handoff وقتی DOM locator شکست خورد (طبق ADR-007 و safety).

**مدل‌های تخصصی فارسی/عربی (OCR):**

- **Qari-OCR-0.2.2.1-VL-2B-Instruct** (Hugging Face: [NAMAA-Space/Qari-OCR-0.2.2.1-VL-2B-Instruct](https://huggingface.co/NAMAA-Space/Qari-OCR-0.2.2.1-VL-2B-Instruct)): فاین‌تیون Qwen2-VL-2B برای OCR عربی (و مرتبط با متن‌های مشابه). در صورت نیاز به OCR فارسی/عربی در صفحه می‌توان از این مدل در یک سرویس جدا استفاده کرد؛ همچنان لوکال.

**جمع‌بندی Eye:** در محیط فعلی ترجیحاً از **qwen2.5vl** یا **qwen3-vl** در Ollama استفاده شود. در صورت عدم پشتیبانی یا نصب، از container/سرویس لوکال با مدل VLM سبک یا فقط human handoff استفاده شود.

### 2.5 مدل‌های فارسی اختیاری

- **gemma-3-4b-persian** / **zhaav-gemma3-4B**: در صورت موجود بودن در Ollama یا Hugging Face برای UI/JD فارسی. جزئیات را با `ollama list` یا جستجو در Hugging Face بررسی کنید.

---

## 3) قواعد استفاده (لوکال فقط)

- **Brain:** هرگز مستقیماً ابزار (Playwright/Molbot) را صدا نمی‌زند؛ فقط از capabilityها استفاده می‌کند. مدل Brain فقط خروجی‌های سطح بالا (plan، decision، policy evaluation) تولید می‌کند. **مدل Brain همیشه لوکال است.**
- **Eye:** فقط وقتی DOM locator شکست خورد یا state مبهم باشد فراخوانی می‌شود (ADR-007). ورودی: screenshot_ref؛ خروجی: proposals (bbox، semantic_label، confidence). در صورت نبود VLM در Ollama از fallback لوکال (container/سرویس) یا human handoff استفاده شود.
- **Coder:** در صورت نیاز برای تولید selector یا کد کوچک؛ خروجی در Hand/Adapter مصرف می‌شود. **لوکال.**
- **ML:** برای `ml.match_job_to_profile` و `profile.ingest_resume`؛ خروجی match_score و evidence_ref. **لوکال.**

---

## 4) پیکربندی پیشنهادی (MVP — همه لوکال)

| سرویس | مدل (نام Ollama استاندارد) | یادداشت |
|-------|-------------------------------------|--------|
| Brain | `aria-brain` (qwen3-7b-instruct) | مدل اصلی برای reasoning |
| Brain (فارسی) | `aria-persian-chat` (aya-expanse-8b) | برای chat و cover letter فارسی |
| Eye | `aria-eye` (Qwen3-VL-4B-Thinking) | Vision fallback |
| ML matching | همان `aria-brain` | برای کاهش بار و یکپارچگی |
| Coder | `aria-coder` (qwen2.5-coder-7b) | فقط در صورت نیاز به تولید کد/selector |

---

## 5) وابستگی به سندهای دیگر

- **Capability Catalog:** [capability-catalog.md](capability-catalog.md) — capabilityهای `eye.locate_ui_element` و `ml.match_job_to_profile` توسط این مدل‌های لوکال پشتیبانی می‌شوند.
- **ADR-007:** [ADR-007-vision-fallback.md](adr/ADR-007-vision-fallback.md) — Eye فقط در مسیر failure/ambiguity.
- **Tool Adapter Contract:** [tool-adapter-contract.md](tool-adapter-contract.md) — adapterهای ML/AI با همین مدل‌های لوکال پیاده می‌شوند.
- **محدودیت سخت‌افزار:** [system-specs.md](system-specs.md) — RAM/GPU و تعداد مدل هم‌زمان.

---

## 6) به‌روزرسانی

با اضافه یا حذف شدن مدل در محیط لوکال (مثلاً `E:\Programs\.ollama\models` یا Hugging Face cache)، این جدول و بخش پیکربندی MVP به‌روز شود. نام مدل در Ollama با `ollama list` به‌عنوان مرجع استفاده شود.

---

## 7) موجودی لوکال — گزارش مدل‌های نصب‌شده در `E:\Programs\.ollama\models`

این بخش **فهرست واقعی** فایل‌های مدل در مسیر بالا را با توضیح نقش و لینک اطلاعات بیشتر در Hugging Face ثبت می‌کند. به‌روز: ۲۰۲۶-۰۲-۰۲.

### 7.1 مدل‌های Brain / ML (متن؛ برنامه‌ریزی، matching، فارسی)

| مدل (فایل‌ها در مسیر) | لینک اطلاعات بیشتر (Hugging Face) | به چه دردی می‌خورد |
|------------------------|-----------------------------------|----------------------|
| **dorna-llama3-8b-instruct.Q4_K_M.gguf** | [PartAI/Dorna-Llama3-8B-Instruct](https://huggingface.co/PartAI/Dorna-Llama3-8B-Instruct) · GGUF: [PartAI/Dorna-Llama3-8B-Instruct-GGUF](https://huggingface.co/PartAI/Dorna-Llama3-8B-Instruct-GGUF) | **Brain / ML** — Llama 3 8B فاین‌تیون‌شده برای **فارسی** توسط PartAI؛ برنامه‌ریزی، تصمیم‌گیری، matching وقتی ورودی/خروجی فارسی مهم است. |
| **Dorna2-Llama3.1-8B-Instruct** (۵ فایل safetensors) | [PartAI/Dorna2-Llama3.1-8B-Instruct](https://huggingface.co/PartAI/Dorna2-Llama3.1-8B-Instruct) | **Brain / ML** — نسخهٔ جدیدتر Dorna (Llama 3.1 8B)؛ همان نقش با پایهٔ قوی‌تر. |
| **qwen2.5-7b-instruct-q4_k_m.gguf** | [Qwen/Qwen2.5-7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct) · [Ollama: qwen2.5:7b-instruct](https://ollama.com/library/qwen2.5:7b-instruct) | **Brain / ML** — Qwen2.5 7B Instruct؛ برنامه‌ریزی، matching، JSON/structured output؛ چندزبانه (فارسی در حد خوب). |
| **qwen3-7b-instruct-q4_k_m.gguf** | [Qwen/Qwen3-8B](https://huggingface.co/Qwen/Qwen3-8B) · Ollama: qwen3:7b-instruct | **Brain / ML** — Qwen3 7B Instruct؛ همان نقش با نسل جدیدتر Qwen. |
| **Qwen3-4B-Instruct-2507** + **Qwen3-4B-Thinking-2507** (safetensors + tokenizer) | [Qwen/Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) · [Qwen3-4B-Thinking](https://huggingface.co/Qwen/Qwen3-4B-Thinking-2507) | **Brain** — مدل ۴B با قابلیت **تفکر (thinking)**؛ برنامه‌ریزی و استدلال سبک‌وزن. |
| **PersianMind-v1.0.Q5_K_M.gguf** | [universitytehran/PersianMind-v1.0](https://huggingface.co/universitytehran/PersianMind-v1.0) · GGUF: [mradermacher/PersianMind-v1.0-GGUF](https://huggingface.co/mradermacher/PersianMind-v1.0-GGUF) | **Brain / ML** — مدل **فارسی** دانشگاه تهران؛ SOTA روی Belebele/ParsiNLU؛ وقتی دقت **فارسی** در درک و پاسخ خیلی مهم است. |
| **DeepSeek-R1-Distill-Llama-8B-Persian .gguf** | [modashtizade/DeepSeek-R1-Distill-Llama-8B-Persian](https://huggingface.co/modashtizade/DeepSeek-R1-Distill-Llama-8B-Persian) | **Brain** — استدلال (R1) + **فارسی**؛ برنامه‌ریزی و تصمیم‌گیری وقتی هم reasoning هم زبان فارسی مهم است. |
| **sbhnmb-Qwen3-4B-Persian-ctg.F16.Q4_K_M.gguf** | [sbhnmb/Qwen3-4B-Persian-ctg](https://huggingface.co/sbhnmb/Qwen3-4B-Persian-ctg) · GGUF: [ramgpt/sbhnmb-Qwen3-4B-Persian-ctg-finetuned-instruct-GGUF-Q4_K_M](https://huggingface.co/ramgpt/sbhnmb-Qwen3-4B-Persian-ctg-finetuned-instruct-GGUF-Q4_K_M) | **Brain / ML** — Qwen3 4B فاین‌تیون‌شده برای **فارسی**؛ مدل سبک برای تسک‌های فارسی. |
| **gemma-3-4b-persian-v0** (safetensors + index + tokenizer) · **gemma-3-4b-persian-v0-abliterated-q8_0.gguf** · **zhaav-gemma3-4B.gguf** | [Hugging Face: gemma-3-4b-persian](https://huggingface.co/models?search=gemma+3+4b+persian) · abliterated: [mshojaei77/gemma-3-4b-persian-v0-abliterated-Q8_0-GGUF](https://huggingface.co/mshojaei77/gemma-3-4b-persian-v0-abliterated-Q8_0-GGUF) · zhaav: [zhaav/gemma3-4B](https://huggingface.co/zhaav/gemma3-4B) | **فارسی (اختیاری)** — Gemma 3 4B فارسی؛ برای UI/JD/متن فارسی؛ نسخهٔ abliterated با Q8 دقت بالاتر؛ zhaav نسخهٔ GGUF دیگر. |

### 7.2 مدل‌های Coder (تولید کد / selector)

| مدل (فایل‌ها در مسیر) | لینک اطلاعات بیشتر (Hugging Face) | به چه دردی می‌خورد |
|------------------------|-----------------------------------|----------------------|
| **qwen2.5-coder-7b-instruct-q4_k_m.gguf** | [Qwen/Qwen2.5-Coder-7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct) · [Ollama: qwen2.5-coder:7b-instruct](https://ollama.com/library/qwen2.5-coder:7b-instruct) | **Coder** — تولید selector، snippet، کد کوچک وقتی Hand/Adapter به خروجی کد نیاز دارد. |
| **Hemlock-Coder-7B.i1-Q4_K_M.gguf** | [hemlang/Hemlock-Coder-7B](https://huggingface.co/hemlang/Hemlock-Coder-7B) · GGUF: [mradermacher/Hemlock-Coder-7B-i1-GGUF](https://huggingface.co/mradermacher/Hemlock-Coder-7B-i1-GGUF) | **Coder** — Qwen2.5-Coder با فاین‌تیون Hemlock (دیتاست Hemlock-SFT)؛ همان نقش با variant دیگر. |
| **Qwen3-4B-MiniMax-M2.1-Coder.q4_k_m.gguf** و **q8_0.gguf** | پایه: [Qwen/Qwen3-4B](https://huggingface.co/Qwen/Qwen3-4B)؛ MiniMax-M2.1: [MiniMax-AI/MiniMax-M2.1](https://huggingface.co/MiniMax-AI/MiniMax-M2.1)؛ Coder variant در HF جستجو شود | **Coder** — مدل ۴B با تمرکز کد + تفکر؛ تولید selector/snippet سبک‌وزن. |

### 7.3 مدل‌های Eye (VLM / Vision)

| مدل (فایل‌ها در مسیر) | لینک اطلاعات بیشتر (Hugging Face) | به چه دردی می‌خورد |
|------------------------|-----------------------------------|----------------------|
| **Ministral-3-3B-Reasoning-2512-heretic-mmproj-bf16.gguf** + **Q8_0.gguf** | [coder3101/Ministral-3-3B-Reasoning-2512-heretic-GGUF](https://huggingface.co/coder3101/Ministral-3-3B-Reasoning-2512-heretic-GGUF) · پایه: [mistralai/Ministral-3-3B-Reasoning-2512](https://huggingface.co/mistralai/Ministral-3-3B-Reasoning-2512) | **Eye (VLM)** — مدل ۳B با **Vision** + استدلال؛ تشخیص عنصر UI روی screenshot، bbox، semantic_label؛ سبک (~۲.۸ GB با mmproj). |
| **Qwen3-VL-4B-Thinking-mmproj-Qwen3VL-4B-Thinking-F16.gguf** + **Qwen3VL-4B-Thinking-Q4_K_M.gguf** | [Qwen/Qwen3-VL-4B-Thinking](https://huggingface.co/Qwen/Qwen3-VL-4B-Thinking) · GGUF: [Qwen/Qwen3-VL-4B-Thinking-GGUF](https://huggingface.co/Qwen/Qwen3-VL-4B-Thinking-GGUF) | **Eye (VLM)** — Qwen3-VL ۴B با تفکر؛ درک تصویر، OCR، تشخیص UI؛ فقط در مسیر failure/ambiguity (ADR-007). |
| **mohajesmaeiliQwen3-VL-2B-Persian-Arabic-Ocr-v1.0** (safetensors + tokenizer) | [Qwen/Qwen3-VL-2B-Instruct](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct) (پایه)؛ فاین‌تیون فارسی/عربی با نام مشابه در HF جستجو شود | **Eye (VLM)** — VLM سبک برای **OCR فارسی/عربی** در صفحه؛ وقتی متن صفحه فارسی/عربی است. |

### 7.4 مدل‌های تخصصی (OCR، Embedding، Audio)

| مدل (فایل‌ها در مسیر) | لینک اطلاعات بیشتر (Hugging Face) | به چه دردی می‌خورد |
|------------------------|-----------------------------------|----------------------|
| **deepseek-ocr-persian.safetensors** + **deepseek-ocr-persian-model.safetensors.index.json** | [datnguyentien204/deepseek-ocr-persian](https://huggingface.co/datnguyentien204/deepseek-ocr-persian) · پایه: [deepseek-ai/DeepSeek-OCR](https://huggingface.co/deepseek-ai/DeepSeek-OCR) | **OCR فارسی** — DeepSeek-OCR فاین‌تیون‌شده برای **متن فارسی** در تصویر؛ در سرویس جدا (transformers)، نه Ollama؛ برای استخراج دقیق متن فارسی از اسکرین‌شات/سند. |
| **Tooka-SBERT-V2-Large.safetensors** 🆕 | [PartAI/Tooka-SBERT-V2-Large](https://huggingface.co/PartAI/Tooka-SBERT-V2-Large) · جایگزین: [PartAI/Tooka-SBERT](https://huggingface.co/PartAI/Tooka-SBERT) | **Embedding فارسی** — بهترین SBERT فارسی؛ 1024 dims؛ برای **ml.match_job_to_profile**؛ شباهت معنایی JD↔رزومه؛ با sentence-transformers (نه Ollama). |
| **whisper-persian-v4-*.safetensors** 🆕 | [nezamisafa/whisper-persian-v4](https://huggingface.co/nezamisafa/whisper-persian-v4) | **STT فارسی** — بهترین دقت فارسی (WER: 8.73%)؛ برای voice commands و transcription؛ با transformers (نه Ollama). |
| **aya-expanse-8b-*.safetensors** 🆕 | [CohereForAI/aya-expanse-8b](https://huggingface.co/CohereForAI/aya-expanse-8b) | **فارسی Chat** — بهترین مدل چندزبانه؛ 23 زبان از جمله فارسی؛ برای Cover Letter و chat فارسی؛ نیاز به تبدیل GGUF یا transformers. |
| **Qwen2-Audio-7B-Instruct-Q4_K_M.gguf** 🆕 | [Qwen/Qwen2-Audio-7B](https://huggingface.co/Qwen/Qwen2-Audio-7B) | **Audio** — درک صوتی چندمنظوره؛ Voice Chat؛ با Ollama کار می‌کند (GGUF). |

---

**خلاصه نقش‌ها:** Brain/ML ← Dorna2، qwen2.5/3-7b، PersianMind، DeepSeek-R1-Persian، sbhnmb-Persian، gemma-persian. **فارسی Chat ← aya-expanse-8b (🆕 پیشنهادی)**. Coder ← qwen2.5-coder-7b، Hemlock-Coder، Qwen3-4B-MiniMax-Coder. Eye ← Ministral-3-3B-VLM، Qwen3-VL-4B-Thinking، Qwen3-VL-2B-Persian-Arabic-OCR. تخصصی ← DeepSeek-OCR-Persian (OCR)، **Tooka-SBERT-V2-Large (🆕 embedding)**، **whisper-persian-v4 (🆕 STT)**. **Audio ← Qwen2-Audio-7B (🆕 فعال)**.
