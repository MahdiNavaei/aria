"""Build deterministic Phase 73.10 model keep, review, and delete plans."""

# ruff: noqa: ANN401, D103, E501, PERF401, T201

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

MODEL_ROLES = {
    "aya-expanse-8b": "Persian LLM",
    "deepseek-ocr-2": "OCR",
    "deepseek-ocr-persian": "OCR",
    "deepseek-r1-distill-llama-8b-persian": "reasoning",
    "dorna-llama3-8b-instruct": "Persian LLM",
    "dorna2-llama3.1-8b-instruct": "Persian LLM",
    "gemma-3-4b-persian-v0": "Persian LLM",
    "hemlock-coder-7b": "coder",
    "ministral-3-3b-reasoning-2512-heretic": "reasoning",
    "persianmind-v1.0": "Persian LLM",
    "Phi-4-mini-reasoning": "reasoning",
    "qwen2-audio-7b-instruct": "STT/audio",
    "qwen2.5-7b-instruct": "general LLM",
    "qwen2.5-coder-7b-instruct": "coder",
    "qwen3-4b-instruct-2507": "general LLM",
    "qwen3-4b-minimax-m2.1-coder": "coder",
    "qwen3-4b-thinking-2507": "reasoning",
    "qwen3-7b-instruct": "general LLM",
    "qwen3-vl-2b-persian-arabic-ocr-v1.0": "OCR",
    "qwen3-vl-4b-thinking": "VLM/Eye",
    "sbhnmb-qwen3-4b-persian-ctg": "Persian LLM",
    "tooka-sbert": "embedding",
    "tooka-sbert-v2-large": "embedding",
    "whisper-persian-v4": "STT/audio",
    "zhaav-gemma3-4b": "Persian LLM",
}

