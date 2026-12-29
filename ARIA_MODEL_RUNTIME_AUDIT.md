# ARIA Model Runtime Audit

- Audit timestamp: `2026-06-06T13:35:55Z`
- Repository: `D:\Projects\ARIA`
- Local model storage inspected: `E:\Programs\.ollama\models`
- Audit mode: read-only discovery; no downloads, model generation benchmark, deletion, or alias rebuild

## 1. Executive Verdict

**Verdict: `MIXED_OLLAMA_AND_DIRECT_LOCAL_RUNTIME`**

ARIA's primary text and vision runtime is Ollama at `http://localhost:11434`.
Brain, Persian, reasoning, coder, ML-role text generation, and Eye calls all
flow through `OllamaClient`. Embeddings and Persian speech-to-text use separate
Python loaders (`sentence-transformers` and Hugging Face Transformers), not
Ollama.

The live Ollama service is running and healthy for registry-level checks:

- Ollama version: `0.17.0`
- Registry models: `16`
- Loaded models at audit time: none (`ollama ps` was empty)
- Fast ARIA health check: `healthy`
- Required configured aliases missing: none

The configured path `E:\Programs\.ollama\models` is used in two different ways:

1. **Ollama indirectly:** runtime LLM/VLM calls use model names and the Ollama
   HTTP API. Ollama resolves those names to blobs under this directory.
2. **Inventory only for most loose model files:** ARIA's embedding and STT
   loaders use Hugging Face repository IDs and the Hugging Face cache under
   `C:\Users\paran\.cache\huggingface\hub`; they do not point to the loose
   safetensor files stored under the Ollama directory.

Critical runtime findings:

- `aria-brain`, `aria-persian-chat`, and `aria-brain-persian` currently share
  the exact same `qwen2.5:7b` model blob.
- `aria-reasoning` matches the `deepseek-r1:7b` blob.
- `aria-coder` matches the `qwen2.5-coder:7b` blob.
- `aria-eye` matches the `gemma3:4b` blob, not the Qwen3-VL model named in
  older runtime documentation.
- `aria-audio` is selected by legacy environment configuration but is not
  registered in Ollama.
- The controlled Python.org demo bypasses Brain planning inference, reasoner
  inference, semantic memory lookup, and advisory semantic policy lookup. It
  therefore does not prove those model paths.

## 2. Runtime Model Loading Summary

