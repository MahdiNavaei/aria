# ARIA Model Registry Consolidation and Safe Pruning Plan

## 1. Executive Verdict

`PHASE73_10_READY_WITH_UNREGISTERED_BLOCKERS`

The live Ollama registry, all 25 top-level standalone model assets, runtime
configuration, and the prior Phase 73 benchmark evidence were reconciled.
Two complete Persian GGUF candidates were registered under isolated
`bench-aria-*` aliases and GPU benchmarked. Neither qualified for retention.

The generated deletion plan is evidence-backed, requires backup and explicit
operator approval, and was not executed. Incomplete, unbenchmarked, or
provenance-sensitive assets remain blocked or pending review.

## 2. What Was Inspected

- Model root: `E:\Programs\.ollama\models`
- Live Ollama registry through `ollama list`, `ollama ps`, `/api/tags`, and
  `/api/show`
- `ARIA_MODEL_RUNTIME_AUDIT.md`
- `ARIA_MODEL_BENCHMARK_RESULTS.md`
- `Docs/AGENTS.md`, `AI_ENGINEERING_CONSTITUTION.md`, and
  `Docs/AGENTS_LEDGER.md`
- `config/llm.yaml` and `config/ollama/**`
- `src/aria/core/llm/**` and `src/aria/core/eye/**`
- `output/phase73/model_benchmark/20260606`
- `output/phase73/model_benchmark/20260606_full_retained`
- Every top-level standalone asset, with traversal evidence retained in
  `output/phase73/model_pruning_73_10/model_tree_depth3.txt`

The complete per-file inventory, exact paths, sizes, shard state, tokenizer,
config, index, projector state, known aliases, and recommended actions are in
`output/phase73/model_pruning_73_10/standalone_inventory.json`.

## 3. Ollama Registry Summary

The final registry snapshot contains the original 16 aliases plus two isolated
temporary benchmark aliases. Production aliases were not overwritten.

| Model | Family / parameters / quantization | Relationship or decision |
|---|---|---|
| `aria-brain:latest` | qwen2 / 7.6B / Q4_K_M | Active real-time Brain alias |
| `aria-brain-persian:latest` | qwen2 / 7.6B / Q4_K_M | Persian reasoning role; not benchmark-qualified |
| `aria-persian-chat:latest` | qwen2 / 7.6B / Q4_K_M | Persian chat role |
| `aria-coder:latest` | qwen2 / 7.6B / Q4_K_M | Coder alias; same base class as `qwen2.5-coder:7b` |
| `aria-eye:latest` | gemma3 / 4.3B / Q4_K_M | Eye alias; related to `gemma3:4b` |
| `aria-reasoning:latest` | qwen2 / 7.6B / Q4_K_M | Reasoning fallback; related to `deepseek-r1:7b` |
| `qwen3:8b` | qwen3 / 8.2B / Q4_K_M | Provisional high-accuracy Brain |
| `qwen3:4b` | qwen3 / 4.0B / Q4_K_M | Executed removal candidate |
| `qwen3-vl:4b` | qwen3vl / 4.4B / Q4_K_M | English Eye winner |
| `qwen2.5vl:3b` | qwen25vl / 3.8B / Q4_K_M | Provisional Persian Eye; very high latency |
| `qwen2.5:7b` | qwen2 / 7.6B / Q4_K_M | Base general model |
| `qwen2.5-coder:7b` | qwen2 / 7.6B / Q4_K_M | Base coder model |
| `deepseek-r1:7b` | qwen2 / 7.6B / Q4_K_M | Base reasoning model |
| `gemma3:4b` | gemma3 / 4.3B / Q4_K_M | Fast Eye fallback |
| `aya-expanse:8b` | command-r / 8.0B / Q4_K_M | Bilingual fallback |
| `aria-persian:latest` | gemma3 / 3.9B / Q8_0 | Historical executed removal candidate |
| `bench-aria-persian-qwen3-4b:latest` | qwen3 / 4.0B / Q4_K_M | Temporary benchmark alias |
| `bench-aria-deepseek-r1-persian-8b:latest` | llama / 8.0B / Q4_K_M | Temporary benchmark alias |

The original 16 model digests match the retained Phase 73 benchmark snapshot.
Removing an alias does not necessarily reclaim its reported size when a blob
is shared by another manifest.

## 4. Standalone Inventory Summary

Action totals:

