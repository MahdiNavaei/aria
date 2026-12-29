# Phase 3 Local Model Inventory

Observed with `ollama list` on 2026-08-11, without downloading or invoking a
model outside ARIA's supported runtime path.

## Primary model

- `qwen2.5-coder:3b` — the frozen primary Phase 3 model. Its ARIA
  `OllamaClient` admission and Brain-to-Hand pilot records are retained.

## Locally installed candidates

- `qwen2.5-coder:7b` — same model family, so not an independent-family
  replication.
- `command-r7b:latest`, `gemma3:4b`, `gemma4:e2b-it-qat`, and `qwen3:8b` —
  distinct local families/candidates.

## Interpretation

Presence in Ollama does not establish that a candidate is supported by ARIA's
configured Coder-role model interface, resource guard, prompt contract, and
frozen Phase 3 protocol. No second-model result is reported. A replication
requires a separately recorded ARIA-client admission and a pre-registered
subset before any comparative evidence is added.
