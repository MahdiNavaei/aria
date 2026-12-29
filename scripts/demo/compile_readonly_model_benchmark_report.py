"""Compile the complete read-only ARIA model benchmark report."""

# ruff: noqa: ANN401, D103, E501, T201

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

EXECUTION_ID = "phase73.11-readonly-model-benchmark"
OUTPUT_DIR = Path("output/phase73/model_benchmark/20260606_readonly_all")
BASE_RESULTS = Path("output/phase73/model_benchmark/20260606/results.json")
TEMP_RESULTS = Path(
    "output/phase73/model_pruning_73_10/temporary_alias_benchmark.json"
)
SUPPLEMENT_RESULTS = OUTPUT_DIR / "supplement_results.json"
PRESERVATION = OUTPUT_DIR / "model_store_preservation.json"
STANDALONE_INVENTORY = Path(
    "output/phase73/model_pruning_73_10/standalone_inventory.json"
)
DELETE_PLAN = Path("output/phase73/model_pruning_73_10/delete_plan.json")
EN_SCREENSHOT = Path(
    "output/phase73/model_benchmark/20260606/fixtures/vlm_english.png"
)
FA_SCREENSHOT = Path(
    "output/phase73/model_benchmark/20260606/fixtures/vlm_persian.png"
)
VISION_GROUND_TRUTH = Path(
    "output/phase73/model_benchmark/20260606/fixtures/ground_truth.json"
)

TEXT_MODELS = [
    "aria-reasoning:latest",
    "deepseek-r1:7b",
    "qwen3:8b",
    "aria-brain:latest",
    "aria-coder:latest",
    "aria-brain-persian:latest",
    "aria-persian-chat:latest",
    "aya-expanse:8b",
    "qwen3:4b",
    "qwen2.5-coder:7b",
    "qwen2.5:7b",
    "aria-persian:latest",
    "bench-aria-persian-qwen3-4b:latest",
    "bench-aria-deepseek-r1-persian-8b:latest",
]


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: Any) -> None:
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def average(values: list[float | int | None]) -> float | None:
    present = [float(value) for value in values if value is not None]
    return round(sum(present) / len(present), 4) if present else None


def source_record(path: Path) -> dict[str, Any]:
    return {
        "path": path.as_posix(),
        "size_bytes": path.stat().st_size,
        "sha256": sha256_file(path),
    }


def write_manifest() -> None:
    artifact_names = [
        "audit.jsonl",
        "benchmark_report.json",
        "model_store_after.json",
        "model_store_before.json",
        "model_store_preservation.json",
        "ollama_tags_after.json",
        "ollama_tags_before.json",
        "supplement_results.json",
    ]
    manifest = {
        "schema_version": "aria.complete-readonly-model-benchmark-manifest.v1",
        "execution_id": EXECUTION_ID,
        "generated_at": datetime.now(UTC).isoformat(),
        "files": [
            source_record(OUTPUT_DIR / name)
            for name in artifact_names
        ],
    }
    for row in manifest["files"]:
        row["path"] = Path(row["path"]).name
    write_json(OUTPUT_DIR / "manifest.json", manifest)


def task_metrics(task: dict[str, Any], score: float) -> dict[str, Any]:
    return {
        "score": score,
        "ok": bool(task.get("ok")),
        "ttft_ms": task.get("ttft_ms"),
        "total_latency_ms": task.get(
            "total_latency_ms", task.get("total_runtime_ms")
        ),
        "vram_bytes": int(
            task.get("resident_vram_bytes") or task.get("resident_size_bytes") or 0
        ),
        "error": task.get("error"),
        "done_reason": task.get(
            "done_reason", task.get("terminal_done_reason")
        ),
    }


