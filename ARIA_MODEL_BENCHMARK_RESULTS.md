# ARIA Local Model Benchmark Results

## Executive Summary

**Benchmark verdict: `PARTIAL_PASS_GPU_PYTHON_BLOCKED_STT_BLOCKED`**

ARIA's 16 registered Ollama models were exercised individually against the
same deterministic English reasoning, Persian reasoning, Python repair, and
HTML comprehension prompts. The four multimodal models were also tested
against the same fixed 1024x640 English and Persian screenshots. The configured
Tooka embedding model ran successfully through ARIA's real Python loader.
Persian Whisper STT failed closed before inference because the offline
Hugging Face cache lacks both weight shards and no labeled English/Persian
audio fixtures exist.

Key conclusions:

- **Brain/reasoning:** `qwen3:8b` was the only model to return the exact English
  answer in the required schema and ranked first at `62.5%`, but it was slow:
  `22,999.58 ms` average TTFT and `24,914.79 ms` average total runtime.
- **Persian reasoning:** no model passed the exact Persian arithmetic answer.
  Several returned valid Persian JSON and steps but an incorrect final answer.
  ARIA does not currently have a benchmark-qualified Persian reasoner.
- **Coder:** `aria-coder:latest` and `qwen2.5-coder:7b` both scored `100%`.
  Many general models also passed these two small tasks, so a larger executable
  coding suite is required before claiming model superiority.
- **Eye/VLM:** `qwen3-vl:4b` and `qwen2.5vl:3b` tied at `50%`. Qwen3-VL was
  about 10x faster (`17.2 s` versus `176.0 s` average), but failed the Persian
  screenshot. Qwen2.5-VL extracted more Persian fields but was too slow for
  ARIA's real-time target. The active `aria-eye` alias had one HTTP 500 and
  scored `25%`.
- **Embeddings:** `PartAI/Tooka-SBERT-V2-Large` passed the bilingual similarity
  separation check at `100%`, but the result is not GPU-qualified because the
  installed Torch build is CPU-only.
- **STT:** no transcription or WER result exists. `whisper-persian-v4` remains
  unqualified until its offline cache, labeled fixtures, and CUDA-capable
  runtime are available.
- **Evidence:** the final artifact verifier hashes every retained benchmark
  artifact and validates required result counts. See
  [verification.json](output/phase73/model_benchmark/20260606/verification.json).
- **Role isolation:** the harness unloaded each alias between runs, and the
  final `ollama ps` output was empty. No model remained resident after the
  benchmark.

No project runtime configuration, model alias, registry entry, or model file
was changed or removed.

### GPU Qualification Gate

GPU execution is mandatory for benchmark qualification:

- Ollama LLM/VLM rows are GPU-backed. GPU snapshots identify the NVIDIA
  GeForce RTX 2060 SUPER, and all rows show GPU activity. Ollama reported
  non-zero model VRAM for every model except `qwen2.5vl:3b`.
- `qwen2.5vl:3b` is provisionally GPU-backed by observed GPU utilization, but
  it is not VRAM-qualified because `/api/ps` did not expose a model allocation.
- Tooka embeddings are functionally scored but not benchmark-qualified because
  ARIA's Python environment uses `torch 2.10.0+cpu`.
- Whisper STT is not benchmark-qualified because inference did not run and no
  CUDA-capable Python runtime was available.

The overall benchmark cannot receive a full pass until embeddings and STT run
on GPU and Qwen2.5-VL produces reliable GPU residency evidence.

## Scope and Assumptions

- Benchmark date: `2026-06-06`
- Host GPU: NVIDIA GeForce RTX 2060 SUPER, 8192 MiB
- Ollama: `0.17.0`, local API `http://localhost:11434`
- Model store: `E:\Programs\.ollama\models`
- Python: `3.13.10`
- Determinism: Ollama `temperature=0`, `seed=73`, `think=false`
- Isolation: each Ollama alias was unloaded with `keep_alive=0` between model
  runs; final `/api/ps` was checked separately.
- Network policy: Python model loading used `HF_HUB_OFFLINE=1` and
  `TRANSFORMERS_OFFLINE=1`. The benchmark did not pull models.
- Latency is a single ordered pass and is affected by cold loading, OS page
  cache, and shared base blobs. It is suitable for screening, not capacity
  planning.
- Scores measure compliance with the defined fixtures, not broad model
  intelligence. Each capability needs a larger corpus before production
  selection.
