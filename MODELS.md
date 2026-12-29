# 🤖 LLM Models Setup Guide

> **Important:** LLM model files are **not included** in this repository due to their large size (several GB each). You need to download them separately.

---

## 📋 Quick Start

1. **Install Ollama** (if not already installed):
   ```bash
   # Windows (PowerShell)
   winget install Ollama.Ollama
   
   # macOS
   brew install ollama
   
   # Linux
   curl -fsSL https://ollama.com/install.sh | sh
   ```

2. **Download required models** using the links below or the automated script.

3. **Configure model paths** in your `.env` file:
   ```bash
   OLLAMA_MODELS_PATH=E:/Programs/.ollama/models  # Windows
   # or
   OLLAMA_MODELS_PATH=~/.ollama/models  # Linux/macOS
   ```

---

## 🧠 Required Models

### Core Models (MVP - Minimum Required)

| Component | Model | Size | Download Source | Status |
|-----------|-------|------|-----------------|--------|
| **Brain** | `qwen3-7b-instruct-q4_k_m` | ~4.5 GB | [HuggingFace](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct) or [Ollama](https://ollama.com/library/qwen2.5:7b) | ✅ Required |
| **Eye** | `Qwen3-VL-4B-Thinking` | ~3 GB | [HuggingFace](https://huggingface.co/Qwen/Qwen3-VL-4B-Thinking) | ✅ Required |
| **Embedding** | `Tooka-SBERT-V2-Large` | ~400 MB | [HuggingFace](https://huggingface.co/PartAI/Tooka-SBERT-V2-Large) | ✅ Required |

### Optional Models (Enhanced Features)

| Component | Model | Size | Download Source | Use Case |
|-----------|-------|------|-----------------|----------|
| **Brain (Persian)** | `aya-expanse-8b` | ~5.5 GB | [HuggingFace](https://huggingface.co/CohereForAI/aya-expanse-8b) | Persian chat/cover letters |
| **Eye (OCR Persian)** | `Qwen3-VL-2B-Persian-Arabic-Ocr` | ~2 GB | [HuggingFace](https://huggingface.co/mohajesmaeili/Qwen3-VL-2B-Persian-Arabic-Ocr-v1.0) | Persian text extraction |
| **Coder** | `qwen2.5-coder-7b-instruct` | ~4.5 GB | [HuggingFace](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct) | Code generation |
| **STT (Persian)** | `whisper-persian-v4` | ~1.5 GB | [HuggingFace](https://huggingface.co/nezamisafa/whisper-persian-v4) | Speech-to-text (Persian) |

---

## 📥 Download Methods

### Method 1: Using Ollama (Recommended for GGUF models)

```bash
# Core models
ollama pull qwen2.5:7b
ollama pull qwen2.5-coder:7b

# Note: Vision models (Qwen3-VL) may need manual download from HuggingFace
```

### Method 2: Direct Download from HuggingFace

#### For GGUF models:
1. Visit the model page on HuggingFace
2. Go to "Files and versions" tab
3. Download the `.gguf` file (usually Q4_K_M quantization)
4. Place it in your Ollama models directory:
   ```bash
   # Windows
   E:\Programs\.ollama\models\
   
   # Linux/macOS
   ~/.ollama/models/
   ```

#### For safetensors models (need conversion):
1. Download from HuggingFace
2. Convert to GGUF using `llama.cpp`:
   ```bash
   git clone https://github.com/ggerganov/llama.cpp.git
   cd llama.cpp
   pip install -r requirements.txt
   
   python convert_hf_to_gguf.py <model_path> \
       --outfile <output_path>.gguf \
       --outtype q4_k_m
   ```

### Method 3: Automated Download Script

We provide a Python script to automate model downloads:

```bash
# Install required dependencies
pip install huggingface-hub sentence-transformers

# Run the download script
python scripts/download_models.py --models core
# or
python scripts/download_models.py --models all
```

See `scripts/download_models.py` for details.

---

## 🔧 Model Configuration

After downloading models, configure them in `config/llm.yaml`:

```yaml
llm:
  provider: ollama
  base_url: http://localhost:11434
  models_path: "E:/Programs/.ollama/models"  # or ~/.ollama/models
  
  brain:
    primary: qwen3-7b-instruct-q4_k_m
    # ... other settings
```

For detailed configuration, see [Docs/English/llm-models.md](Docs/English/llm-models.md).

---

## ✅ Verification

Test that models are correctly installed:

```bash
# Test Brain model
ollama run qwen2.5:7b "What is 2+2? Think step by step."

# Test Vision model (if downloaded)
ollama run qwen3-vl "Describe this image" --images screenshot.png

# Test Embedding model (Python)
python -c "
from sentence_transformers import SentenceTransformer
model = SentenceTransformer('PartAI/Tooka-SBERT-V2-Large')
print('Embedding model loaded successfully!')
"
```

---

## 📚 Detailed Documentation

For comprehensive model information, including:
- Model specifications and capabilities
- Performance benchmarks
- Usage examples
- Troubleshooting

See: **[Docs/English/llm-models.md](Docs/English/llm-models.md)**

For model management strategies (loading, unloading, VRAM optimization):
See: **[Docs/English/model-management-strategy.md](Docs/English/model-management-strategy.md)**

---

## ⚠️ Important Notes

1. **Storage Requirements**: 
   - Core models: ~8 GB
   - All models: ~20+ GB
   - Ensure sufficient disk space

2. **RAM/VRAM Requirements**:
   - Minimum: 8 GB RAM
   - Recommended: 16 GB RAM + 8 GB VRAM (GPU)
   - See [Docs/English/model-management-strategy.md](Docs/English/model-management-strategy.md) for optimization tips

3. **Model Formats**:
   - **GGUF**: Ready for Ollama, no conversion needed
   - **safetensors**: Need conversion to GGUF for Ollama
   - **PyTorch (.pt/.pth)**: Use with transformers library directly

4. **License Compliance**: 
   - Check each model's license before commercial use
   - Some models may have usage restrictions

---

## 🆘 Troubleshooting

### Model not found
- Check `OLLAMA_MODELS_PATH` in `.env`
- Verify model files are in the correct directory
- Ensure file names match configuration

### Out of Memory (OOM)
- Use smaller quantization (Q4 instead of Q8)
- Reduce context window size
- See [model-management-strategy.md](Docs/English/model-management-strategy.md) for VRAM optimization

### Download fails
- Check internet connection
- Verify HuggingFace access (may need login)
- Try downloading manually from browser

---

## 📝 Model File Structure

After setup, your models directory should look like:

```
.ollama/models/
├── qwen3-7b-instruct-q4_k_m.gguf          # Brain
├── Qwen3-VL-4B-Thinking-Q4_K_M.gguf       # Eye
├── Qwen3-VL-4B-Thinking-mmproj-F16.gguf   # Eye (mmproj)
├── qwen2.5-coder-7b-instruct-q4_k_m.gguf  # Coder (optional)
└── aya-expanse-8b-Q4_K_M.gguf             # Persian Brain (optional)
```

---

**Last Updated**: 2026-02-04  
**For questions or issues**: Open an issue on GitHub