DECISIONS: dict[str, dict[str, Any]] = {
    "aya-expanse-8b": {
        "action": "duplicate_pending_delete",
        "alias": "aya-expanse:8b",
        "complete": False,
        "reason": "Same model identity is registered; loose HF set lacks config/tokenizer.",
    },
    "deepseek-ocr-2": {
        "action": "incomplete_do_not_use",
        "complete": False,
        "reason": "Single safetensor without config, tokenizer, or executable loader.",
    },
    "deepseek-ocr-persian": {
        "action": "incomplete_do_not_use",
        "complete": False,
        "reason": "Weights/index exist but config and tokenizer are absent.",
    },
    "deepseek-r1-distill-llama-8b-persian": {
        "action": "safe_delete_candidate_after_approval",
        "alias": "bench-aria-deepseek-r1-persian-8b:latest",
        "complete": True,
        "reason": "Complete GGUF was GPU benchmarked; intended Persian tasks failed.",
    },
    "dorna-llama3-8b-instruct": {
        "action": "keep_pending_benchmark",
        "complete": True,
        "reason": "Self-contained GGUF; relevant Persian candidate not yet benchmarked.",
    },
    "dorna2-llama3.1-8b-instruct": {
        "action": "manual_review_required",
        "complete": False,
        "reason": "Five shards exist but config, tokenizer, and index are absent; manual_conversion_required.",
    },
    "gemma-3-4b-persian-v0": {
        "action": "duplicate_pending_delete",
        "alias": "aria-persian:latest",
        "complete": True,
        "reason": "GGUF hash exactly matches aria-persian model blob; additional HF files remain unbenchmarked.",
    },
    "hemlock-coder-7b": {
        "action": "keep_pending_benchmark",
        "complete": True,
        "reason": "Self-contained coder GGUF; not yet compared with aria-coder.",
    },
    "ministral-3-3b-reasoning-2512-heretic": {
        "action": "manual_review_required",
        "complete": True,
        "reason": "GGUF and mmproj exist, but safety-modified provenance and projector runtime require review.",
    },
    "persianmind-v1.0": {
        "action": "keep_pending_benchmark",
        "complete": True,
        "reason": "Self-contained Persian GGUF; not yet benchmarked.",
    },
    "Phi-4-mini-reasoning": {
        "action": "manual_review_required",
        "complete": False,
        "reason": "Two shards and tokenizer exist, but config/index are absent; manual_conversion_required.",
    },
    "qwen2-audio-7b-instruct": {
        "action": "manual_review_required",
        "complete": True,
        "reason": "Self-contained GGUF, but audio projector/runtime and labeled fixtures are unproven.",
    },
    "qwen2.5-7b-instruct": {
        "action": "duplicate_pending_delete",
        "alias": "qwen2.5:7b",
        "complete": True,
        "reason": "Redundant model identity with registered runtime base; byte hash differs.",
    },
    "qwen2.5-coder-7b-instruct": {
        "action": "duplicate_pending_delete",
        "alias": "qwen2.5-coder:7b",
        "complete": True,
        "reason": "Redundant model identity with registered coder base; byte hash differs.",
    },
    "qwen3-4b-instruct-2507": {
        "action": "incomplete_do_not_use",
        "complete": False,
        "reason": "Shards 1 and 2 of 3 exist; shard 3, config, tokenizer, and index are missing.",
    },
    "qwen3-4b-minimax-m2.1-coder": {
        "action": "manual_review_required",
        "complete": True,
        "reason": "Two complete quantization variants exist; provenance and preferred variant need review.",
    },
    "qwen3-4b-thinking-2507": {
        "action": "incomplete_do_not_use",
        "complete": False,
        "reason": "Only shard 3 of 3 and tokenizer exist.",
    },
    "qwen3-7b-instruct": {
        "action": "keep_pending_benchmark",
        "complete": True,
        "reason": "Self-contained GGUF; potentially useful general model not yet benchmarked.",
    },
    "qwen3-vl-2b-persian-arabic-ocr-v1.0": {
        "action": "manual_review_required",
        "complete": False,
        "reason": "Safetensor and tokenizer exist without config; manual_conversion_required.",
    },
    "qwen3-vl-4b-thinking": {
        "action": "manual_review_required",
        "complete": True,
        "reason": "Model and mmproj exist, but separate projector import is not safely supported by this Ollama path.",
    },
    "sbhnmb-qwen3-4b-persian-ctg": {
        "action": "safe_delete_candidate_after_approval",
        "alias": "bench-aria-persian-qwen3-4b:latest",
        "complete": True,
        "reason": "Complete GGUF was GPU benchmarked; Persian reasoning and strategy failed.",
    },
    "tooka-sbert": {
        "action": "duplicate_pending_delete",
        "complete": False,
        "reason": "Loose weights lack sentence-transformers metadata; ARIA uses the HF cache.",
    },
    "tooka-sbert-v2-large": {
        "action": "duplicate_pending_delete",
        "complete": False,
        "reason": "Loose weights lack sentence-transformers metadata; ARIA uses the HF cache.",
    },
    "whisper-persian-v4": {
        "action": "manual_review_required",
        "complete": False,
        "reason": "Weight shards exist but config/tokenizer are absent and runtime points to an incomplete HF cache.",
    },
    "zhaav-gemma3-4b": {
        "action": "manual_review_required",
        "complete": True,
        "reason": "Self-contained GGUF with unverified provenance and no benchmark.",
    },
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_json(path: Path, payload: Any) -> None:
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _format(files: list[Path]) -> str:
    suffixes = {path.suffix.lower() for path in files}
    has_index = any("index" in path.name.lower() for path in files)
    if ".gguf" in suffixes and ".safetensors" in suffixes:
        return "GGUF + HF sharded"
    if ".gguf" in suffixes:
        return "GGUF"
    if ".safetensors" in suffixes and has_index:
        return "HF sharded"
    if ".safetensors" in suffixes:
        return "safetensors"
    return "unknown"


def _missing_shards(files: list[Path]) -> list[int]:
    present: set[int] = set()
    expected = 0
    pattern = re.compile(r"(\d{5})-of-(\d{5})", re.IGNORECASE)
    for path in files:
        match = pattern.search(path.name)
        if match:
            present.add(int(match.group(1)))
            expected = max(expected, int(match.group(2)))
    return [number for number in range(1, expected + 1) if number not in present]


def build_inventory(model_root: Path, registered_names: set[str]) -> list[dict[str, Any]]:
    """Build the deterministic standalone inventory."""
    inventory: list[dict[str, Any]] = []
    excluded = {"blobs", "manifests", "Model_Cards", "ollama_registry_models"}
    for directory in sorted(model_root.iterdir(), key=lambda path: path.name.lower()):
        if not directory.is_dir() or directory.name in excluded:
            continue
        files = sorted(
            [path for path in directory.iterdir() if path.is_file()],
            key=lambda path: path.name.lower(),
        )
        decision = DECISIONS[directory.name]
        missing = _missing_shards(files)
        names = [path.name.lower() for path in files]
        inventory.append(
            {
                "name": directory.name,
                "path": str(directory),
                "role": MODEL_ROLES[directory.name],
                "format": _format(files),
                "approx_size_bytes": sum(path.stat().st_size for path in files),
                "file_count": len(files),
                "complete": decision["complete"],
                "missing_shard_suspicion": bool(missing)
                or "incomplete" in decision["reason"].lower(),
                "missing_shards": missing,
                "has_tokenizer": any("tokenizer" in name for name in names),
                "has_config": "config.json" in names,
                "has_index": any("index" in name for name in names),
                "has_mmproj": any("mmproj" in name for name in names),
                "already_registered": directory.name in registered_names,
                "known_matching_ollama_alias": decision.get("alias"),
                "recommended_action": decision["action"],
                "reason": decision["reason"],
                "files": [
                    {"name": path.name, "size_bytes": path.stat().st_size}
                    for path in files
                ],
            }
        )
    return inventory


def build_plans(
    inventory: list[dict[str, Any]],
    tags: list[dict[str, Any]],
    benchmark: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Build keep, delete, and manual-review plans."""
    tag_sizes = {row["name"]: int(row["size"]) for row in tags}
    temp_results = {row["model"]: row for row in benchmark["models"]}
    delete_entries = [
        {
            "target_type": "ollama_alias",
            "target": "ollama://qwen3:4b",
            "model": "qwen3:4b",
            "size_bytes": tag_sizes["qwen3:4b"],
            "reason": "Executed registry benchmark scored zero and no active runtime role references it.",
        },
        {
            "target_type": "ollama_alias",
            "target": "ollama://aria-persian:latest",
            "model": "aria-persian:latest",
            "size_bytes": tag_sizes["aria-persian:latest"],
            "reason": "Historical executed alias is weaker than retained Persian role aliases.",
        },
    ]
    for model in sorted(temp_results):
        delete_entries.append(
            {
                "target_type": "ollama_alias",
                "target": f"ollama://{model}",
                "model": model,
                "size_bytes": tag_sizes[model],
                "reason": (
                    "Temporary isolated benchmark alias; benchmark complete and "
                    f"average score={temp_results[model]['average_score']}."
                ),
            }
        )
    for row in inventory:
        if row["recommended_action"] == "safe_delete_candidate_after_approval":
            delete_entries.append(
                {
                    "target_type": "directory",
                    "target": row["path"],
                    "size_bytes": row["approx_size_bytes"],
                    "reason": row["reason"],
                }
            )
    gemma = next(row for row in inventory if row["name"] == "gemma-3-4b-persian-v0")
    gemma_file = next(
        item for item in gemma["files"] if item["name"].lower().endswith(".gguf")
    )
    delete_entries.append(
        {
            "target_type": "file",
            "target": str(Path(gemma["path"]) / gemma_file["name"]),
            "size_bytes": gemma_file["size_bytes"],
            "reason": "SHA-256 exactly matches the aria-persian Ollama model blob.",
        }
    )
    delete_plan = {
        "schema_version": "aria.model-delete-plan.v1",
        "execution_id": "phase73.10-model-pruning",
        "requires_explicit_flag": "ConfirmModelDeletion",
        "requires_backup": True,
        "entries": delete_entries,
        "total_size_bytes": sum(row["size_bytes"] for row in delete_entries),
        "executed": False,
    }

    keep_plan = {
        "schema_version": "aria.model-keep-plan.v1",
        "execution_id": "phase73.10-model-pruning",
        "production_aliases_unchanged": True,
        "capabilities": {
            "Brain real-time": {
                "selected": "aria-brain:latest",
                "backup": "qwen3:8b",
                "risk": "Scoped reasoning quality is weak; qwen3 latency is high.",
            },
            "Brain offline/high-accuracy": {
                "selected": "qwen3:8b",
                "backup": "aria-brain:latest",
                "risk": "Persian exact-answer qualification is absent.",
            },
            "Persian chat": {
                "selected": "aria-persian-chat:latest",
                "backup": "aya-expanse:8b",
                "risk": "No exact Persian reasoning pass.",
            },
            "Persian reasoning": {
                "selected": "aria-brain-persian:latest",
                "backup": "qwen3:8b",
                "risk": "No candidate is production-qualified for Persian reasoning.",
            },
            "Coder": {
                "selected": "aria-coder:latest",
                "backup": "qwen2.5-coder:7b",
                "risk": "Only small static tasks were scored.",
            },
            "Eye English": {
                "selected": "qwen3-vl:4b",
                "backup": "gemma3:4b",
                "risk": "Qwen3-VL failed the Persian fixture.",
            },
            "Eye Persian": {
                "selected": "qwen2.5vl:3b",
                "backup": "gemma3:4b",
                "risk": "Provisional only; average latency was 176 seconds.",
            },
            "Eye fast fallback": {
                "selected": "gemma3:4b",
                "backup": "aria-eye:latest",
                "risk": "Persian OCR quality is weak.",
            },
            "Embedding": {
                "selected": "PartAI/Tooka-SBERT-V2-Large",
                "backup": "PartAI/Tooka-SBERT",
                "risk": "CUDA benchmark is blocked.",
            },
            "STT": {
                "selected": "nezamisafa/whisper-persian-v4",
                "backup": "faster-whisper large-v3",
                "risk": "No qualified runtime or labeled audio benchmark.",
            },
            "Audio": {
                "selected": None,
                "backup": "qwen2-audio-7b-instruct (manual review)",
                "risk": "aria-audio is missing and the loose GGUF is unqualified.",
            },
        },
        "pending_benchmark": [
            row["name"]
            for row in inventory
            if row["recommended_action"] == "keep_pending_benchmark"
        ],
    }
    manual_review = {
        "schema_version": "aria.model-manual-review.v1",
        "execution_id": "phase73.10-model-pruning",
        "entries": [
            row
            for row in inventory
            if row["recommended_action"]
            in {
                "manual_review_required",
                "incomplete_do_not_use",
                "duplicate_pending_delete",
                "keep_pending_benchmark",
            }
        ],
    }
    return keep_plan, delete_plan, manual_review


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-root", type=Path, required=True)
    parser.add_argument("--tags", type=Path, required=True)
    parser.add_argument("--benchmark", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    tags_payload = json.loads(args.tags.read_text(encoding="utf-8-sig"))
    tags = tags_payload["models"] if isinstance(tags_payload, dict) else tags_payload
    benchmark = json.loads(args.benchmark.read_text(encoding="utf-8"))
    registered_names = {row["name"].split(":")[0] for row in tags}
    inventory = build_inventory(args.model_root, registered_names)
    keep_plan, delete_plan, manual_review = build_plans(
        inventory,
        tags,
        benchmark,
    )
    args.output_dir.mkdir(parents=True, exist_ok=True)
    _write_json(args.output_dir / "standalone_inventory.json", inventory)
    _write_json(args.output_dir / "keep_plan.json", keep_plan)
    _write_json(args.output_dir / "delete_plan.json", delete_plan)
    _write_json(args.output_dir / "manual_review.json", manual_review)

    manifest_candidates = [
        "standalone_inventory.json",
        "keep_plan.json",
        "delete_plan.json",
        "delete_plan.ps1",
        "manual_review.json",
        "ollama_tags.json",
        "selected_standalone_hashes.json",
        "temporary_alias_benchmark.json",
        "temporary_alias_benchmark_console.log",
        "temporary_alias_benchmark_manifest.json",
        "temporary_alias_registry.json",
        "create_bench-aria-deepseek-r1-persian-8b.log",
        "create_bench-aria-persian-qwen3-4b.log",
        "modelfiles/Modelfile.bench-aria-deepseek-r1-persian-8b",
        "modelfiles/Modelfile.bench-aria-persian-qwen3-4b",
        "run_temporary_alias_benchmark.py",
    ]
    manifest_files = [
        name for name in manifest_candidates if (args.output_dir / name).is_file()
    ]
    manifest = {
        "schema_version": "aria.model-pruning-manifest.v1",
        "execution_id": "phase73.10-model-pruning",
        "generated_at": datetime.now(UTC).isoformat(),
        "files": [
            {
                "path": name,
                "size_bytes": (args.output_dir / name).stat().st_size,
                "sha256": _sha256(args.output_dir / name),
            }
            for name in manifest_files
        ],
    }
    _write_json(args.output_dir / "manifest.json", manifest)
    print(
        json.dumps(
            {
                "inventory": len(inventory),
                "delete_entries": len(delete_plan["entries"]),
                "manual_review": len(manual_review["entries"]),
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