| Capability | Role | Current model name | Runtime provider | Source path | Confirmed by | Status |
|---|---|---|---|---|---|---|
| Brain planning | `brain` | `aria-brain` | Ollama `/api/chat` | Ollama blob under `E:\Programs\.ollama\models\blobs`; identical to `qwen2.5:7b` | `config/llm.yaml`, `OllamaClient`, `/api/show` | **Active generally; bypassed by controlled demo planner** |
| Reasoner | Routed Brain role | Usually `aria-brain`; Persian planning selects `aria-brain-persian` | Ollama `/api/chat` through adaptive router and scoped cache | Ollama blobs under the configured store | `reasoner.py`, `router.py`, `/api/show` | **Active generally; deterministic passthrough in controlled demo** |
| Dedicated reasoning fallback | `brain_persian_reasoning` fallback | `aria-reasoning` | Ollama | Same blob as `deepseek-r1:7b` | `config/llm.yaml`, `/api/show` digest | **Registered fallback, not primary role model** |
| Teacher | Teacher adapter | No local model alias | Deterministic stub by default | N/A | `teacher_judge/pipeline.py`, `StubTeacherAdapter` | **Scaffold/integration path; no Ollama teacher model** |
| Judge | Judge adapter | No local model alias by default; optional `Qwen/Qwen3.5-397B-A17B` | Stub by default; Together only with `ARIA_TJ_REAL_CONNECTOR=1` | External API when explicitly enabled | `TogetherJudgeAdapter`, pipeline selection | **Stub/fail-closed by default; not local model runtime** |
| Persian chat/user-facing Persian | `brain_persian` | `aria-persian-chat` | Ollama | Same live blob as `qwen2.5:7b` | config, environment role override, `/api/show` | **Registered and routed; not Aya despite older docs** |
| Persian reasoning | `brain_persian_reasoning` | `aria-brain-persian` | Ollama | Same live blob as `qwen2.5:7b` | config, `/api/show` | **Registered and routed; dedicated DeepSeek alias is only fallback** |
| Code understanding/generation | `coder` | `aria-coder` | Ollama | Same live blob as `qwen2.5-coder:7b` | config, executor/playbook call sites, `/api/show` | **Active where Coder role is invoked** |
| ML text justification/classification | `ml` | Falls back to `aria-brain` | Ollama | `qwen2.5:7b` Ollama blob | `_get_model(ModelRole.ML)` runtime resolution | **Active text-generation fallback; no dedicated ML alias** |
| Eye/VLM | `eye` | `aria-eye` | Ollama multimodal chat | Same live blob as `gemma3:4b` | `eye/vlm.py`, config, `/api/show` | **Active on vision fallback; not used for DOM-only controlled extraction** |
| Persian/Arabic OCR | Eye model override | `aria-eye` | Ollama multimodal chat | Same `gemma3:4b` blob | `config/eye.yaml`, `VLMAnalyzer.extract_text` | **Wired, but no specialized OCR alias configured** |
| Direct OCR models | None in active runtime | `deepseek-ocr-*`, Qwen3-VL Persian OCR files | No active loader found | Loose safetensors under `E:\Programs\.ollama\models` | Disk inventory and code search | **Downloaded/inventory only** |
| Persian STT | Separate voice subsystem | `nezamisafa/whisper-persian-v4` | Hugging Face Transformers | HF cache; configured by repository ID | `voice/stt.py`, `config/voice.yaml` | **Code-wired, lazy, startup warmup disabled; load not proven in this audit** |
| Fast STT alternative | Separate voice subsystem | `large-v3` | `faster-whisper` | Hugging Face/faster-whisper cache | `FastPersianSTT` | **Optional code path, not the singleton default** |
| Audio understanding | `audio` | Runtime resolves to `aria-audio` through `.env` legacy role | Ollama if called | Alias absent | settings resolution and `/api/show` 404 | **Broken/unavailable if routed** |
| Embedding | Memory embedder | `PartAI/Tooka-SBERT-V2-Large` | `sentence-transformers` | Complete HF cache snapshot under user profile | `memory/embedder.py`, cache inventory | **Code-wired and cached; lazy, startup warmup disabled** |
| Embedding fallback | Memory embedder | `PartAI/Tooka-SBERT` | `sentence-transformers` | HF/cache resolution | `PersianEmbedder.load` | **Configured fallback; availability not exercised** |
| Reranker | None | None | None | None | repository search | **Not implemented/configured as a distinct runtime** |

### Runtime call chain

The primary LLM/VLM call chain is:

```text
Planner / Reasoner / Executor / Eye / Matching / Learning
    -> get_llm_client()
    -> provider from active settings
    -> OllamaClient
    -> ollama.AsyncClient.chat()
       or guarded raw HTTP fallback POST /api/chat
    -> http://localhost:11434
```

`OllamaClient` applies role-to-model mapping, ordered fallback models,
resource admission, bounded retries, a circuit breaker, and optional
`keep_alive`.

The adaptive router chooses a role and candidate model list. It persists
selection feedback in `data/llm/adaptive_router_state.json`; this is routing
state, not a model binary directory.

### Controlled demo bypass

For exact allowlisted controlled demo goals in
`src/aria/core/brain/controlled_demo.py`:

- Planner builds a two-step deterministic `web.navigate` + `web.extract` plan.
- Cross-session semantic retrieval is skipped.
- Reasoner returns deterministic `execute_next` without calling an LLM.
- Advisory semantic policy lookup is skipped for the controlled steps.
- BrowserAdapter/Hand execution and evidence verification remain real.
- DOM extraction does not require `aria-eye` unless another failure path
  explicitly invokes Eye.

Consequently, successful Phase 66-72 Python.org runs validate browser, Hand,
HITL, persistence, and evidence behavior, but not Brain, reasoner, Eye, or
embedding model quality.

## 3. Ollama Registry Results

### Service and environment

| Check | Result |
|---|---|
| `ollama --version` | `0.17.0` |
| Ollama process | Running from `C:\Users\paran\AppData\Local\Programs\Ollama\ollama.exe` |
| `OLLAMA_MODELS` user variable | Not set |
| `OLLAMA_MODELS` machine variable | Not set |
| Current shell `OLLAMA_MODELS` | Not set |
| ARIA config path | `E:/Programs/.ollama/models` |
| Startup script path | Sets `OLLAMA_MODELS=E:\Programs\.ollama\models` before restarting Ollama |
| Docker ownership | None; `docker-compose.yml` does not define an Ollama service |