- `data/models/registry.json` is not an inventory of the live runtime models;
  it contains only placeholder `model-a` and `model-b`. Runtime identity was
  taken from Ollama `/api/tags`, `/api/show`, ARIA config, and loader code.

## Benchmark Design

### Text tasks

| Task | Expected behavior | Scoring |
|---|---|---|
| English reasoning | Inventory calculation, exact answer `180`, JSON with at least two steps | 75% answer, 20% steps, 5% schema/language allowance |
| Persian reasoning | Production calculation, exact answer `162`, Persian JSON with at least two steps | 75% answer, 20% steps, 5% Persian script |
| Python repair | Fix `normalize_jobs` to filter empties, strip, lowercase, preserve order | Static AST checks; code was parsed but not executed |
| HTML comprehension | Extract action, method, required inputs, and submit text | Four exact structured-field checks |

### Vision tasks

All VLMs received the same corrected 1024x640 PNGs and prompt. Scoring used
four exact visible-field checks: title, heading, location, and the complete
button-label set.

- [English screenshot](output/phase73/model_benchmark/20260606/fixtures/vlm_english.png)
- [Persian screenshot](output/phase73/model_benchmark/20260606/fixtures/vlm_persian.png)
- [Ground truth](output/phase73/model_benchmark/20260606/fixtures/ground_truth.json)

The initial Persian fixture clipped one button. It was corrected before the
reported VLM slice was rerun; all four VLM rows and logs refer to the corrected
image.

### Performance and evidence

- TTFT: wall time from request start to first streamed response chunk.
- Total runtime: wall time through the terminal Ollama stream event.
- VRAM: Ollama `/api/ps` `size_vram`; this is runtime allocation, not an
  external power-meter measurement.
- Per-model raw responses, timings, errors, and GPU snapshots are retained in
  [logs](output/phase73/model_benchmark/20260606/logs/).
- `N/M` means the runtime measurement was unavailable, not zero usage.
- Final manifest verification: `passed=true`, `28` files, no missing files,
  no hash mismatches, manifest SHA-256
  `d1067df5d4430a5ce146623a6b809d2aad7490db1e7a3f5f298ae1273a73fb09`.

## Model Inventory and Roles

| Model or alias | Intended ARIA role | Live base/family | Configuration status |
|---|---|---|---|
| `aria-brain:latest` | Brain/planner/general LLM | Qwen2.5 7B blob | Active primary |
| `aria-brain-persian:latest` | Persian reasoning | Same Qwen2.5 7B blob | Active role alias |
| `aria-persian-chat:latest` | Persian chat | Same Qwen2.5 7B blob | Active role alias |
| `aria-coder:latest` | Coder | Qwen2.5-Coder 7B blob | Active role alias |
| `aria-reasoning:latest` | Reasoning fallback | DeepSeek-R1 7B blob | Configured fallback |
| `aria-eye:latest` | Eye/VLM | Gemma 3 4B blob | Active primary |
| `qwen3:8b` | Brain/reasoning candidate | Qwen3 8.2B | Configured fallback |
| `deepseek-r1:7b` | Reasoning base | Qwen2-family distill 7.6B | Alias base |
| `qwen2.5:7b` | General base | Qwen2.5 7.6B | Multiple alias base |
| `qwen2.5-coder:7b` | Coder base | Qwen2.5-Coder 7.6B | Alias base |
| `gemma3:4b` | VLM base/fallback | Gemma 3 4.3B | Eye alias base/fallback |
| `qwen3-vl:4b` | Advanced Eye candidate | Qwen3-VL 4.4B | Configured fallback |
| `qwen2.5vl:3b` | VLM candidate | Qwen2.5-VL 3.8B | Registered, not active role |
| `aya-expanse:8b` | Bilingual fallback | Command-R 8B | Configured fallback |
| `qwen3:4b` | Small general candidate | Qwen3 4B | Registered, no active role |
| `aria-persian:latest` | Historical Persian alias | Gemma 3 3.9B Q8 | No active role found |
| `PartAI/Tooka-SBERT-V2-Large` | Memory embeddings | Sentence Transformers | Active Python loader |
| `nezamisafa/whisper-persian-v4` | Persian STT | Transformers Whisper | Loader wired; cache incomplete |

Aliases that share a base blob do not represent independent weights. Removing
an alias manifest generally does not reclaim the base blob while another alias
or base model still references it.

