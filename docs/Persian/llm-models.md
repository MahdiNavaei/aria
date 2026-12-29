# 🤖 راهنمای مدل‌های LLM برای ARIA

> **نسخه:** 2.0  
> **تاریخ:** ۱۴۰۴/۱۱/۱۳ (آپدیت شده)  
> **مسیر مدل‌ها:** `E:\Programs\.ollama\models`

---

## 📊 خلاصهٔ انتخاب مدل‌ها

| کامپوننت | نقش | مدل پیشنهادی | جایگزین | وضعیت |
|----------|-----|--------------|---------|--------|
| **Brain** | Reasoning/Planning | `qwen3-7b-instruct` | `qwen2.5-7b-instruct` | ✅ موجود |
| **Brain (فارسی)** | متن فارسی | `aya-expanse-8b` | `DeepSeek-R1-Distill-Llama-8B-Persian` | ✅ موجود |
| **Eye** | Vision/Screenshot | `Qwen3-VL-4B-Thinking` | `Ministral-3-3B-Reasoning` | ✅ موجود |
| **Eye (OCR فارسی)** | OCR | `Qwen3-VL-2B-Persian-Arabic-Ocr` | — | ✅ موجود |
| **Coder** | Code Generation | `qwen2.5-coder-7b-instruct` | `Hemlock-Coder-7B` | ✅ موجود |
| **ML (Embedding)** | Vector Search | `Tooka-SBERT-V2-Large` | `Tooka-SBERT` | ✅ موجود |
| **STT (فارسی)** | Speech-to-Text | `whisper-persian-v4` | `Qwen2-Audio-7B` | ✅ موجود |
| **Audio** | Audio Understanding | `Qwen2-Audio-7B-Instruct` | — | ✅ موجود |

> ⚠️ **همه مدل‌ها موجود هستند! نیازی به دانلود نیست.**

---

## 🧠 1) مدل‌های Brain (Reasoning/Planning)

### 1.1 مدل اصلی: `qwen3-7b-instruct`

```yaml
# config/llm.yaml
brain:
  model: qwen3-7b-instruct-q4_k_m
  file: qwen3-7b-instruct-q4_k_m.gguf
  
  capabilities:
    - reasoning
    - planning
    - task_decomposition
    - decision_making
  
  specs:
    parameters: 7B
    quantization: Q4_K_M
    context_length: 32768
    ram_required: ~6GB
```

**چرا این مدل:**
- Qwen3 جدیدتر و قوی‌تر از Qwen2.5
- 7B پارامتر تعادل خوبی بین سرعت و کیفیت
- Context طولانی برای planning پیچیده

### 1.2 جایگزین: `qwen2.5-7b-instruct`

```yaml
# اگر qwen3 مشکل داشت
brain_fallback:
  model: qwen2.5-7b-instruct-q4_k_m
  file: qwen2.5-7b-instruct-q4_k_m.gguf
```

### 1.3 مدل فارسی اصلی: `aya-expanse-8b` 🆕