The running service demonstrably uses the `E:` store because `/api/show`
Modelfiles resolve their `FROM` lines to
`E:\Programs\.ollama\models\blobs\sha256-*`. The path is not currently
established by a global environment variable; reproducibility depends on
starting Ollama through the ARIA startup/optimization scripts or equivalent
service configuration.

### `ollama list` and `/api/tags`

Both interfaces returned the same 16 registered models:

| Model | Approx. size | Runtime metadata |
|---|---:|---|
| `aria-reasoning:latest` | 4.7 GB | Qwen2 family, 7.6B, Q4_K_M |
| `qwen3-vl:4b` | 3.3 GB | Qwen3-VL family |
| `deepseek-r1:7b` | 4.7 GB | Qwen2-family distill, 7.6B, Q4_K_M |
| `qwen3:8b` | 5.2 GB | Qwen3, 8.2B, Q4_K_M |
| `aria-brain:latest` | 4.7 GB | Qwen2 family, 7.6B, Q4_K_M |
| `aria-coder:latest` | 4.7 GB | Qwen2 family, 7.6B, Q4_K_M |
| `aria-persian-chat:latest` | 4.7 GB | Qwen2 family, 7.6B, Q4_K_M |
| `aria-brain-persian:latest` | 4.7 GB | Qwen2 family, 7.6B, Q4_K_M |
| `aria-eye:latest` | 3.3 GB | Gemma3, 4.3B, Q4_K_M |
| `aya-expanse:8b` | 5.1 GB | Command-R family, 8.0B, Q4_K_M |
| `qwen3:4b` | 2.5 GB | Qwen3 |
| `qwen2.5-coder:7b` | 4.7 GB | Qwen2 family, 7.6B, Q4_K_M |
| `gemma3:4b` | 3.3 GB | Gemma3, 4.3B, Q4_K_M |
| `qwen2.5:7b` | 4.7 GB | Qwen2 family, 7.6B, Q4_K_M |
| `qwen2.5vl:3b` | 3.2 GB | Qwen2.5-VL |
| `aria-persian:latest` | 4.1 GB | Registered historical alias |

`aria-audio` was not present.

### `ollama ps`

No models were loaded at audit time:

```text
NAME    ID    SIZE    PROCESSOR    CONTEXT    UNTIL
```

This means registry presence was confirmed, but no latency, VRAM residency, or
generation-quality conclusion can be drawn from `ollama ps`.

### `/api/show` alias resolution

| ARIA alias | Live base blob matches | Family / size / quantization | Result |
|---|---|---|---|
| `aria-brain` | `qwen2.5:7b` | Qwen2, 7.6B, Q4_K_M | Present |
| `aria-persian-chat` | `qwen2.5:7b` | Qwen2, 7.6B, Q4_K_M | Present |
| `aria-brain-persian` | `qwen2.5:7b` | Qwen2, 7.6B, Q4_K_M | Present |
| `aria-reasoning` | `deepseek-r1:7b` | Qwen2-family distill, 7.6B, Q4_K_M | Present |
| `aria-coder` | `qwen2.5-coder:7b` | Qwen2, 7.6B, Q4_K_M | Present |
| `aria-eye` | `gemma3:4b` | Gemma3, 4.3B, Q4_K_M | Present |
| `aria-audio` | None | N/A | Missing, `/api/show` returned 404 |

The checked-in `config/ollama/Modelfile.*` files agree with the live blob
matches. Older documents describing `aria-brain` as Qwen3, Persian chat as Aya,
or Eye as Qwen3-VL do not describe the current aliases.

## 4. Direct Local Loader Results

### Confirmed direct Python loaders

#### Embedding

`src/aria/core/memory/embedder.py` lazily loads:

```python
SentenceTransformer("PartAI/Tooka-SBERT-V2-Large", device=device)
```

It uses GPU when available, optional FP16, normalized embeddings, and an
in-process cache capped at 1,000 entries. A complete Hugging Face snapshot was
found at:

```text
C:\Users\paran\.cache\huggingface\hub\
  models--PartAI--Tooka-SBERT-V2-Large\snapshots\b59682...
```

The loose copy at
`E:\Programs\.ollama\models\tooka-sbert-v2-large` contains only a safetensor and
report, and is not referenced by this loader.