def compile_text_models(
    base: dict[str, Any],
    temporary: dict[str, Any],
    supplement: dict[str, Any],
) -> list[dict[str, Any]]:
    base_rows = {row["model"]: row for row in base["text_results"]}
    temp_rows = {row["model"]: row for row in temporary["models"]}
    supplement_rows = {row["model"]: row for row in supplement["models"]}
    tags = {
        row["name"]: row
        for row in read_json(OUTPUT_DIR / "ollama_tags_after.json")
    }
    compiled: list[dict[str, Any]] = []
    for model in TEXT_MODELS:
        supplement_row = supplement_rows[model]
        tasks: dict[str, dict[str, Any]] = {}
        if model in base_rows:
            source = base_rows[model]
            mapping = {
                "reasoning_en": "reasoning_en",
                "reasoning_fa": "reasoning_fa",
                "python_en": "coder_python",
                "html_en": "coder_html",
            }
            for target, original in mapping.items():
                tasks[target] = task_metrics(
                    source["tasks"][original],
                    float(source["scores"][original]),
                )
            metadata = source["metadata"]
        else:
            source = temp_rows[model]
            mapping = {
                "reasoning_en": "reasoning_en",
                "reasoning_fa": "reasoning_fa",
                "python_en": "python_repair",
                "html_en": "html_security",
            }
            for target, original in mapping.items():
                tasks[target] = task_metrics(
                    source["tasks"][original],
                    float(source["tasks"][original]["score"]),
                )
            tag = tags[model]
            details = tag.get("details") or {}
            metadata = {
                "digest": tag["digest"],
                "family": details.get("family"),
                "parameter_size": details.get("parameter_size"),
                "quantization_level": details.get("quantization_level"),
            }
        for task_name in ("strategy_en", "strategy_fa", "python_fa", "html_fa"):
            source_task = supplement_row["tasks"][task_name]
            tasks[task_name] = task_metrics(
                source_task,
                float(source_task["score"]),
            )
        english = [
            tasks[name]["score"]
            for name in ("reasoning_en", "strategy_en", "python_en", "html_en")
        ]
        persian = [
            tasks[name]["score"]
            for name in ("reasoning_fa", "strategy_fa", "python_fa", "html_fa")
        ]
        all_tasks = list(tasks.values())
        compiled.append(
            {
                "name": model,
                "type": "LLM",
                "metadata": metadata,
                "scores": {
                    "reasoning": average(
                        [tasks["reasoning_en"]["score"], tasks["reasoning_fa"]["score"]]
                    ),
                    "strategy": average(
                        [tasks["strategy_en"]["score"], tasks["strategy_fa"]["score"]]
                    ),
                    "coder": average(
                        [
                            tasks["python_en"]["score"],
                            tasks["html_en"]["score"],
                            tasks["python_fa"]["score"],
                            tasks["html_fa"]["score"],
                        ]
                    ),
                    "english": average(english),
                    "persian": average(persian),
                    "overall": average(english + persian),
                },
                "performance": {
                    "average_ttft_ms": average(
                        [task["ttft_ms"] for task in all_tasks]
                    ),
                    "average_total_latency_ms": average(
                        [task["total_latency_ms"] for task in all_tasks]
                    ),
                    "peak_vram_bytes": max(task["vram_bytes"] for task in all_tasks),
                    "gpu_qualified": all(task["vram_bytes"] > 0 for task in all_tasks),
                    "success_count": sum(task["ok"] for task in all_tasks),
                    "failure_count": sum(not task["ok"] for task in all_tasks),
                },
                "language_coverage": ["en", "fa"],
                "tasks": tasks,
            }
        )
    return compiled


