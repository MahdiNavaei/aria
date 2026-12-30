# Local-first speech-to-text model acquisition

The two default STT implementations resolve immutable upstream model revisions:

| Engine | Model | Revision |
| --- | --- | --- |
| Persian Transformers | nezamisafa/whisper-persian-v4 | b84fc89f5d8c6a08acbd0930c74010f8bb555253 |
| Faster Whisper CTranslate2 | Systran/faster-whisper-large-v3 | edaa852ec7e145841d8ffdb056a99866b5f0a478 |

The revisions and file inventories were retrieved from the upstream Hugging Face model API. The Persian model's config declares WhisperForConditionalGeneration. This verifies repository metadata, not weight integrity at runtime, Persian transcription accuracy, GPU compatibility, latency, or WER.

Runtime acquisition is offline by default. Populate the cache intentionally first using one of these commands, in an environment with network access and enough storage:

```bash
python -c "from huggingface_hub import snapshot_download; snapshot_download('nezamisafa/whisper-persian-v4', revision='b84fc89f5d8c6a08acbd0930c74010f8bb555253', token=False, allow_patterns=['*.json', '*.txt', '*.safetensors'])"
python -c "from huggingface_hub import snapshot_download; snapshot_download('Systran/faster-whisper-large-v3', revision='edaa852ec7e145841d8ffdb056a99866b5f0a478', token=False, allow_patterns=['config.json','preprocessor_config.json','model.bin','tokenizer.json','vocabulary.*'])"
```

Set `ARIA_STT_ALLOW_DOWNLOAD=true` only if you explicitly wish to acquire missing pinned artifacts on first use; unset it again for offline operation. This can require several gigabytes and is not an implicit API capability. No Hugging Face account token is used. A custom engine constructor must receive an explicit local model directory or a namespaced Hub repository plus its full 40-character commit hash; arbitrary mutable aliases are rejected. The Transformers model requires safetensors. The CTranslate2 engine requires a local tokenizer file to avoid implicit network fallback.

A pre-release verification must still load each selected model, transcribe a consented/labeled audio fixture entirely in the intended environment, and record actual output, WER, timing, hardware and resource use. Loader-contract unit tests are not transcription benchmarks.

## Scoped alternative-engine runtime verification

The optional voice extra pins the tested faster-whisper 1.2.1 and PyAV 16.0.1 pair. A fresh unconstrained install had selected PyAV 19.1.0, whose `av.open` rejected `metadata_errors`, causing a real transcription failure. With the verified local pinned CTranslate2 model and PyAV 16.0.1, ARIA's `FastPersianSTT` transcribed one public CC BY 4.0 FLEURS `fa_ir/dev` fixture (13.32 seconds; 10 reference words) on CPU int8 with zero word edits after basic text normalization in that fixture. Load 12.589 seconds; transcription 14.712 seconds; no external socket attempts. This is one scoped functional example, not a population WER, throughput or GPU benchmark. The independent fine-tuned Transformers Persian model remains untested.