#### Persian STT

`src/aria/core/voice/stt.py` lazily loads:

```python
WhisperProcessor.from_pretrained("nezamisafa/whisper-persian-v4")
WhisperForConditionalGeneration.from_pretrained(
    "nezamisafa/whisper-persian-v4"
)
```

The Hugging Face snapshot contains tokenizer/config/index files, but the model
weight shards were not present in the snapshot and two cache blobs were marked
`.incomplete`. The loose `E:` folder contains two large safetensor shards, but
the runtime loader does not point to that folder. Operational STT loading is
therefore **not proven** and may attempt network completion if invoked.

`FastPersianSTT` is a separate optional loader using
`faster_whisper.WhisperModel("large-v3")`; it is not returned by the default
`get_stt()` singleton.

### Not found as active runtime loaders

| Technology/artifact | Finding |
|---|---|
| Direct GGUF loader | No ARIA runtime use of `llama_cpp.Llama` or equivalent found |
| llama.cpp Python binding | Not found |
| vLLM inference server/client | Not found in runtime; `vllm` appears only as QLoRA promotion metadata/default |
| TGI/text-generation-inference | Not found |
| LM Studio | Not found |
| Generic `AutoModel`/`AutoTokenizer` LLM loader | Not found in active ARIA inference paths |
| Direct safetensor Brain/Eye/Coder loader | Not found |
| Dedicated reranker/CrossEncoder | Not found |
| Direct DeepSeek OCR loader | Not found |

The many GGUF and safetensor folders under `E:` are therefore not automatically
usable by ARIA. A model is runtime-usable only when it is either registered in
Ollama under a configured name or referenced by an implemented direct loader.

## 5. Current Model Directory Inventory

The directory contains approximately `186.08 GiB` across `173` files. This
includes both the Ollama content-addressed registry and separately downloaded
model files, so apparent sizes include distinct copies and formats.

### Ollama registry