def compile_vlm_models(base: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for source in base["vision_results"]:
        scores = source["scores"]
        rows.append(
            {
                "name": source["model"],
                "type": "VLM",
                "scores": {
                    "eye_english": scores["vision_en"],
                    "eye_persian": scores["vision_fa"],
                    "overall": average(
                        [scores["vision_en"], scores["vision_fa"]]
                    ),
                },
                "performance": {
                    "average_ttft_ms": source["average_ttft_ms"],
                    "average_total_latency_ms": source["average_runtime_ms"],
                    "peak_vram_bytes": source["peak_ollama_vram_bytes"],
                    "gpu_qualified": source["peak_ollama_vram_bytes"] > 0,
                    "failure_count": source["runtime_failures"],
                },
                "language_coverage": ["en", "fa"],
                "fixture_hashes": source["fixture_hashes"],
            }
        )
    return rows


def capability_stack() -> dict[str, dict[str, Any]]:
    return {
        "Brain real-time": {
            "selected": "aria-brain:latest",
            "backup": "aria-persian-chat:latest",
            "basis": "Existing Brain contract plus complete bilingual strategy/code execution; reasoning remains weak.",
        },
        "Brain offline/high-accuracy": {
            "selected": "qwen3:8b",
            "backup": "aria-brain:latest",
            "basis": "Only model with an exact English reasoning pass; slower and not Persian-qualified.",
        },
        "Persian reasoning": {
            "selected": None,
            "operational_placeholder": "aria-brain-persian:latest",
            "backup": "qwen3:8b",
            "basis": "No model passed the exact Persian reasoning answer.",
        },
        "Persian chat": {
            "selected": "aria-persian-chat:latest",
            "backup": "aya-expanse:8b",
            "basis": "Best bilingual supplement score with low observed latency and full GPU evidence.",
        },
        "Coder": {
            "selected": "aria-coder:latest",
            "backup": "qwen2.5-coder:7b",
            "basis": "Both passed English code tasks and scored equally on the Persian code/HTML supplement.",
        },
        "Eye English": {
            "selected": "qwen3-vl:4b",
            "backup": "gemma3:4b",
            "basis": "Exact English fixture extraction winner.",
        },
        "Eye Persian": {
            "selected": None,
            "provisional": "qwen2.5vl:3b",
            "backup": "gemma3:4b",
            "basis": "Best Persian fixture score, but 176-second latency and missing Ollama VRAM evidence prevent qualification.",
        },
        "Eye fast fallback": {
            "selected": "gemma3:4b",
            "backup": "aria-eye:latest",
            "basis": "Fastest measured VLM; Persian extraction remains weak.",
        },
        "Embedding": {
            "selected": None,
            "provisional": "PartAI/Tooka-SBERT-V2-Large",
            "backup": "PartAI/Tooka-SBERT",
            "basis": "Functional bilingual score passed on CPU; CUDA qualification is blocked.",
        },
        "STT/audio": {
            "selected": None,
            "provisional": "nezamisafa/whisper-persian-v4",
            "basis": "No complete offline runtime and no labeled bilingual audio fixtures.",
        },
    }


def rankings(
    text_models: list[dict[str, Any]],
    vlm_models: list[dict[str, Any]],
) -> dict[str, list[dict[str, Any]]]:
    def text_rank(score_name: str) -> list[dict[str, Any]]:
        return [
            {
                "rank": index,
                "model": row["name"],
                "score": row["scores"][score_name],
                "average_total_latency_ms": row["performance"][
                    "average_total_latency_ms"
                ],
                "peak_vram_bytes": row["performance"]["peak_vram_bytes"],
            }
            for index, row in enumerate(
                sorted(
                    text_models,
                    key=lambda item: (
                        -float(item["scores"][score_name]),
                        float(item["performance"]["average_total_latency_ms"]),
                    ),
                ),
                start=1,
            )
        ]

    def vlm_rank(score_name: str) -> list[dict[str, Any]]:
        return [
            {
                "rank": index,
                "model": row["name"],
                "score": row["scores"][score_name],
                "average_total_latency_ms": row["performance"][
                    "average_total_latency_ms"
                ],
                "peak_vram_bytes": row["performance"]["peak_vram_bytes"],
                "gpu_qualified": row["performance"]["gpu_qualified"],
            }
            for index, row in enumerate(
                sorted(
                    vlm_models,
                    key=lambda item: (
                        -float(item["scores"][score_name]),
                        float(item["performance"]["average_total_latency_ms"]),
                    ),
                ),
                start=1,
            )
        ]

    return {
        "llm_overall": text_rank("overall"),
        "reasoning": text_rank("reasoning"),
        "strategy": text_rank("strategy"),
        "coder": text_rank("coder"),
        "english": text_rank("english"),
        "persian": text_rank("persian"),
        "eye_english": vlm_rank("eye_english"),
        "eye_persian": vlm_rank("eye_persian"),
        "eye_overall": vlm_rank("overall"),
    }


def main() -> int:
    base = read_json(BASE_RESULTS)
    temporary = read_json(TEMP_RESULTS)
    supplement = read_json(SUPPLEMENT_RESULTS)
    preservation = read_json(PRESERVATION)
    standalone = read_json(STANDALONE_INVENTORY)
    delete_plan = read_json(DELETE_PLAN)

    text_models = compile_text_models(base, temporary, supplement)
    vlm_models = compile_vlm_models(base)
    embedding_result = dict(base["embedding_result"])
    embedding_result["gpu_qualified"] = False
    embedding_result["qualification"] = "blocked_cuda_torch_cpu_only"
    stt_result = dict(base["stt_result"])
    stt_result["gpu_qualified"] = False
    stt_result["qualification"] = "blocked_missing_weights_audio_and_cuda"

    report = {
        "schema_version": "aria.complete-readonly-model-benchmark.v1",
        "execution_id": EXECUTION_ID,
        "generated_at": datetime.now(UTC).isoformat(),
        "verdict": "PARTIAL_PASS_GPU_LLM_VLM_COMPLETE_PYTHON_SCOPES_BLOCKED",
        "scope": {
            "model_root": r"E:\Programs\.ollama\models",
            "registered_aliases": 18,
            "text_models_benchmarked": len(text_models),
            "vlm_models_benchmarked": len(vlm_models),
            "standalone_assets_reconciled": len(standalone),
            "downloads": 0,
            "deletions": 0,
            "alias_or_manifest_changes": 0,
        },
        "environment": {
            "gpu": "NVIDIA GeForce RTX 2060 SUPER",
            "gpu_memory_mib": 8192,
            "ollama_gpu_required": True,
            "python_torch": "2.10.0+cpu",
            "python_cuda_available": False,
            "labeled_bilingual_audio_available": False,
        },
        "model_store_preservation": preservation,
        "vision_fixtures": {
            "english": {
                **source_record(EN_SCREENSHOT),
                "dimensions": [1024, 640],
            },
            "persian": {
                **source_record(FA_SCREENSHOT),
                "dimensions": [1024, 640],
            },
            "ground_truth": source_record(VISION_GROUND_TRUTH),
            "live_websites_used": False,
        },
        "llm_models": text_models,
        "vlm_models": vlm_models,
        "embedding_models": {
            "configured_runtime_result": embedding_result,
            "standalone_assets": [
                row for row in standalone if row["role"] == "embedding"
            ],
        },
        "stt_audio_models": {
            "configured_runtime_result": stt_result,
            "standalone_assets": [
                row for row in standalone if row["role"] == "STT/audio"
            ],
        },
        "standalone_assets": standalone,
        "rankings": rankings(text_models, vlm_models),
        "recommended_stack": capability_stack(),
        "safe_delete_candidates_after_backup_and_human_approval": delete_plan[
            "entries"
        ],
        "delete_plan_executed": False,
        "limitations": [
            "Unregistered GGUF assets cannot be executed read-only because no llama.cpp CLI is installed and creating Ollama aliases would modify manifests.",
            "Incomplete safetensor/HF assets cannot be loaded safely.",
            "Embedding execution is functionally scored but not GPU-qualified because Torch is CPU-only.",
            "STT did not run because local weights, CUDA Torch, and labeled English/Persian audio are unavailable.",
            "Qwen2.5-VL has observed GPU activity but no non-zero Ollama VRAM allocation evidence.",
            "Latency is an ordered single-pass screening measurement and includes cold-load/cache effects.",
            "No model outside the existing evidence-backed delete plan is recommended for deletion.",
        ],
        "source_evidence": [
            source_record(path)
            for path in (
                BASE_RESULTS,
                TEMP_RESULTS,
                SUPPLEMENT_RESULTS,
                PRESERVATION,
                STANDALONE_INVENTORY,
                DELETE_PLAN,
                EN_SCREENSHOT,
                FA_SCREENSHOT,
                VISION_GROUND_TRUTH,
            )
        ],
    }
    write_json(OUTPUT_DIR / "benchmark_report.json", report)
    write_manifest()
    print(
        json.dumps(
            {
                "llm_models": len(text_models),
                "vlm_models": len(vlm_models),
                "standalone_assets": len(standalone),
                "verdict": report["verdict"],
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
