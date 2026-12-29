---
title: "استراتژی مدیریت مدل‌ها — اجرای چند مدل هم‌زمان و مدل‌های سنگین"
version: v1
date: "2026-02-02"
---

# استراتژی مدیریت مدل‌ها

این سند **استراتژی عملیاتی** برای اجرای چندین مدل LLM/VLM به‌صورت هم‌زمان یا متوالی روی سیستم با منابع محدود (۸ GB VRAM، ۳۲ GB RAM) را تعریف می‌کند. هدف: **حداکثر استفاده از قابلیت مدل‌ها بدون کرش سیستم، با حفظ سرعت و دقت.**

**مرجع سخت‌افزار:** [system-specs.md](system-specs.md) — RTX 2060 SUPER (~۸ GB VRAM)، ۳۲ GB RAM.
**مرجع مدل‌ها:** [runtime-models.md](runtime-models.md) — نقش‌ها و مدل‌های لوکال.
**مرجع معماری:** [architecture.md](architecture.md) — Brain / Hand / Eye / ML.

---

## ۱) خلاصهٔ اجرایی (TL;DR)

| وضعیت | استراتژی | پیکربندی کلیدی |
|-------|----------|----------------|
| **نرمال (MVP)** | یک مدل Brain (۷B Q4) همیشه بار؛ Eye و Coder فقط on-demand | `OLLAMA_KEEP_ALIVE=5m`، unload دستی بعد از Eye |
| **Matching + Vision** | Brain + VLM سبک (≤۳B) هم‌زمان؛ جمع VRAM ≤۸GB | `OLLAMA_MAX_LOADED_MODELS=2`، context کوتاه |
| **مدل سنگین (۸B+)** | فقط یک مدل؛ بقیه unload؛ CPU offload برای لایه‌های اضافی | `n_gpu_layers=28`، `keep_alive=-1` |
| **پردازش دسته‌ای (batch)** | Brain را یک‌بار بار کن، همهٔ JDها را پردازش کن، بعد unload | کاهش cold start |

---

## ۲) محدودیت‌های سخت‌افزاری (یادآوری)

| منبع | مقدار | محدودیت عملی |
|------|--------|---------------|
| **VRAM** | ~۸ GB (RTX 2060 SUPER) | حداکثر ۲ مدل کوچک (۳–۴B) یا ۱ مدل متوسط (۷B Q4) + ۱ VLM سبک (۲–۳B) |
| **RAM** | ~۳۲ GB | می‌تواند overflow VRAM را جذب کند (CPU offload)؛ اما سرعت ۵–۱۰× کندتر |
| **Disk** | SSD | زمان cold start برای مدل ۷B Q4 حدود ۵–۱۵ ثانیه از SSD |

**قانون طلایی:**
> **VRAM usage ≤ ۷.۵ GB** را هدف بگیر تا جا برای KV cache و overhead سیستم بماند.

---

## ۳) استراتژی‌های کلیدی

### ۳.۱ استراتژی A: «مدل اصلی همیشه بار» (Persistent Primary)

**هدف:** Brain (مدل Reasoning/Planning) همیشه آماده باشد؛ latency صفر برای تصمیم‌گیری.

**نحوه:**
1. Brain (مثلاً `aria-brain` یا `aria-persian-chat`) را با `keep_alive=-1` (نامحدود) بار کن.
2. این مدل حدود **۴.۵–۵.۵ GB VRAM** مصرف می‌کند (Q4_K_M).
3. **۲.۵–۳ GB** باقی‌مانده برای VLM سبک یا KV cache context بلند.

**پیکربندی Ollama:**
```bash
# در محیط (Environment Variables)
export OLLAMA_KEEP_ALIVE=-1          # مدل پیش‌فرض unload نشود
export OLLAMA_MAX_LOADED_MODELS=2    # حداکثر ۲ مدل هم‌زمان
export OLLAMA_NUM_PARALLEL=4         # تا ۴ درخواست هم‌زمان روی یک مدل
```

**استفاده در کد (Python):**
```python
# Brain همیشه بار
ollama.chat(model="aria-brain", messages=[...], options={"keep_alive": -1})

# Eye فقط وقتی لازم شد، با timeout کوتاه
ollama.chat(model="aria-eye", messages=[...], options={"keep_alive": "30s"})
```