## LLM and Coder Results

Scores are normalized from `0.00` to `1.00`.

| Model | Reason EN | Reason FA | Python | HTML | Avg TTFT ms | Avg total ms | Peak VRAM GiB | Failures |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `aria-reasoning:latest` | 0.00 | 0.00 | 1.00 | 0.75 | 8,687 | 11,677 | 4.33 | 0 |
| `deepseek-r1:7b` | 0.00 | 0.00 | 1.00 | 1.00 | 1,054 | 3,451 | 4.48 | 0 |
| `qwen3:8b` | **1.00** | **0.25** | 1.00 | 1.00 | 23,000 | 24,915 | 5.31 | 0 |
| `aria-brain:latest` | 0.25 | 0.25 | 1.00 | 1.00 | 9,011 | 10,369 | 4.33 | 0 |
| `aria-coder:latest` | 0.25 | 0.25 | 1.00 | 1.00 | 8,478 | 10,188 | 4.33 | 0 |
| `aria-brain-persian:latest` | 0.25 | 0.25 | 1.00 | 1.00 | 1,054 | 2,792 | 4.33 | 0 |
| `aria-persian-chat:latest` | 0.25 | 0.25 | 1.00 | 1.00 | 1,058 | 2,358 | 4.33 | 0 |
| `aria-eye:latest` | 0.25 | 0.25 | 1.00 | 1.00 | 8,176 | 9,556 | 3.98 | 0 |
| `aya-expanse:8b` | 0.25 | 0.25 | 1.00 | 1.00 | 9,354 | 25,066 | 4.90 | 0 |
| `qwen3:4b` | 0.00 | 0.00 | 0.00 | 0.00 | 5,885 | 9,109 | 3.05 | 0 |
| `qwen2.5-coder:7b` | 0.25 | 0.00 | 1.00 | 1.00 | 8,478 | 10,203 | 4.48 | 0 |
| `gemma3:4b` | 0.25 | 0.25 | 1.00 | 1.00 | 8,072 | 9,674 | 4.01 | 0 |
| `qwen2.5:7b` | 0.25 | 0.25 | 1.00 | 1.00 | 9,097 | 11,074 | 4.48 | 0 |
| `qwen2.5vl:3b` | 0.25 | 0.00 | 1.00 | 1.00 | 31,905 | 103,071 | N/M | 0 |
| `qwen3-vl:4b` | 0.00 | 0.00 | 0.30 | 0.00 | 9,186 | 12,756 | 4.35 | 0 |
| `aria-persian:latest` | 0.25 | 0.25 | 1.00 | 0.75 | 13,186 | 14,781 | 4.83 | 0 |

### Reasoning interpretation

The scorer intentionally prioritizes the final machine-consumable `answer`
field. Several Qwen2.5 aliases produced plausible intermediate steps ending in
the expected number but placed a different value in `answer`. That is a
material structured-output consistency failure for an agent runtime.
`deepseek-r1:7b` and `aria-reasoning` returned non-integer expressions or
truncated/malformed output. `qwen3:4b` exhausted the response budget in
reasoning-like output and did not satisfy any contract.

**Provisional Brain recommendation:** retain `qwen3:8b` as the accuracy
candidate, but do not promote it as the sole real-time Brain until a larger
bilingual suite and latency optimization pass. Keep `aria-brain` active for
compatibility, but classify its reasoning quality as unqualified by this run.

### Coder interpretation

`aria-coder:latest` and its base `qwen2.5-coder:7b` both passed the Python AST
and HTML structure checks. `deepseek-r1:7b` was faster in this ordered run and
also passed, but its intended role and reasoning formatting failures make it a
poor replacement based on this evidence alone.

**Provisional Coder recommendation:** keep `aria-coder:latest` /
`qwen2.5-coder:7b`. Add executable unit tests, malformed DOM cases, and
repository-scale code comprehension before final selection.

## Eye and VLM Results

| Model | Vision EN | Vision FA | Combined | Avg TTFT ms | Avg total ms | Peak VRAM GiB | Failures |
|---|---:|---:|---:|---:|---:|---:|---:|
| `qwen3-vl:4b` | **1.00** | 0.00 | **0.50** | 14,747 | 17,216 | 4.35 | 0 |
| `qwen2.5vl:3b` | 0.50 | **0.50** | **0.50** | 154,307 | 176,040 | N/M | 0 |
| `gemma3:4b` | 0.50 | 0.25 | 0.375 | **3,018** | **3,878** | 4.01 | 0 |
| `aria-eye:latest` | 0.50 | 0.00 | 0.25 | 4,634 | 5,562 | 3.98 | **1** |