> 🔗 **HuggingFace:** [CohereForAI/aya-expanse-8b](https://huggingface.co/CohereForAI/aya-expanse-8b)

```yaml
# برای تعامل فارسی با کاربر (بهترین کیفیت)
brain_persian:
  model: aya-expanse-8b
  file: aya-expanse-8b-model.safetensors
  
  capabilities:
    - multilingual_chat
    - persian_content_generation
    - cover_letter_persian
    - translation
  
  specs:
    parameters: 8B
    context_length: 8192
    languages: 23+ (including Persian)
    downloads: 136k+
```

**چرا این مدل:**
- 🏆 **بهترین مدل چندزبانه** از Cohere Labs
- پشتیبانی عالی از فارسی (یکی از 23 زبان)
- 136k دانلود، 420 لایک
- مناسب برای Cover Letter، Chat، Translation

### 1.4 مدل فارسی جایگزین: `DeepSeek-R1-Distill-Llama-8B-Persian`

```yaml
# برای reasoning فارسی (جایگزین)
brain_persian_fallback:
  model: deepseek-r1-persian
  file: "DeepSeek-R1-Distill-Llama-8B-Persian .gguf"
  
  use_cases:
    - persian_reasoning
    - complex_persian_tasks
```

**چرا این مدل:**
- DeepSeek-R1 برای reasoning قوی است
- Distill شده روی فارسی
- جایگزین مناسب برای کارهای پیچیده

---

## 👁️ 2) مدل‌های Eye (Vision/VLM)

### 2.1 مدل اصلی: `Qwen3-VL-4B-Thinking`

```yaml
# config/eye.yaml
eye:
  vlm:
    model: qwen3-vl-4b-thinking
    file: Qwen3-VL-4B-Thinking-Qwen3VL-4B-Thinking-Q4_K_M.gguf
    mmproj: Qwen3-VL-4B-Thinking-mmproj-Qwen3VL-4B-Thinking-F16.gguf
    
  capabilities:
    - screenshot_analysis
    - element_detection
    - ui_understanding
    - form_field_recognition
  
  specs:
    parameters: 4B
    vision: true
    ram_required: ~5GB
```

**چرا این مدل:**
- Vision Language Model (VLM) واقعی
- قابلیت "Thinking" برای تحلیل بهتر
- کوچک و سریع (4B)

### 2.2 مدل OCR فارسی: `Qwen3-VL-2B-Persian-Arabic-Ocr`

```yaml
# برای OCR متن فارسی از screenshot
eye_ocr_persian:
  model: qwen3-vl-2b-persian-ocr
  file: mohajesmaeiliQwen3-VL-2B-Persian-Arabic-Ocr-v1.0.safetensors
  
  use_cases:
    - persian_text_extraction
    - arabic_text_extraction
    - document_ocr
```

**چرا این مدل:**
- تخصصی برای OCR فارسی و عربی
- برای خواندن متن‌های فارسی از صفحات وب

### 2.3 جایگزین: `Ministral-3-3B-Reasoning`

```yaml
eye_fallback:
  model: ministral-3b-reasoning
  file: Ministral-3-3B-Reasoning-2512-heretic-Q8_0.gguf
  mmproj: Ministral-3-3B-Reasoning-2512-heretic-mmproj-bf16.gguf
```

---

## 💻 3) مدل‌های Coder (Code Generation)

### 3.1 مدل اصلی: `qwen2.5-coder-7b-instruct`

```yaml
# config/llm.yaml
coder:
  model: qwen2.5-coder-7b-instruct
  file: qwen2.5-coder-7b-instruct-q4_k_m.gguf
  
  capabilities:
    - code_generation
    - code_explanation
    - bug_fixing
    - skill_synthesis
  
  use_cases:
    - generating_automation_scripts
    - creating_skills_from_traces
```

**چرا این مدل:**
- تخصصی برای کد
- Qwen2.5 Coder یکی از بهترین‌هاست
- برای Skill Generation در Learning Loop

### 3.2 جایگزین: `Hemlock-Coder-7B`

```yaml
coder_fallback:
  model: hemlock-coder-7b
  file: Hemlock-Coder-7B.i1-Q4_K_M.gguf
```

### 3.3 مدل کوچک: `Qwen3-4B-MiniMax-M2.1-Coder`

```yaml
# برای کارهای ساده‌تر و سریع‌تر
coder_fast:
  model: qwen3-4b-coder
  file: Qwen3-4B-MiniMax-M2.1-Coder.q4_k_m.gguf
```

---

## 🔢 4) مدل‌های Embedding (Vector Search)

### 4.1 مدل اصلی: `Tooka-SBERT-V2-Large` 🆕

> 🔗 **HuggingFace:** [PartAI/Tooka-SBERT-V2-Large](https://huggingface.co/PartAI/Tooka-SBERT-V2-Large)

```yaml
# config/memory.yaml
embedding:
  model: PartAI/Tooka-SBERT-V2-Large
  file: Tooka-SBERT-V2-Large.safetensors
  
  capabilities:
    - semantic_search
    - memory_retrieval
    - skill_matching
    - job_matching
    - text_similarity
  
  specs:
    dimensions: 1024          # ✅ تأیید شده
    max_sequence_length: 512
    model_size: 0.4B
    persian_support: true
    version: V2-Large         # جدیدتر و بهتر
```

**چرا این مدل:**
- 🇮🇷 **بهترین SBERT فارسی** - نسخه V2-Large
- 1024 بعدی (کیفیت بالا)
- بهبود یافته نسبت به V1
- مناسب برای: Job Matching، Semantic Search، Memory Retrieval

### 4.2 جایگزین: `Tooka-SBERT` (V1)

```yaml
# اگر V2-Large سنگین بود
embedding_fallback:
  model: PartAI/Tooka-SBERT
  file: Tooka-SBERT.safetensors
  specs:
    dimensions: 1024
```

### 4.3 نحوه استفاده

```python
from sentence_transformers import SentenceTransformer

# ✅ پیشنهادی - نسخه V2-Large
model = SentenceTransformer("PartAI/Tooka-SBERT-V2-Large")

# جایگزین - نسخه V1
# model = SentenceTransformer("PartAI/Tooka-SBERT")

sentences = [
    "این یک شغل برنامه‌نویسی است",
    "استخدام توسعه‌دهنده نرم‌افزار",
    "آشپز رستوران"
]
embeddings = model.encode(sentences)
print(embeddings.shape)  # [3, 1024]

# محاسبه شباهت
similarities = model.similarity(embeddings, embeddings)
print(similarities)
```

### 4.4 جایگزین (فقط اگر Tooka کار نکرد)

```bash
# اگر Tooka-SBERT کار نکرد
ollama pull nomic-embed-text  # 768 dimensions
```

---

## 🎤 5) مدل‌های STT/Audio (Speech-to-Text) 🆕

### 5.1 مدل STT فارسی: `whisper-persian-v4`

> 🔗 **HuggingFace:** [nezamisafa/whisper-persian-v4](https://huggingface.co/nezamisafa/whisper-persian-v4)

```yaml
# config/stt.yaml
stt:
  model: nezamisafa/whisper-persian-v4
  files:
    - whisper-persian-v4-model-00001-of-00002.safetensors
    - whisper-persian-v4-model-00002-of-00002.safetensors
  
  capabilities:
    - persian_transcription
    - voice_commands
    - audio_to_text
  
  specs:
    wer: 8.73%              # 🏆 بهترین دقت فارسی!
    base_model: whisper-large-v3
    dataset: CommonVoice Persian
    persian_support: true
```

**چرا این مدل:**
- 🏆 **بهترین دقت برای فارسی** (WER: 8.73%)
- Fine-tune شده روی CommonVoice فارسی
- مبتنی بر Whisper Large V3
- مناسب برای: Voice Commands، Transcription

### 5.2 مدل Audio چندمنظوره: `Qwen2-Audio-7B-Instruct`

> 🔗 **HuggingFace:** [Qwen/Qwen2-Audio-7B-Instruct](https://huggingface.co/Qwen/Qwen2-Audio-7B-Instruct)

```yaml
# config/audio.yaml
audio:
  model: Qwen2-Audio-7B-Instruct
  file: Qwen2-Audio-7B-Instruct-Q4_K_M.gguf
  
  capabilities:
    - audio_understanding
    - speech_recognition
    - audio_analysis
    - voice_chat
  
  specs:
    parameters: 7B
    quantization: Q4_K_M
    audio_support: true
    multilingual: true
```

**چرا این مدل:**
- 🎵 Audio Language Model کامل
- درک صدا و گفتار
- پشتیبانی چندزبانه
- مناسب برای: Voice Chat، Audio Analysis

### 5.3 نحوه استفاده STT

```python
# برای whisper-persian-v4
from transformers import WhisperProcessor, WhisperForConditionalGeneration

processor = WhisperProcessor.from_pretrained("nezamisafa/whisper-persian-v4")
model = WhisperForConditionalGeneration.from_pretrained("nezamisafa/whisper-persian-v4")

# یا با faster-whisper برای سرعت بیشتر:
# pip install faster-whisper
```

### 5.4 کاربرد در ARIA

```yaml
# config/voice.yaml
voice:
  enabled: true
  
  stt:
    primary: whisper-persian-v4    # برای دقت بالا
    fast: Qwen2-Audio-7B           # برای سرعت
  
  use_cases:
    - voice_commands              # "یه جاب پیدا کن"
    - voice_chat                  # چت صوتی با ARIA
    - meeting_transcription       # رونویسی جلسات
```

---

## 🇮🇷 6) مدل‌های فارسی تخصصی

| مدل | کاربرد | اندازه |
|-----|--------|--------|
| `gemma-3-4b-persian-v0` | چت فارسی | 4B |
| `sbhnmb-Qwen3-4B-Persian-ctg` | چت فارسی | 4B |
| `dorna-llama3-8b-instruct` | چت فارسی | 8B |
| `PersianMind-v1.0` | چت فارسی | ? |
| `zhaav-gemma3-4B` | چت فارسی | 4B |

### کاربرد در ARIA:

```yaml
# برای تعامل با کاربر به فارسی
persian_chat:
  primary: gemma-3-4b-persian-v0-abliterated
  file: gemma-3-4b-persian-v0-abliterated-q8_0.gguf
  
  use_cases:
    - user_chat_interface
    - error_messages_persian
    - status_updates_persian
```

---

## 📋 7) ماتریس استفاده در کامپوننت‌ها

```
┌───────────────────────────────────────────────────────────────────────┐
│                         ARIA Components                               │
├─────────────┬─────────────────────────────────────────────────────────┤
│  Component  │                    LLM Usage                            │
├─────────────┼─────────────────────────────────────────────────────────┤
│   Brain     │ qwen3-7b-instruct (planning, reasoning)                │
│             │ aya-expanse-8b (فارسی chat) 🆕                         │
│             │ deepseek-r1-persian (فارسی reasoning)                  │
├─────────────┼─────────────────────────────────────────────────────────┤
│    Eye      │ Qwen3-VL-4B-Thinking (screenshot analysis)             │
│             │ Qwen3-VL-2B-Persian-OCR (Persian OCR)                  │
├─────────────┼─────────────────────────────────────────────────────────┤
│   Hand      │ —— (no LLM, pure execution)                            │
├─────────────┼─────────────────────────────────────────────────────────┤
│  Memory     │ Tooka-SBERT-V2-Large (embeddings) 🆕                   │
├─────────────┼─────────────────────────────────────────────────────────┤
│  Learning   │ qwen2.5-coder-7b (skill synthesis)                     │
│             │ qwen3-7b-instruct (policy extraction)                  │
├─────────────┼─────────────────────────────────────────────────────────┤
│  Job Apply  │ qwen3-7b-instruct (job matching)                       │
│             │ aya-expanse-8b (cover letter فارسی) 🆕                 │
├─────────────┼─────────────────────────────────────────────────────────┤
│   Voice     │ whisper-persian-v4 (STT فارسی) 🆕                      │
│             │ Qwen2-Audio-7B (audio understanding) 🆕                │
├─────────────┼─────────────────────────────────────────────────────────┤
│     UI      │ gemma-3-4b-persian (chat interface)                    │
│             │ aya-expanse-8b (multilingual chat) 🆕                  │
└─────────────┴─────────────────────────────────────────────────────────┘
```

---

## ⚙️ 8) تنظیمات Config نهایی

### `config/llm.yaml`

```yaml
llm:
  provider: ollama
  base_url: http://localhost:11434
  models_path: "E:/Programs/.ollama/models"
  
  # Brain - Reasoning & Planning
  brain:
    primary: qwen3-7b-instruct-q4_k_m
    persian: DeepSeek-R1-Distill-Llama-8B-Persian
    fallback: qwen2.5-7b-instruct-q4_k_m
    options:
      temperature: 0.7
      num_predict: 2000
      top_p: 0.9
  
  # Eye - Vision
  eye:
    primary: Qwen3-VL-4B-Thinking
    ocr_persian: Qwen3-VL-2B-Persian-Arabic-Ocr
    fallback: Ministral-3-3B-Reasoning
    options:
      temperature: 0.1
      num_predict: 1000
  
  # Coder - Code Generation
  coder:
    primary: qwen2.5-coder-7b-instruct-q4_k_m
    fast: Qwen3-4B-MiniMax-M2.1-Coder
    fallback: Hemlock-Coder-7B
    options:
      temperature: 0.2
      num_predict: 4000
  
  # Embedding
  embedding:
    primary: Tooka-SBERT-V2-Large    # 🆕 ارتقا یافته
    fallback: Tooka-SBERT
  
  # Persian Chat
  persian:
    primary: aya-expanse-8b           # 🆕 بهترین چندزبانه
    alternatives:
      - gemma-3-4b-persian-v0-abliterated
      - sbhnmb-Qwen3-4B-Persian-ctg
      - dorna-llama3-8b-instruct
  
  # Voice/STT (🆕)
  voice:
    stt_persian: whisper-persian-v4   # WER 8.73%
    audio: Qwen2-Audio-7B-Instruct
```

---

## 🔄 9) نحوه لود مدل‌ها در Ollama

برای استفاده از فایل‌های GGUF محلی:

### روش ۱: ایجاد Modelfile

```bash
# برای qwen3-7b
cat > Modelfile.qwen3-7b << 'EOF'
FROM E:/Programs/.ollama/models/qwen3-7b-instruct-q4_k_m.gguf
PARAMETER temperature 0.7
PARAMETER num_predict 2000
EOF

ollama create qwen3-7b -f Modelfile.qwen3-7b
```

### روش ۲: برای VLM با mmproj

```bash
# برای Qwen3-VL
cat > Modelfile.qwen3-vl << 'EOF'
FROM E:/Programs/.ollama/models/Qwen3-VL-4B-Thinking-Qwen3VL-4B-Thinking-Q4_K_M.gguf
PARAMETER temperature 0.1
EOF

ollama create qwen3-vl -f Modelfile.qwen3-vl
```

### روش ۳: اسکریپت خودکار

```python
# scripts/setup_ollama_models.py
import subprocess
from pathlib import Path

MODELS_PATH = Path("E:/Programs/.ollama/models")

MODELS = {
    "aria-brain": "qwen3-7b-instruct-q4_k_m.gguf",
    "aria-brain-persian": "DeepSeek-R1-Distill-Llama-8B-Persian .gguf",
    "aria-eye": "Qwen3-VL-4B-Thinking-Qwen3VL-4B-Thinking-Q4_K_M.gguf",
    "aria-coder": "qwen2.5-coder-7b-instruct-q4_k_m.gguf",
}

for name, file in MODELS.items():
    modelfile = f"FROM {MODELS_PATH / file}\n"
    with open(f"Modelfile.{name}", "w") as f:
        f.write(modelfile)
    subprocess.run(["ollama", "create", name, "-f", f"Modelfile.{name}"])
    print(f"Created: {name}")
```

---

## 🧪 10) تست مدل‌ها

```bash
# تست Brain
ollama run qwen3-7b "What is 2+2? Think step by step."

# تست Eye (با تصویر)
ollama run qwen3-vl "Describe this image" --images screenshot.png

# تست Coder
ollama run qwen2.5-coder-7b "Write a Python function to sort a list"

# تست Persian (Aya)
ollama run aya-expanse-8b "سلام، حالت چطوره؟"

# تست Persian (Gemma)
ollama run gemma-3-4b-persian "سلام، حالت چطوره؟"

# تست STT (Python)
python -c "
from transformers import WhisperProcessor, WhisperForConditionalGeneration
processor = WhisperProcessor.from_pretrained('nezamisafa/whisper-persian-v4')
print('Whisper Persian loaded!')
"
```

---

## ⚠️ 11) نکات مهم

1. **مدل‌های safetensors**: نیاز به تبدیل به GGUF دارند برای Ollama
2. **VLM با mmproj**: هر دو فایل (مدل + mmproj) لازم است
3. **RAM**: همزمان فقط یک مدل بزرگ لود شود
4. **GPU**: اگر VRAM کافی نیست، از CPU استفاده کنید

---

## 📝 12) چک‌لیست آماده‌سازی

- [ ] ایجاد Modelfiles برای مدل‌های GGUF
- [ ] تست هر مدل با ollama run
- [ ] تنظیم config/llm.yaml
- [ ] تست embedding با Tooka-SBERT-V2-Large
- [ ] تست Aya Expanse برای فارسی
- [ ] تست Whisper Persian برای STT
- [ ] تبدیل safetensors به GGUF (اگر لازم است)

---

## 🆕 13) مدل‌های جدید اضافه شده (آپدیت ۱۴۰۴/۱۱/۱۳)

| مدل | کاربرد | فرمت | وضعیت |
|-----|--------|------|--------|
| `aya-expanse-8b` | Persian/Multilingual Chat | safetensors | ✅ موجود |
| `whisper-persian-v4` | Persian STT (WER 8.73%) | safetensors | ✅ موجود |
| `Tooka-SBERT-V2-Large` | Persian Embeddings | safetensors | ✅ موجود |
| `Qwen2-Audio-7B-Instruct` | Audio Understanding | GGUF | ✅ موجود |

---

## 🔧 14) راهنمای تبدیل و استفاده از مدل‌های safetensors

### 14.1 تبدیل Aya Expanse به GGUF (برای Ollama)

```bash
# 1. Clone llama.cpp
git clone https://github.com/ggerganov/llama.cpp.git
cd llama.cpp
pip install -r requirements.txt

# 2. تبدیل به GGUF
python convert_hf_to_gguf.py "E:/Programs/.ollama/models/aya-expanse-8b" \
    --outfile "E:/Programs/.ollama/models/aya-expanse-8b-Q4_K_M.gguf" \
    --outtype q4_k_m

# 3. ثبت در Ollama
cat > Modelfile.aria-persian-chat << 'EOF'
FROM E:/Programs/.ollama/models/aya-expanse-8b-Q4_K_M.gguf
PARAMETER temperature 0.8
SYSTEM "You are a helpful assistant fluent in Persian."
EOF
ollama create aria-persian-chat -f Modelfile.aria-persian-chat

# 4. تست
ollama run aria-persian-chat "سلام، چطوری؟"
```

### 14.2 استفاده از Whisper Persian (بدون Ollama)

```python
# این مدل با Ollama کار نمی‌کند!
# باید با transformers استفاده شود

from transformers import WhisperProcessor, WhisperForConditionalGeneration
import torch
import librosa

# بارگذاری مدل
processor = WhisperProcessor.from_pretrained("nezamisafa/whisper-persian-v4")
model = WhisperForConditionalGeneration.from_pretrained("nezamisafa/whisper-persian-v4")

# GPU (اگر موجود است)
if torch.cuda.is_available():
    model = model.to("cuda")

# تبدیل صدا به متن
def transcribe(audio_path: str) -> str:
    audio, sr = librosa.load(audio_path, sr=16000)
    inputs = processor(audio, sampling_rate=16000, return_tensors="pt")
    
    if torch.cuda.is_available():
        inputs = inputs.to("cuda")
    
    generated_ids = model.generate(inputs["input_features"])
    return processor.batch_decode(generated_ids, skip_special_tokens=True)[0]

# استفاده
text = transcribe("voice.wav")
print(text)  # خروجی فارسی
```

**پکیج‌های لازم:**
```bash
pip install transformers>=4.36.0 torch librosa soundfile
```

### 14.3 استفاده از Tooka-SBERT-V2-Large (بدون Ollama)

```python
# این مدل با Ollama کار نمی‌کند!
# باید با sentence-transformers استفاده شود

from sentence_transformers import SentenceTransformer

# بارگذاری مدل
model = SentenceTransformer("PartAI/Tooka-SBERT-V2-Large")

# تولید embedding
texts = ["متن فارسی اول", "متن فارسی دوم"]
embeddings = model.encode(texts)

print(f"Shape: {embeddings.shape}")  # [2, 1024]

# محاسبه شباهت
from sentence_transformers.util import cos_sim
similarity = cos_sim(embeddings[0], embeddings[1])
print(f"Similarity: {similarity.item():.4f}")
```

**پکیج‌های لازم:**
```bash
pip install sentence-transformers>=2.2.0
```

---

## 📋 15) خلاصه فرمت مدل‌ها

| مدل | فرمت | نحوه استفاده |
|-----|------|-------------|
| `qwen3-7b-instruct` | GGUF | ✅ Ollama |
| `aya-expanse-8b` | safetensors | ⚠️ تبدیل به GGUF یا transformers |
| `DeepSeek-R1-Persian` | GGUF | ✅ Ollama |
| `Qwen3-VL-4B-Thinking` | GGUF | ✅ Ollama |
| `qwen2.5-coder-7b` | GGUF | ✅ Ollama |
| `Tooka-SBERT-V2-Large` | safetensors | ⚠️ sentence-transformers (نه Ollama) |
| `whisper-persian-v4` | safetensors | ⚠️ transformers (نه Ollama) |
| `Qwen2-Audio-7B` | GGUF | ✅ Ollama |
| `gemma-3-4b-persian` | GGUF | ✅ Ollama |