- `blobs\`: approximately 38 GiB of content-addressed runtime blobs.
- `manifests\`: manifests for ARIA aliases and base models.
- Registered manifest families include `aria-*`, Aya, DeepSeek-R1, Gemma3,
  Qwen2.5, Qwen2.5-Coder, Qwen2.5-VL, Qwen3, and Qwen3-VL.

### Text/reasoning/Persian files outside the registry

- Aya Expanse 8B safetensors
- DeepSeek-R1-Distill-Llama-8B-Persian GGUF
- Dorna and Dorna2 models
- Gemma 3 Persian variants
- PersianMind
- Phi-4 Mini Reasoning
- Qwen2.5 and Qwen3 instruct/thinking variants
- Persian Qwen3 and Zhaav Gemma variants

### Code models

- Qwen2.5-Coder 7B GGUF
- Hemlock-Coder 7B GGUF
- Qwen3 4B MiniMax coder GGUF variants

### Vision/OCR models

- Qwen3-VL 4B Thinking GGUF plus multimodal projector
- Qwen3-VL 2B Persian/Arabic OCR safetensors
- Ministral 3B reasoning/VLM GGUF plus multimodal projector
- DeepSeek OCR and DeepSeek OCR Persian safetensors

### Embedding/audio

- Tooka-SBERT and Tooka-SBERT-V2-Large safetensors
- Whisper Persian v4 shards
- Qwen2-Audio 7B GGUF

### Incomplete loose model sets

- `qwen3-4b-instruct-2507` has shards 1 and 2 of 3, with shard 3 absent.
- `qwen3-4b-thinking-2507` has only shard 3 plus tokenizer data.
- The loose embedding folders lack the full sentence-transformers metadata.
- The loose Whisper folder has weight shards but is not a complete
  `from_pretrained()` directory and is not the configured loader path.

These incomplete or unregistered folders must not be included in a benchmark
merely because files exist.

## 6. Gaps / Stale References

### Runtime/config gaps

1. **Missing audio alias:** active settings resolve `ModelRole.AUDIO` to
   `aria-audio`, but that alias is absent from Ollama.
2. **No dedicated ML model:** `ModelRole.ML` resolves to the global
   `aria-brain` fallback because `ollama.models.ml` and
   `ollama.models.embedding` are null.
3. **No distinct OCR model:** Persian OCR is configured to reuse `aria-eye`.
4. **STT path mismatch:** the implemented loader uses a Hugging Face ID, not
   the loose local files under `E:`; the HF cache weights appear incomplete.
5. **Path reproducibility:** no user, machine, or process-level
   `OLLAMA_MODELS` variable was set during the audit. The correct path is
   applied by `scripts/start_aria.ps1` and `config/ollama/optimize.ps1`.
6. **Startup model pressure:** normal API startup schedules non-blocking warmup
   for five Ollama aliases:
   `aria-brain`, `aria-brain-persian`, `aria-persian-chat`, `aria-coder`,
   `aria-eye`. Embedding and STT warmup are disabled.
7. **Readiness mismatch:** full `check_ollama()` actively probes only Brain and
   Eye. A Brain cold-start timeout is classified as degraded/warming-up even
   for controlled demo workflows that bypass Brain inference.
8. **Resource guard sensitivity:** Ollama calls are fail-closed when required
   CPU/GPU telemetry is unavailable or above configured limits.

### Stale model identity documentation

- `Docs/English/runtime-models.md` and related Persian/phase documents identify
  `aria-brain` as Qwen3, `aria-persian-chat` as Aya, and `aria-eye` as
  Qwen3-VL. Live aliases are Qwen2.5 7B, Qwen2.5 7B, and Gemma3 4B.
- `Docs/English/deployment-guide.md` describes a `workfinder-ollama` Docker
  container, but current `docker-compose.yml` has no Ollama service.
- `data/models/registry.json` contains only test-style `model-a` and `model-b`;
  it is not synchronized with Ollama and must not be used as runtime truth.
- `Docs/ops/phase10_load_soak_execution.md` still uses
  `D:\Projects\WorkFinder`.
- Historical QA artifacts contain many old absolute WorkFinder paths. They are
  evidence history, not current executable configuration.
- Phase documents contain conceptual `models/` source-tree directories. No
  project-local model-weight directory is used by the current inference stack.
- `data/llm/adaptive_router_state.json` is a routing feedback path, not model
  storage.
- `config/qlora.yaml` names `vllm` as a default promotion provider, but no
  active vLLM inference runtime was found.

### Security observation

The local `.env` contains a plaintext external-provider credential. Its value
is intentionally omitted from this report. It should be rotated and moved to
an appropriate secret store before enabling the optional real Teacher/Judge
connector.

## 7. Benchmark Implications

### Benchmark through Ollama names

The first benchmark should use the Ollama API and exact registered names:

- General Brain: `aria-brain`
- Dedicated reasoning comparison: `aria-reasoning`
- Persian routed alias: `aria-persian-chat`
- Persian reasoning primary: `aria-brain-persian`
- Code: `aria-coder`
- Vision: `aria-eye`

Include relevant registered fallbacks as separate candidates, not as assumed
alias identities:

- `qwen3:8b`
- `deepseek-r1:7b`
- `aya-expanse:8b`
- `qwen3-vl:4b`
- `gemma3:4b`

Because three ARIA aliases share one blob, benchmarking all three on identical
prompts measures system-prompt and option differences, not three independent
base models.

### Benchmark through direct Python loaders

Run separate suites only for code-wired direct loaders:

- Embedding: `PartAI/Tooka-SBERT-V2-Large` through
  `sentence-transformers`, including dimensions, normalization, retrieval
  quality, latency, and cache behavior.
- STT: `nezamisafa/whisper-persian-v4` through Transformers only after an
  offline/local-files-only preflight proves all required weight shards exist.
- Optional faster STT: benchmark separately only if ARIA will actually select
  `FastPersianSTT`.

Do not benchmark the loose `E:` direct files by path until an ARIA loader or
explicit benchmark adapter supports them.

### Separate benchmark families

1. General planning/reasoning and structured output
2. Persian response and Persian reasoning
3. Code generation/extraction
4. VLM and OCR with image inputs
5. Embedding/retrieval
6. STT/audio

The benchmark harness should record:

- requested role and selected model
- primary/fallback model actually used
- cold and warm latency
- token throughput
- resource-guard outcome
- Ollama digest
- prompt/options/system-template fingerprint
- success/quality metrics
- whether the test used a deterministic bypass

No model should be inferred as production-ready solely from presence in
`E:\Programs\.ollama\models`.

## 8. Recommended Next Step

**`Proceed to Ollama-Based Model Benchmark`**

The Ollama runtime and all configured LLM/VLM aliases required by current
Brain/Coder/Eye startup are present. Begin with an Ollama-name benchmark that
captures alias digests and explicitly excludes the controlled-demo deterministic
bypass.

Before audio benchmarking, fix or deliberately disable the missing
`aria-audio` role. Before STT benchmarking, prove the Transformers snapshot is
complete without allowing a network download. Direct-file benchmark adapters
for the other loose GGUF/safetensor models should be a separate, explicitly
scoped phase.

## Direct Answers to Required Questions

1. **Does ARIA call Ollama at runtime?** Yes.
2. **Which path calls Ollama?** `get_llm_client()` creates `OllamaClient`,
   which calls the Ollama SDK or guarded `POST /api/chat`.
3. **Which roles exist?** Brain, Persian Brain, Persian reasoning Brain, Eye,
   Coder, ML, and Audio. Teacher/Judge use a separate adapter system.
4. **Which names map to roles?** Brain=`aria-brain`; Persian=`aria-persian-chat`;
   Persian reasoning=`aria-brain-persian`; Eye=`aria-eye`; Coder=`aria-coder`;
   ML=`aria-brain` fallback; Audio=`aria-audio` through legacy environment
   override.
5. **Are the historical aliases present?** All requested aliases except
   `aria-audio` are present.
6. **Does ARIA load local files directly?** Yes for embeddings and STT through
   Python model libraries; no direct GGUF/llama.cpp/vLLM/TGI runtime was found.
7. **How is `E:` used?** Directly by the Ollama service and startup scripts,
   indirectly by ARIA's Ollama HTTP calls; not by the current embedding/STT
   loader arguments.
8. **What is warmed/probed?** Startup warmup resolves five aliases. Full
   readiness probes Brain and Eye, while fast readiness checks registration.
9. **Real versus documentation-only?** Live Ollama aliases and direct
   embedding/STT code are real runtime paths; many loose models and older alias
   identities are inventory/docs only.
10. **What does the controlled demo bypass?** Brain planning inference,
    reasoner inference, semantic retrieval, semantic policy lookup, and
    normally Eye.
11. **Are stale paths present?** Yes: old WorkFinder paths, obsolete Docker
    Ollama instructions, conceptual project-local model directories, stale
    model identities, and a test-only internal registry.
12. **How should models be benchmarked?** Registered LLM/VLM aliases through
    Ollama names; embedding/STT through their actual Python loaders; no direct
    path benchmark for unregistered or unimplemented loose files.

## Tests / Commands

### Read-only runtime checks

```powershell
ollama --version
ollama list
ollama ps