**مزایا:** سرعت بالا برای Brain؛ Eye فقط وقتی لازم است بار می‌شود و بعد از ۳۰ ثانیه unload می‌شود.
**معایب:** اگر VLM بزرگ باشد، ممکن است با Brain تداخل کند.

---

### ۳.۲ استراتژی B: «بارگذاری on-demand» (Lazy Loading)

**هدف:** حداکثر استفاده از VRAM برای هر نقش در لحظهٔ نیاز؛ مناسب وقتی نقش‌ها متوالی هستند.

**نحوه:**
1. **هیچ مدلی به‌صورت دائم بار نیست.**
2. وقتی نیاز به Brain شد → بار کن → کار را انجام بده → نگه دار برای درخواست‌های بعدی.
3. وقتی نیاز به Eye شد → Brain را **unload** کن (صریح) → Eye را بار کن → کار را انجام بده → Eye را unload کن → Brain را دوباره بار کن.

**Unload صریح در Ollama:**
```python
import requests

def unload_model(model_name: str):
    """Ollama مدل را unload کند (keep_alive=0)"""
    requests.post("http://localhost:11434/api/generate", json={
        "model": model_name,
        "prompt": "",
        "keep_alive": 0  # unload فوری
    })
```

**جریان کاری (Workflow):**
```
Brain بار → Plan تولید → Brain نگه‌دار (keep_alive=5m)
    ↓
Hand اجرا (Playwright) — نیازی به مدل نیست
    ↓
اگر UI_NOT_FOUND:
    Brain unload → Eye بار → bbox/label → Eye unload → Brain بار
    ↓
Brain تصمیم retry/human
```

**مزایا:** می‌توان مدل‌های بزرگ‌تر (مثلاً ۸B VLM) را هم استفاده کرد چون فقط یکی در لحظه بار است.
**معایب:** Cold start (۵–۱۵ ثانیه) هر بار که مدل swap می‌شود.

---

### ۳.۳ استراتژی C: «دو مدل هم‌زمان» (Concurrent Duo)

**هدف:** Brain و VLM سبک هر دو بار باشند برای کاهش latency در failure path.

**شرط:** جمع VRAM دو مدل ≤ ۷.۵ GB.

| ترکیب | Brain VRAM | Eye VRAM | جمع | قابل اجرا؟ |
|-------|------------|----------|-----|------------|
| aria-brain (qwen3-7b) Q4 + aria-eye (Qwen3-VL-4B) Q4 | ~۴.۷ GB | ~۳ GB | ~۷.۷ GB | ✅ بله |
| aria-persian-chat (aya-8b) + aria-eye | ~۵.۵ GB | ~۳ GB | ~۸.۵ GB | ⚠️ نزدیک به حد |
| aria-brain + Qwen3-VL-2B-Persian-OCR | ~۴.۷ GB | ~۲ GB | ~۶.۷ GB | ✅ بله |

**پیکربندی:**
```bash
export OLLAMA_MAX_LOADED_MODELS=2
export OLLAMA_KEEP_ALIVE=5m
```

**توصیه:** برای Eye از مدل ۲–۳B استفاده کن تا با Brain ۷B جا شود.

---

### ۳.۴ استراتژی D: «مدل سنگین تنها» (Heavy Model Solo)

**هدف:** وقتی دقت خیلی مهم است (مثلاً JD↔Resume matching پیچیده)، از مدل بزرگ‌تر استفاده شود.

**سناریو:** استفاده از `aya-expanse-8b` یا `DeepSeek-R1-Distill-Llama-8B-Persian` برای دقت بالا.

**چالش:** مدل ۱۴B Q4 حدود ۸–۹ GB نیاز دارد → از ۸ GB VRAM بیشتر است.

**راه‌حل: CPU/GPU Offload (Split Inference)**