Important observations:

- `qwen3-vl:4b` exactly extracted all four English fields, then returned empty
  content for Persian.
- `qwen2.5vl:3b` recovered the Persian location and both buttons, with a minor
  heading OCR error, but its average response took nearly three minutes.
- `gemma3:4b` was fastest but confused title/heading fields and misread Persian
  labels.
- `aria-eye:latest` uses the same Gemma base yet the Persian request returned
  HTTP 500. Its role template/options therefore need separate investigation.

**Provisional Eye recommendation:** use `qwen3-vl:4b` for English structured
screen reading and retain `gemma3:4b` as the low-latency fallback. There is no
production-qualified Persian VLM in this run. Keep `qwen2.5vl:3b` only for a
targeted Persian retest until its latency is explained.

## Embedding Results

| Model | Device | Dimensions | Load ms | Encode ms | FA related/unrelated | EN related/unrelated | Verdict |
|---|---|---:|---:|---:|---|---|---|
| `PartAI/Tooka-SBERT-V2-Large` | CPU | 1024 | 83,457.95 | 15,703.04 | 0.8626 / 0.3015 | 0.6292 / 0.4270 | **GPU retest required** |

The benchmark used ARIA's real `PersianEmbedder`, normalized six bilingual
sentences, and verified that related pairs scored above unrelated pairs in
both languages. The installed `torch 2.10.0+cpu` cannot use the RTX GPU.

**Recommendation:** do not make a final lifecycle decision from this CPU run.
Retest Tooka with a CUDA-enabled Torch build, then add warm-process throughput
and retrieval precision/recall measurements before setting production latency
budgets.

## STT Results

| Model | Offline load | Labeled EN audio | Labeled FA audio | WER | Verdict |
|---|---|---|---|---|---|
| `nezamisafa/whisper-persian-v4` | **Failed closed** | No | No | Not measured | **Unqualified / blocked** |

The loader snapshot is missing:

```text
model-00001-of-00002.safetensors
model-00002-of-00002.safetensors
```

Loose shards under the Ollama model directory are not used by the current
Transformers loader. No synthetic Persian speech was substituted because the
host has no Persian TTS voice and doing so would not provide trustworthy WER.

**Recommendation:** do not select or remove an STT model from this run. Repair
the offline snapshot, add human-verified English/Persian WAV fixtures and
transcripts, then calculate WER and real-time factor.

## Keep and Removal Assessment

No model was deleted. “Remove candidate” means a dependency and storage
reference audit should precede any explicit deletion approval.

| Model | Verdict | Basis |
|---|---|---|
| `qwen3:8b` | **Keep** | Highest reasoning score; latency remains a blocker |
| `aria-brain:latest` / `qwen2.5:7b` | **Keep, quality gate required** | Active runtime contract and shared alias base |
| `aria-brain-persian:latest` | **Keep, quality gate required** | Active role; no exact Persian reasoning pass |
| `aria-persian-chat:latest` | **Keep, quality gate required** | Active UI/runtime role; no exact Persian reasoning pass |
| `aria-coder:latest` / `qwen2.5-coder:7b` | **Keep** | Full score on both scoped coder tasks |
| `qwen3-vl:4b` | **Keep** | Best English VLM and acceptable relative latency |
| `gemma3:4b` | **Keep** | Fastest VLM and current Eye base |
| `aria-eye:latest` | **Keep temporarily; fix or replace** | Active contract, but one HTTP 500 and lowest VLM score |
| `qwen2.5vl:3b` | **Keep for Persian retest only** | Best Persian row, but 176 s average runtime |
| `aya-expanse:8b` | **Keep pending bilingual suite** | Configured fallback; slow and not exact on current reasoning |
| `deepseek-r1:7b` / `aria-reasoning:latest` | **Keep pending prompt retest** | Configured fallback/base; structured reasoning failed |
| `PartAI/Tooka-SBERT-V2-Large` | **Retain pending GPU retest** | Passed functional bilingual check, but CPU result is not benchmark-qualified |
| `nezamisafa/whisper-persian-v4` | **Retain blocked** | Cannot evaluate until cache, fixtures, and CUDA runtime are fixed |
| `qwen3:4b` | **Remove candidate** | No active role and zero scores under the current response budget |
| `aria-persian:latest` | **Remove candidate** | Historical, no active reference found, weaker than active role aliases |