[Environment]::GetEnvironmentVariable("OLLAMA_MODELS", "User")
[Environment]::GetEnvironmentVariable("OLLAMA_MODELS", "Machine")
$env:OLLAMA_MODELS

Invoke-RestMethod http://localhost:11434/api/tags
Invoke-RestMethod -Method Post http://localhost:11434/api/show `
  -ContentType application/json -Body '{"model":"aria-brain"}'

Get-ChildItem -Path "E:\Programs\.ollama\models" -Force
Get-ChildItem -Path "E:\Programs\.ollama\models" -Recurse -File
```

### Runtime-resolution checks

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
.\.venv\Scripts\python.exe -  # inspected active settings, role mappings, fallbacks, and warmup targets
```

Results:

- Provider: `ollama`
- Base URL: `http://localhost:11434`
- Configured model path: `E:/Programs/.ollama/models`
- Warmup models:
  `aria-brain`, `aria-brain-persian`, `aria-persian-chat`, `aria-coder`,
  `aria-eye`
- Startup warmup enabled and non-blocking
- Embedding warmup disabled
- STT warmup disabled

### Tests

```powershell
.\.venv\Scripts\python.exe -m pytest `
  tests/unit/test_llm_client.py `
  tests/unit/test_ollama_client_fallback.py `
  tests/unit/test_ollama_response_parsing.py `
  tests/unit/test_llm_warmup_startup.py -q
```

Result: `30 passed`.

```powershell
.\.venv\Scripts\python.exe -m pytest `
  tests/unit/test_embedder.py `
  tests/unit/test_vlm.py -q
```

Result: `12 passed`.

ARIA fast Ollama health check result:

```text
status=healthy
registered_models=16
required_models=5
missing_models=[]
```

No generation benchmark, direct model load, model download, alias creation,
model deletion, or model-file mutation was performed.