```bash
# در llama.cpp یا Ollama (با Modelfile سفارشی)
# فقط بخشی از لایه‌ها روی GPU، بقیه روی CPU

# llama.cpp مستقیم:
./llama-server -m model.gguf --n-gpu-layers 28 --ctx-size 4096

# Ollama با Modelfile:
FROM E:/Programs/.ollama/models/aya-expanse-8b-Q4_K_M.gguf  # بعد از تبدیل
PARAMETER num_gpu 28
PARAMETER num_ctx 4096
```

**قانون offload:**
| مدل | لایه‌های کل | GPU layers (۸GB) | تقریب سرعت |
|-----|-------------|------------------|-------------|
| ۷B Q4 | ~۳۲ | ۳۲ (همه) | ۴۰+ tok/s |
| ۸B Q4 | ~۳۲ | ۳۰–۳۲ | ۳۰–۴۰ tok/s |
| ۱۴B Q4 | ~۴۰ | ۲۵–۲۸ | ۱۵–۲۵ tok/s |
| ۱۴B Q4 | ~۴۰ | ۱۵–۲۰ | ۱۰–۱۵ tok/s (بیشتر CPU) |

**توصیه:** برای MVP از مدل ۷–۸B استفاده کن؛ ۱۴B فقط برای موارد خاص که دقت بالا لازم است (و می‌توان منتظر ماند).

---

## ۴) پیکربندی Ollama برای WorkFinder (MVP)

### ۴.۱ متغیرهای محیطی (Environment Variables)

فایل `.env` یا تنظیم در سیستم:

```bash
# مسیر ذخیرهٔ مدل‌ها
export OLLAMA_MODELS="E:\Programs\.ollama\models"

# حداکثر مدل‌های بار شده هم‌زمان
export OLLAMA_MAX_LOADED_MODELS=2

# زمان نگهداری مدل در حافظه بعد از آخرین درخواست (پیش‌فرض: 5m)
export OLLAMA_KEEP_ALIVE=5m

# تعداد درخواست‌های موازی روی یک مدل
export OLLAMA_NUM_PARALLEL=4

# (اختیاری) اگر می‌خوای فقط روی GPU خاص اجرا شود
export CUDA_VISIBLE_DEVICES=0
```

### ۴.۲ Modelfile سفارشی (برای کنترل دقیق‌تر)

برای مدل Brain با تنظیمات بهینه:

```dockerfile
# Modelfile.aria-brain
FROM E:/Programs/.ollama/models/qwen3-7b-instruct-q4_k_m.gguf

# تعداد لایه‌ها روی GPU (همه)
PARAMETER num_gpu 99

# اندازهٔ context (برای کاهش KV cache overhead)
PARAMETER num_ctx 4096

# دمای پایین برای خروجی قابل پیش‌بینی
PARAMETER temperature 0.3

# system prompt پیش‌فرض
SYSTEM """
You are Brain, the planning and decision-making component of WorkFinder agentic system.
Output JSON capabilities only. Never access tools directly.
"""
```

ساخت مدل سفارشی:
```bash
ollama create aria-brain -f Modelfile.aria-brain
```

### ۴.۳ Modelfile برای Eye (VLM)

```dockerfile
# Modelfile.aria-eye
FROM E:/Programs/.ollama/models/Qwen3-VL-4B-Thinking-Q4_K_M.gguf

PARAMETER num_gpu 99
PARAMETER num_ctx 2048

SYSTEM """
You are Eye, the visual perception component. Given a screenshot, identify UI elements.
Output JSON: {"proposals": [{"semantic_label": "...", "bbox": [x1,y1,x2,y2], "confidence": 0.0-1.0}]}
"""
```

---

## ۵) سناریوهای کاربردی و توصیه‌ها

### ۵.۱ سناریو: اجرای عادی Job-Apply (Happy Path)

| مرحله | مدل | VRAM | توضیح |
|-------|-----|------|--------|
| ۱. Plan تولید | aria-brain (qwen3-7b Q4) | ~۴.۷ GB | `keep_alive=-1` |
| ۲. Execute steps | — | ۰ | Playwright، نیازی به مدل نیست |
| ۳. JD↔Resume match | aria-brain (همان) | ~۴.۷ GB | reuse مدل بار شده |
| ۴. decide apply/skip | aria-brain (همان) | ~۴.۷ GB | reuse |
| ۵. fill form | — | ۰ | Hand، نیازی به مدل نیست |
| ۶. submit (human confirm) | — | ۰ | HITL UI |