| Action | Count |
|---|---:|
| `keep_pending_benchmark` | 4 |
| `incomplete_do_not_use` | 4 |
| `duplicate_pending_delete` | 6 |
| `safe_delete_candidate_after_approval` | 2 |
| `manual_review_required` | 9 |
| `keep_registered` | 0 standalone assets |
| `register_for_benchmark` | 0 remaining after the two completed registrations |

Every path below is rooted at `E:\Programs\.ollama\models\<name>`.

| Asset | Role | Format | Size bytes | Files | Completeness / metadata | Matching alias | Recommended action |
|---|---|---|---:|---:|---|---|---|
| `aya-expanse-8b` | Persian LLM | HF sharded | 16056117544 | 6 | Incomplete: no config/tokenizer | `aya-expanse:8b` | `duplicate_pending_delete` |
| `deepseek-ocr-2` | OCR | safetensors | 6778574512 | 2 | Incomplete: no config/tokenizer | None | `incomplete_do_not_use` |
| `deepseek-ocr-persian` | OCR | HF sharded | 6672794602 | 3 | Incomplete: no config/tokenizer | None | `incomplete_do_not_use` |
| `deepseek-r1-distill-llama-8b-persian` | Reasoning | GGUF | 4920737262 | 2 | Complete | Temporary alias | `safe_delete_candidate_after_approval` |
| `dorna-llama3-8b-instruct` | Persian LLM | GGUF | 4920734941 | 2 | Complete | None | `keep_pending_benchmark` |
| `dorna2-llama3.1-8b-instruct` | Persian LLM | safetensors | 16060557336 | 6 | No config/tokenizer/index | None | `manual_review_required` |
| `gemma-3-4b-persian-v0` | Persian LLM | GGUF + HF sharded | 21342352826 | 8 | Complete; extra HF set unexecuted | `aria-persian:latest` | `duplicate_pending_delete` |
| `hemlock-coder-7b` | Coder | GGUF | 4683075444 | 2 | Complete | None | `keep_pending_benchmark` |
| `ministral-3-3b-reasoning-2512-heretic` | Reasoning | GGUF + mmproj | 4501569238 | 3 | Complete; projector/provenance blocked | None | `manual_review_required` |
| `persianmind-v1.0` | Persian LLM | GGUF | 4842147314 | 2 | Complete | None | `keep_pending_benchmark` |
| `Phi-4-mini-reasoning` | Reasoning | safetensors | 7687590410 | 3 | No config/index; conversion required | None | `manual_review_required` |
| `qwen2-audio-7b-instruct` | STT/audio | GGUF | 4790394192 | 2 | Audio runtime/projector unproven | None | `manual_review_required` |
| `qwen2.5-7b-instruct` | General LLM | GGUF | 4683074584 | 2 | Complete; byte hash differs | `qwen2.5:7b` | `duplicate_pending_delete` |
| `qwen2.5-coder-7b-instruct` | Coder | GGUF | 4683074192 | 2 | Complete; byte hash differs | `qwen2.5-coder:7b` | `duplicate_pending_delete` |
| `qwen3-4b-instruct-2507` | General LLM | safetensors | 7945352098 | 3 | Missing shard 3/config/tokenizer/index | None | `incomplete_do_not_use` |
| `qwen3-4b-minimax-m2.1-coder` | Coder | GGUF | 6777686746 | 3 | Two variants; provenance undecided | None | `manual_review_required` |
| `qwen3-4b-thinking-2507` | Reasoning | safetensors | 111054015 | 3 | Only shard 3 present | None | `incomplete_do_not_use` |
| `qwen3-7b-instruct` | General LLM | GGUF | 4683074895 | 2 | Complete | None | `keep_pending_benchmark` |
| `qwen3-vl-2b-persian-arabic-ocr-v1.0` | OCR | safetensors | 4266563885 | 3 | No config; conversion required | None | `manual_review_required` |
| `qwen3-vl-4b-thinking` | VLM/Eye | GGUF + mmproj | 3333462320 | 3 | Complete; projector import blocked | None | `manual_review_required` |
| `sbhnmb-qwen3-4b-persian-ctg` | Persian LLM | GGUF | 2497281242 | 2 | Complete | Temporary alias | `safe_delete_candidate_after_approval` |
| `tooka-sbert` | Embedding | safetensors | 1412202981 | 2 | No sentence-transformers metadata | HF cache loader | `duplicate_pending_delete` |
| `tooka-sbert-v2-large` | Embedding | safetensors | 1412203026 | 2 | No sentence-transformers metadata | HF cache loader | `duplicate_pending_delete` |
| `whisper-persian-v4` | STT/audio | HF sharded | 6174230407 | 5 | No config/tokenizer; CUDA/audio blocked | Runtime cache incomplete | `manual_review_required` |
| `zhaav-gemma3-4b` | Persian LLM | GGUF | 7767803903 | 2 | Complete; provenance unverified | None | `manual_review_required` |

