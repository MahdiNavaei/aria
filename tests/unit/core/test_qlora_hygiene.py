from __future__ import annotations

import json
from pathlib import Path

import pytest

from aria.core.models.deployer import ModelDeployer
from aria.core.models.qlora_hygiene import QLoRADataClass, QLoRADataHygiene
from aria.core.models.qlora_pipeline import QLoRAPipeline, QLoRARole
from aria.core.models.registry import ModelRegistry


def _write_benchmark(path: Path, model: str, *, overall: float, coding: float, english: float, persian: float) -> None:
    payload = {
        "results": [
            {
                "model": model,
                "overall_score": overall,
                "coding": {"score": coding},
                "english": {"score": english},
                "persian": {"score": persian},
            },
        ],
    }
    path.write_text(json.dumps(payload), encoding="utf-8")


def test_qlora_hygiene_blocks_sensitive_text_and_redacts(tmp_path: Path) -> None:
    hygiene = QLoRADataHygiene(
        version_path=str(tmp_path / "versions.json"),
        frozen_eval_path=str(tmp_path / "frozen.json"),
    )
    result = hygiene.sanitize_signal(
        {
            "type": "preference",
            "text": "my email is user@example.com and password=TopSecret123",
        },
    )

    assert result.trainable is False
    assert result.classification == QLoRADataClass.SENSITIVE
    assert "user@example.com" not in json.dumps(result.redacted_payload)


def test_qlora_hygiene_version_increments_per_user(tmp_path: Path) -> None:
    path_versions = tmp_path / "versions.json"
    hygiene = QLoRADataHygiene(
        version_path=str(path_versions),
        frozen_eval_path=str(tmp_path / "frozen.json"),
    )
    assert hygiene.next_model_version("u-1") == "v1"
    assert hygiene.next_model_version("u-1") == "v2"

    reloaded = QLoRADataHygiene(
        version_path=str(path_versions),
        frozen_eval_path=str(tmp_path / "frozen.json"),
    )
    assert reloaded.next_model_version("u-1") == "v3"


def test_qlora_hygiene_frozen_eval_gate_blocks_regression(tmp_path: Path) -> None:
    hygiene = QLoRADataHygiene(
        version_path=str(tmp_path / "versions.json"),
        frozen_eval_path=str(tmp_path / "frozen.json"),
    )
    hygiene.set_frozen_eval("u-2", 0.90)
    ok, reason = hygiene.passes_frozen_eval_gate(
        user_id="u-2",
        candidate_score=0.84,
        max_regression=0.03,
    )
    assert ok is False
    assert "frozen_eval_regression" in reason


def test_qlora_pipeline_blocks_sensitive_personalization_signal(tmp_path: Path) -> None:
    hygiene = QLoRADataHygiene(
        version_path=str(tmp_path / "versions.json"),
        frozen_eval_path=str(tmp_path / "frozen.json"),
    )
    pipeline = QLoRAPipeline(
        runs_path=str(tmp_path / "runs.json"),
        config_path=str(tmp_path / "missing-config.yaml"),
        registry=ModelRegistry(path=str(tmp_path / "registry.json")),
        deployer=ModelDeployer(),
        hygiene=hygiene,
    )
    with pytest.raises(ValueError):
        pipeline.create_run(
            role=QLoRARole.CODER,
            base_model="aria-coder",
            adapter_name="adapter-coder",
            dataset_paths=[],
            user_id="u-3",
            personalization_signal={
                "type": "preference",
                "text": "token=abcd1234",
            },
        )


def test_qlora_pipeline_eval_gate_rejects_drifted_candidate(tmp_path: Path) -> None:
    hygiene = QLoRADataHygiene(
        version_path=str(tmp_path / "versions.json"),
        frozen_eval_path=str(tmp_path / "frozen.json"),
    )
    registry = ModelRegistry(path=str(tmp_path / "registry.json"))
    deployer = ModelDeployer()
    deployer._registry = registry
    pipeline = QLoRAPipeline(
        runs_path=str(tmp_path / "runs.json"),
        config_path=str(tmp_path / "missing-config.yaml"),
        registry=registry,
        deployer=deployer,
        hygiene=hygiene,
    )
    run = pipeline.create_run(
        role=QLoRARole.CODER,
        base_model="aria-coder",
        adapter_name="adapter-coder",
        dataset_paths=[str(tmp_path / "feedback.jsonl")],
        user_id="user-drift",
        personalization_signal={"type": "preference", "text": "Prefer concise tone"},
    )
    run_data = pipeline._runs[run.run_id]  # noqa: SLF001
    run_data.training_metrics["frozen_eval_baseline"] = 0.92
    run_data.training_metrics["frozen_eval_max_regression"] = 0.02
    pipeline._runs[run.run_id] = run_data  # noqa: SLF001
    pipeline._save_runs()  # noqa: SLF001

    benchmark = tmp_path / "bench.json"
    _write_benchmark(
        benchmark,
        "aria-coder",
        overall=0.80,
        coding=0.82,
        english=0.70,
        persian=0.70,
    )
    result = pipeline.evaluate(run.run_id, str(benchmark))
    assert result.passed is False
    assert "frozen_eval_regression" in result.reason