**نتیجه:** فقط یک مدل (Brain) در کل اجرا بار است. سرعت بالا.

---

### ۵.۲ سناریو: Failure Path (UI_NOT_FOUND → Eye)

| مرحله | مدل | VRAM | توضیح |
|-------|-----|------|--------|
| ۱. Plan | Brain | ~۴.۷ GB | — |
| ۲. detect_apply_entry fails | Brain | ~۴.۷ GB | error: UI_NOT_FOUND |
| ۳. Brain decides vision fallback | Brain | ~۴.۷ GB | — |
| ۴. **Load Eye** | Brain + Eye (۲B) | ~۷.۲ GB | هر دو بار |
| ۵. Eye returns bbox | Eye | — | — |
| ۶. **Unload Eye** | Brain | ~۴.۷ GB | `keep_alive=0` برای Eye |
| ۷. Hand retries با bbox | Brain | ~۴.۷ GB | — |

**کد نمونه:**
```python
async def vision_fallback(screenshot_ref: str, semantic_label: str) -> dict:
    # Eye را با timeout کوتاه صدا بزن
    response = ollama.chat(
        model="aria-eye",  # Qwen3-VL-4B-Thinking
        messages=[
            {"role": "user", "content": f"Find element: {semantic_label}", "images": [screenshot_ref]}
        ],
        options={"keep_alive": "30s"}  # بعد از ۳۰ ثانیه unload
    )
    return parse_bbox(response)
```

---

### ۵.۳ سناریو: پردازش دسته‌ای (Batch Processing)

**هدف:** ۵۰ آگهی شغلی را match کن و تصمیم بگیر.

**استراتژی بهینه:**
1. Brain را یک‌بار بار کن (`keep_alive=-1`).
2. Loop روی همهٔ JDها:
   - `profile.ingest_resume` (یک‌بار در ابتدا)
   - `web.extract_job_post` → `ml.match_job_to_profile` → `agent.decide_apply_or_skip`
3. بعد از loop، Brain را unload کن (یا بگذار بماند برای اجرای واقعی).

**مزیت:** یک cold start، ۵۰ inference سریع.

---

### ۵.۴ سناریو: نیاز به دقت بالا (Heavy Model)

**وضعیت:** JD پیچیده با الزامات فنی زیاد؛ می‌خوای مدل بزرگ‌تر (8B) استفاده کنی.

**روش:**
1. **همهٔ مدل‌های دیگر را unload کن.**
2. مدل 8B را با CPU offload بار کن:
   ```bash
   ollama run aria-persian-chat --num-gpu 25  # aya-expanse-8b
   ```
3. کار را انجام بده (latency بیشتر قابل قبول).
4. بعد از اتمام، unload کن و به مدل aria-brain برگرد.

**نکته:** این برای موارد خاص است، نه default workflow.

---

## ۶) مدیریت Cold Start (زمان بارگذاری)

| روش | توضیح | کاهش latency |
|-----|--------|---------------|
| **Persistent Loading** | Brain همیشه بار (`keep_alive=-1`) | ۱۰۰٪ برای Brain |
| **Warm Pool** | مدل‌های پرکاربرد را preload کن قبل از شروع task | ۸۰–۹۰٪ |
| **SSD Storage** | مدل‌ها روی SSD باشند، نه HDD | ۵۰–۷۰٪ |
| **Smaller Quantization** | Q4 به جای Q8 (سایز کمتر، load سریع‌تر) | ۲۰–۴۰٪ |
| **Context Window کوتاه** | `num_ctx=2048` به جای ۸K (KV cache کمتر) | ۱۰–۲۰٪ |

**زمان cold start تقریبی (SSD):**
| مدل | سایز تقریبی | زمان load |
|-----|-------------|-----------|
| ۲–۳B Q4 | ~۱.۵ GB | ۲–۴ ثانیه |
| ۷B Q4 | ~۴.۵ GB | ۵–۱۰ ثانیه |
| ۸B Q4 | ~۵.۵ GB | ۸–۱۵ ثانیه |
| ۱۴B Q4 | ~۸ GB | ۱۵–۲۵ ثانیه |