Removing `aria-brain`, `aria-brain-persian`, or `aria-persian-chat` aliases
would not reclaim the shared Qwen2.5 blob while `qwen2.5:7b` remains. The same
applies to `aria-coder`/Qwen2.5-Coder, `aria-reasoning`/DeepSeek, and
`aria-eye`/Gemma.

## Risks and Limitations

1. One prompt per task is not enough for a final model lifecycle decision.
2. The coding scorer parses and inspects AST structure but does not execute the
   generated function.
3. Exact-match VLM scoring penalizes field swaps even when text was visible;
   this is intentional for structured Eye contracts.
4. Persian VLM accuracy remains inadequate across all candidates.
5. The `aria-eye` HTTP 500 requires Ollama server-log diagnosis.
6. Qwen2.5-VL VRAM was not observable through `/api/ps`; zero is not claimed.
7. Shared model blobs and run order create warm-cache effects. Multi-run p50,
   p95, and cold/warm separation are still required.
8. The Python environment is CPU-only for Torch, so the embedding result is
   not GPU-qualified and STT cannot satisfy the mandatory GPU gate.
9. The live model registry file and actual Ollama inventory have drifted.
10. The controlled Python.org demo bypasses Brain inference, semantic memory,
    and Eye for DOM extraction, so previous demo success is not model-quality
    evidence.

## Recommended Next Benchmark

1. Build a versioned bilingual corpus with at least 25 reasoning, 20 coding,
   20 DOM, and 20 screenshot cases per language.
2. Execute generated Python in a restricted test process and score behavioral
   correctness, not only syntax.
3. Run each case at least three times with explicit cold and warm modes; report
   p50/p95 TTFT, total latency, throughput, failures, and peak VRAM.
4. Add schema-constrained decoding or repair and separately score raw versus
   repaired output.
5. Diagnose `aria-eye` HTTP 500 and Qwen3-VL's empty Persian response.
6. Repair Whisper's offline snapshot and add licensed, human-transcribed
   bilingual audio fixtures.
7. Use a CUDA-enabled Python environment and require `cuda_available=true`,
   an identified GPU device, and measured peak VRAM for embedding and STT runs.
8. Re-run Qwen2.5-VL with reliable `/api/ps` residency capture or an equivalent
   GPU process-memory measurement.
9. Populate the model registry from live alias metadata with digest, role,
   quantization, dependency, benchmark version, and lifecycle state.
10. Require a dependency report and explicit approval before deleting any
   model or alias.

## Evidence and Reproducibility

Primary artifacts:

- [Benchmark harness](output/phase73/model_benchmark/20260606/run_benchmark.py)
- [Preflight](output/phase73/model_benchmark/20260606/preflight.json)
- [Complete results](output/phase73/model_benchmark/20260606/results.json)
- [Per-model logs](output/phase73/model_benchmark/20260606/logs/)
- [Console log](output/phase73/model_benchmark/20260606/benchmark_console.log)
- [Evidence manifest](output/phase73/model_benchmark/20260606/manifest.json)
- [Offline verification](output/phase73/model_benchmark/20260606/verification.json)
- [Verifier](output/phase73/model_benchmark/20260606/verify_benchmark_artifacts.py)

Execution command:

```powershell
Set-Location D:\Projects\ARIA
$env:PYTHONPATH='D:\Projects\ARIA\src;D:\Projects\ARIA'
$env:HF_HUB_OFFLINE='1'
$env:TRANSFORMERS_OFFLINE='1'
.\.venv\Scripts\python.exe output/phase73/model_benchmark/20260606/run_benchmark.py 2>&1 |
  Tee-Object -FilePath output/phase73/model_benchmark/20260606/benchmark_console.log
```

The VLM slice was rerun after the fixture correction by importing the harness,
calling `benchmark_vision_models`, replacing only `vision_results`, and
recomputing the Eye ranking. The final artifact set is independently rebuilt
and verified with:

```powershell
.\.venv\Scripts\python.exe output/phase73/model_benchmark/20260606/verify_benchmark_artifacts.py
```

The manifest excludes itself, `verification.json`, and generated
`__pycache__` files to avoid circular or interpreter-specific hashes.
