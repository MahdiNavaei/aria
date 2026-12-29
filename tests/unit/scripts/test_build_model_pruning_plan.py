"""Tests for the Phase 73.10 model pruning plan builder."""

from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPT = Path("scripts/demo/build_model_pruning_plan.py").resolve()
SPEC = importlib.util.spec_from_file_location("build_model_pruning_plan", SCRIPT)
assert SPEC is not None
assert SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_missing_shards_detects_partial_set(tmp_path: Path) -> None:
    files = [
        tmp_path / "model-00001-of-00003.safetensors",
        tmp_path / "model-00003-of-00003.safetensors",
    ]
    assert MODULE._missing_shards(files) == [2]


def test_every_known_model_has_governed_decision() -> None:
    assert set(MODULE.MODEL_ROLES) == set(MODULE.DECISIONS)
    allowed = {
        "keep_registered",
        "keep_pending_benchmark",
        "register_for_benchmark",
        "incomplete_do_not_use",
        "duplicate_pending_delete",
        "safe_delete_candidate_after_approval",
        "manual_review_required",
    }
    assert {row["action"] for row in MODULE.DECISIONS.values()} <= allowed


def test_delete_plan_is_guarded_and_excludes_production_aliases() -> None:
    inventory = [
        {
            "name": "sbhnmb-qwen3-4b-persian-ctg",
            "path": r"E:\Programs\.ollama\models\sbhnmb-qwen3-4b-persian-ctg",
            "recommended_action": "safe_delete_candidate_after_approval",
            "approx_size_bytes": 10,
            "reason": "benchmarked",
            "files": [],
        },
        {
            "name": "gemma-3-4b-persian-v0",
            "path": r"E:\Programs\.ollama\models\gemma-3-4b-persian-v0",
            "recommended_action": "duplicate_pending_delete",
            "approx_size_bytes": 20,
            "reason": "duplicate",
            "files": [{"name": "model.gguf", "size_bytes": 20}],
        },
    ]
    tags = [
        {"name": "qwen3:4b", "size": 1},
        {"name": "aria-persian:latest", "size": 2},
        {"name": "bench-aria-persian-qwen3-4b:latest", "size": 3},
    ]
    benchmark = {
        "models": [
            {
                "model": "bench-aria-persian-qwen3-4b:latest",
                "average_score": 0.2,
            }
        ]
    }
    _, delete_plan, _ = MODULE.build_plans(inventory, tags, benchmark)
    assert delete_plan["requires_explicit_flag"] == "ConfirmModelDeletion"
    assert delete_plan["executed"] is False
    models = {row.get("model") for row in delete_plan["entries"]}
    assert "aria-brain:latest" not in models
    assert "aria-coder:latest" not in models