---

## ۷) جدول تصمیم‌گیری سریع

| نیاز | مدل پیشنهادی | استراتژی | VRAM تقریبی |
|------|-------------|----------|-------------|
| **Plan و تصمیم عادی** | aria-brain (qwen3-7b) Q4 | Persistent | ~۴.۷ GB |
| **Plan با فارسی** | aria-persian-chat (aya-expanse-8b) | Persistent | ~۵.۵ GB |
| **JD↔Resume match** | همان Brain | Reuse | ۰ اضافه |
| **Vision fallback** | aria-eye (Qwen3-VL-4B) Q4 | On-demand (30s) | +۳ GB |
| **OCR فارسی** | Qwen3-VL-2B-Persian-OCR | On-demand (30s) | +۱–۲ GB |
| **Coder (selector)** | aria-coder (qwen2.5-coder-7b) Q4 | On-demand (1m) | ~۴.۷ GB (swap با Brain) |
| **دقت بالا (خاص)** | aya-expanse-8b یا DeepSeek-R1-Persian | Solo | ~۶+ GB |

---

## ۸) نمونه کد: Model Manager برای WorkFinder

```python
import ollama
import requests
from enum import Enum
from typing import Optional

class ModelRole(Enum):
    BRAIN = "brain"
    EYE = "eye"
    CODER = "coder"
    ML = "ml"

class ModelManager:
    """مدیریت بارگذاری و unload مدل‌ها برای WorkFinder"""
    
    MODELS = {
        ModelRole.BRAIN: "aria-brain",           # qwen3-7b-instruct
        ModelRole.EYE: "aria-eye",               # Qwen3-VL-4B-Thinking
        ModelRole.CODER: "aria-coder",           # qwen2.5-coder-7b
        ModelRole.ML: "aria-brain",              # همان Brain
    }
    
    KEEP_ALIVE = {
        ModelRole.BRAIN: -1,      # همیشه بار
        ModelRole.EYE: "30s",     # بعد از ۳۰ ثانیه unload
        ModelRole.CODER: "60s",   # بعد از ۱ دقیقه unload
        ModelRole.ML: -1,         # همان Brain
    }
    
    def __init__(self):
        self._loaded_models: set[str] = set()
    
    def ensure_loaded(self, role: ModelRole) -> str:
        """مطمئن شو مدل بار شده، برگردان نام مدل"""
        model = self.MODELS[role]
        # Ollama خودش مدیریت می‌کنه، اما برای tracking:
        self._loaded_models.add(model)
        return model
    
    def unload(self, role: ModelRole):
        """مدل را صریحاً unload کن"""
        model = self.MODELS[role]
        requests.post("http://localhost:11434/api/generate", json={
            "model": model,
            "prompt": "",
            "keep_alive": 0
        })
        self._loaded_models.discard(model)
    
    def unload_all_except(self, keep_role: ModelRole):
        """همه را unload کن به جز یک نقش"""
        keep_model = self.MODELS[keep_role]
        for model in list(self._loaded_models):
            if model != keep_model:
                requests.post("http://localhost:11434/api/generate", json={
                    "model": model,
                    "prompt": "",
                    "keep_alive": 0
                })
                self._loaded_models.discard(model)
    
    def chat(self, role: ModelRole, messages: list, **kwargs) -> dict:
        """چت با مدل مربوط به نقش"""
        model = self.ensure_loaded(role)
        options = kwargs.pop("options", {})
        options["keep_alive"] = self.KEEP_ALIVE[role]
        return ollama.chat(model=model, messages=messages, options=options, **kwargs)
    
    def vision(self, role: ModelRole, prompt: str, image_path: str) -> dict:
        """Vision query با تصویر"""
        model = self.ensure_loaded(role)
        return ollama.chat(
            model=model,
            messages=[{"role": "user", "content": prompt, "images": [image_path]}],
            options={"keep_alive": self.KEEP_ALIVE[role]}
        )

# استفاده:
manager = ModelManager()

# Brain همیشه آماده
plan = manager.chat(ModelRole.BRAIN, [{"role": "user", "content": "Plan: apply to job X"}])

# اگر vision لازم شد
if need_vision:
    bbox = manager.vision(ModelRole.EYE, "Find apply button", screenshot_path)
    # Eye بعد از ۳۰ ثانیه خودش unload می‌شود
```