The exact SHA-256 match between the loose Gemma Persian GGUF and the
`aria-persian` Ollama model blob is retained in
`selected_standalone_hashes.json`. Other same-identity GGUF files with
different hashes are not approved for deletion in this phase.

## 5. Temporary Benchmark Alias Results

| Alias | Source | Result | Average score | Average total latency | Peak VRAM | Decision |
|---|---|---|---:|---:|---:|---|
| `bench-aria-persian-qwen3-4b:latest` | `sbhnmb-Qwen3-4B-Persian-ctg.F16.Q4_K_M.gguf` | 7/7 calls completed; Persian reasoning/strategy and strict code/learning contracts failed | 0.2857 | 6262.56 ms | 3494063232 bytes | Delete alias and source only after approval |
| `bench-aria-deepseek-r1-persian-8b:latest` | `DeepSeek-R1-Distill-Llama-8B-Persian .gguf` | 7/7 calls completed; English reasoning passed, Persian and strict contracts failed | 0.2619 | 5456.99 ms | 5309457408 bytes | Delete alias and source only after approval |

Both models ran through GPU-backed Ollama on the NVIDIA GeForce RTX 2060
SUPER. The final `/api/ps` model list was empty.

No standalone VLM alias was created. The candidate GGUFs require separate
projector handling that was not safely established through the current
Ollama Modelfile path. Official Ollama documentation supports `FROM <GGUF>`
imports, but does not document a reliable separate `mmproj` directive:

- https://github.com/ollama/ollama/blob/main/docs/modelfile.mdx
- https://github.com/ollama/ollama/issues/3485

## 6. Recommended ARIA Model Stack

| Capability | Selected | Backup | Evidence and unresolved risk |
|---|---|---|---|
| Brain real-time | `aria-brain:latest` | `qwen3:8b` | Compatibility/latency choice; scoped reasoning quality remains weak |
| Brain offline/high-accuracy | `qwen3:8b` | `aria-brain:latest` | Best executed reasoning score; high latency and Persian exact-answer failure |
| Persian chat | `aria-persian-chat:latest` | `aya-expanse:8b` | Existing role alias; no exact Persian reasoning pass |
| Persian reasoning | `aria-brain-persian:latest` | `qwen3:8b` | Operational placeholder only; no production-qualified winner |
| Coder | `aria-coder:latest` | `qwen2.5-coder:7b` | Both passed the small Python/HTML suite; broader execution tests needed |
| Eye English | `qwen3-vl:4b` | `gemma3:4b` | Best English extraction; failed Persian fixture |
| Eye Persian | `qwen2.5vl:3b` | `gemma3:4b` | Provisional; about 176 seconds average latency and incomplete VRAM evidence |
| Eye fast fallback | `gemma3:4b` | `aria-eye:latest` | Fastest VLM; weak Persian OCR |
| Embedding | `PartAI/Tooka-SBERT-V2-Large` | `PartAI/Tooka-SBERT` | Functional score passed, CUDA qualification blocked |
| STT | `nezamisafa/whisper-persian-v4` | `faster-whisper large-v3` | No qualified runtime or labeled audio benchmark |
| Audio | None | `qwen2-audio-7b-instruct` pending review | Missing proven projector/runtime and fixtures |

## 7. Safe Delete Candidates

Safe only after backup, human review, and explicit execution approval:

- Ollama aliases `qwen3:4b` and `aria-persian:latest`
- Temporary aliases `bench-aria-persian-qwen3-4b:latest` and
  `bench-aria-deepseek-r1-persian-8b:latest`
- Standalone directories `sbhnmb-qwen3-4b-persian-ctg` and
  `deepseek-r1-distill-llama-8b-persian`
- Only the exact duplicate file
  `gemma-3-4b-persian-v0-abliterated-q8_0.gguf`, whose hash matches the
  `aria-persian` model blob

Blocked:

- All incomplete HF/safetensor sets
- Embedding and STT decisions pending a CUDA-enabled Python retest
- VLM/audio GGUFs requiring unverified projector handling

Do not delete:

- Any protected production alias
- Any active selected/backup model in the retained stack
- Complete unbenchmarked GGUFs listed under `keep_pending_benchmark`
- Same-identity GGUFs whose byte hashes differ from registered blobs