---

## ۹) Monitoring و Observability

### ۹.۱ متریک‌های مهم

| متریک | چطور بگیری | هشدار |
|--------|------------|--------|
| **VRAM Usage** | `nvidia-smi` یا `pynvml` | > ۷.۵ GB |
| **RAM Usage** | `psutil.virtual_memory()` | > ۲۸ GB |
| **Model Load Time** | log در ModelManager | > ۲۰ ثانیه |
| **Inference Latency** | زمان بین ارسال و دریافت | > ۳۰ ثانیه |
| **OOM Errors** | log Ollama | هر رخداد |

### ۹.۲ اسکریپت ساده monitoring

```python
import subprocess
import psutil

def check_resources():
    # VRAM
    result = subprocess.run(
        ["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader,nounits"],
        capture_output=True, text=True
    )
    vram_used, vram_total = map(int, result.stdout.strip().split(", "))
    vram_pct = vram_used / vram_total * 100
    
    # RAM
    ram = psutil.virtual_memory()
    
    print(f"VRAM: {vram_used}/{vram_total} MB ({vram_pct:.1f}%)")
    print(f"RAM: {ram.used // (1024**3)}/{ram.total // (1024**3)} GB ({ram.percent}%)")
    
    if vram_pct > 90:
        print("⚠️ VRAM بالا! unload مدل‌های اضافی")
    if ram.percent > 85:
        print("⚠️ RAM بالا! بررسی memory leaks")

check_resources()
```

---

## ۱۰) جمع‌بندی و توصیه‌های نهایی

### ۱۰.۱ برای MVP

1. **aria-brain (qwen3-7b Q4) همیشه بار** — `keep_alive=-1`
2. **aria-eye (Qwen3-VL-4B Q4) فقط on-demand** — `keep_alive=30s`
3. **ML (همان aria-brain)** — reuse مدل
4. **aria-coder اختیاری** — فقط وقتی selector لازم است، swap با Brain

### ۱۰.۲ برای Production (بعد از MVP)

1. **سرویس جدا برای هر نقش** — Brain در یک container، Eye در دیگری
2. **vLLM به جای Ollama** — اگر throughput بالا لازم شد (۲۰×+ سریع‌تر)
3. **Model Preloading** — قبل از شروع batch، همهٔ مدل‌های لازم را warm کن
4. **Autoscaling** — با Kubernetes و متریک queue size

### ۱۰.۳ اشتباهات رایج که باید اجتناب کرد

| ❌ اشتباه | ✅ درست |
|----------|--------|
| همهٔ مدل‌ها را هم‌زمان بار کن | فقط آنچه لازم است؛ unload بعد از استفاده |
| context window بزرگ (32K) برای همه | context کوتاه (2K–4K) برای اکثر taskها |
| Q8 برای همه چیز | Q4_K_M کافی است؛ Q8 فقط برای دقت بحرانی |
| منتظر OOM شدن | monitoring و هشدار قبل از رسیدن به ۹۰٪ |
| swap مداوم بین مدل‌ها | batch کارها بر اساس نقش |

---

## ۱۱) وابستگی به سندهای دیگر

- **مشخصات سخت‌افزار:** [system-specs.md](system-specs.md)
- **مدل‌های موجود:** [runtime-models.md](runtime-models.md)
- **معماری و نقش‌ها:** [architecture.md](architecture.md) — Brain / Hand / Eye
- **ADR-007:** [ADR-007-vision-fallback.md](adr/ADR-007-vision-fallback.md) — Eye فقط در failure
- **Capability Catalog:** [capability-catalog.md](capability-catalog.md) — capabilityهای ml.* و eye.*

---

**خلاصهٔ یک جمله‌ای:**

> **Brain همیشه آماده، Eye فقط وقت لازم، هرگز بیش از ۲ مدل هم‌زمان، و برای مدل سنگین: تنها بار کن و با offload سرعت را قربانی دقت کن.**