Manual review:

- The nine `manual_review_required` entries in `manual_review.json`
- The unexecuted portions of duplicate folders, especially the Gemma Persian
  HF shards

`delete_plan.json` reports 25,594,137,171 bytes as a conservative accounting
maximum. It double-counts alias and source representations and therefore is
not a guaranteed physical reclaim estimate.

## 8. Generated Plans

- `output/phase73/model_pruning_73_10/keep_plan.json`
- `output/phase73/model_pruning_73_10/delete_plan.json`
- `output/phase73/model_pruning_73_10/delete_plan.ps1`
- `output/phase73/model_pruning_73_10/manual_review.json`
- `output/phase73/model_pruning_73_10/manifest.json`
- `output/phase73/model_pruning_73_10/standalone_inventory.json`
- Temporary alias Modelfiles, creation logs, registry snapshot, benchmark
  results, GPU evidence, and selected hashes in the same directory

`delete_plan.ps1` refuses execution unless `-ConfirmModelDeletion` is supplied.
Even with the flag, it validates protected aliases and filesystem containment,
prints the plan and backup warning, and requires the exact interactive phrase
`DELETE APPROVED MODELS`.

## 9. What Was Not Done

- No model or model file was deleted.
- No model was downloaded.
- No production alias was overwritten.
- No ARIA runtime configuration was changed.
- No standalone model was converted.
- No incomplete model was registered.
- No live website, Hand, BrowserAdapter, or controlled-demo path was used.
- The generated deletion script was tested only in refusal mode without its
  approval flag.

## 10. Tests and Commands

Commands were run from `D:\Projects\ARIA`.

```powershell
ollama list
ollama ps
Invoke-RestMethod http://localhost:11434/api/tags
Get-ChildItem -Path "E:\Programs\.ollama\models" -Force
Get-ChildItem -Path "E:\Programs\.ollama\models" -Recurse -Depth 3 -Force |
  Select-Object FullName,Length,LastWriteTime
```

Results: 16 original aliases were reconciled; two isolated temporary aliases
were subsequently added. The final resident-model list was empty. Twenty-five
standalone top-level assets were inventoried.

```powershell
ollama create bench-aria-persian-qwen3-4b -f <isolated Modelfile>
ollama create bench-aria-deepseek-r1-persian-8b -f <isolated Modelfile>
.\.venv\Scripts\python.exe output\phase73\model_pruning_73_10\run_temporary_alias_benchmark.py
```

Results: both aliases were created without name collision; 14/14 HTTP
inference calls completed on GPU; benchmark scoring and final unload completed.

```powershell
.\.venv\Scripts\python.exe -m py_compile `
  scripts\demo\build_model_pruning_plan.py `
  tests\unit\scripts\test_build_model_pruning_plan.py `
  output\phase73\model_pruning_73_10\run_temporary_alias_benchmark.py
.\.venv\Scripts\ruff.exe check --fix `
  scripts\demo\build_model_pruning_plan.py `
  tests\unit\scripts\test_build_model_pruning_plan.py `
  output\phase73\model_pruning_73_10\run_temporary_alias_benchmark.py
.\.venv\Scripts\python.exe scripts\demo\build_model_pruning_plan.py `
  --model-root "E:\Programs\.ollama\models" `
  --tags output\phase73\model_pruning_73_10\ollama_tags.json `
  --benchmark output\phase73\model_pruning_73_10\temporary_alias_benchmark.json `
  --output-dir output\phase73\model_pruning_73_10
.\output\phase73\model_pruning_73_10\delete_plan.ps1
```

Results: compile passed; Ruff fixed two import-order issues and then passed;
the generator produced 25 inventory rows, seven guarded delete entries, and
23 manual-review/retention entries. The deletion script refused without the
flag and returned exit code 2. Focused pytest, manifest verification, contract
checks, and `git diff --check` are recorded in the final verification evidence.

## 11. Risks and Next Step

Primary risks:

- The benchmark corpus is intentionally small and supports pruning screening,
  not broad quality claims.
- Four complete GGUF assets remain pending benchmark.
- Projector-dependent VLM/audio models are unqualified.
- Persian reasoning, embeddings on CUDA, and STT remain unqualified.
- Registry alias size is not equal to reclaimable disk space when blobs are
  shared.

Next recommendation: `Await Human Approval For Deletion Plan`

Approval should occur only after a backup is created and independently
verified. The plan must be reviewed line by line before anyone invokes
`delete_plan.ps1 -ConfirmModelDeletion`.
