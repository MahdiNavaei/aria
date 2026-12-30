from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

from aria.core.models.deployer import ModelDeployer
from aria.core.models.qlora_pipeline import QLoRAPipeline, QLoRARole
from aria.core.models.registry import ModelRegistry


def _write_benchmark(
    path: Path, model: str, *, overall: float, coding: float, english: float, persian: float
) -> None:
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


def test_qlora_pipeline_promotes_coder_run(tmp_path: Path) -> None:
    registry = ModelRegistry(path=str(tmp_path / "registry.json"))
    deployer = ModelDeployer()
    deployer._registry = registry
    pipeline = QLoRAPipeline(
        runs_path=str(tmp_path / "runs.json"),
        config_path=str(tmp_path / "missing-qlora-config.yaml"),
        registry=registry,
        deployer=deployer,
    )

    run = pipeline.create_run(
        role=QLoRARole.CODER,
        base_model="aria-coder",
        adapter_name="adapter-coder",
        dataset_paths=[str(tmp_path / "coder-feedback.jsonl")],
    )
    command = pipeline.build_training_command(run.run_id, output_dir=str(tmp_path / "artifacts"))
    assert "--use_peft true" in command
    assert "adapter-coder" in command
    assert "--max_steps" in command
    pipeline.mark_trained(run.run_id, metrics={"loss": 1.23})

    benchmark = tmp_path / "bench.json"
    _write_benchmark(benchmark, "aria-coder", overall=0.78, coding=0.81, english=0.70, persian=0.66)
    eval_result = pipeline.evaluate(run.run_id, str(benchmark))
    assert eval_result.passed is True

    promoted = pipeline.promote(run.run_id, provider="vllm")
    assert promoted["slot"] == "evaluator"
    assert promoted["model_id"].startswith("adapter-coder:")
    assert registry.get(promoted["model_id"]) is not None


def test_qlora_pipeline_blocks_failed_run(tmp_path: Path) -> None:
    registry = ModelRegistry(path=str(tmp_path / "registry.json"))
    deployer = ModelDeployer()
    deployer._registry = registry
    pipeline = QLoRAPipeline(
        runs_path=str(tmp_path / "runs.json"),
        config_path=str(tmp_path / "missing-qlora-config.yaml"),
        registry=registry,
        deployer=deployer,
    )
    run = pipeline.create_run(
        role=QLoRARole.BRAIN_PERSIAN,
        base_model="aria-persian-chat",
        adapter_name="adapter-fa",
        dataset_paths=[],
    )
    benchmark = tmp_path / "bench.json"
    _write_benchmark(
        benchmark, "aria-persian-chat", overall=0.73, coding=0.2, english=0.7, persian=0.60
    )
    eval_result = pipeline.evaluate(run.run_id, str(benchmark))
    assert eval_result.passed is False

    try:
        pipeline.promote(run.run_id, provider="vllm")
        raised = False
    except ValueError:
        raised = True
    assert raised is True


def test_qlora_pipeline_failure_requeue_cycle(tmp_path: Path) -> None:
    registry = ModelRegistry(path=str(tmp_path / "registry.json"))
    deployer = ModelDeployer()
    deployer._registry = registry
    pipeline = QLoRAPipeline(
        runs_path=str(tmp_path / "runs.json"),
        config_path=str(tmp_path / "missing-qlora-config.yaml"),
        registry=registry,
        deployer=deployer,
    )
    run = pipeline.create_run(
        role=QLoRARole.CODER,
        base_model="aria-coder",
        adapter_name="adapter-coder",
        dataset_paths=[],
    )
    assert pipeline.next_pending_run() is not None

    running = pipeline.mark_running(run.run_id, command="python -m trl.scripts.sft")
    assert running.status == "running"
    assert running.attempts == 1

    failed = pipeline.mark_training_failed(run.run_id, error="oom")
    assert failed.status == "failed"
    assert failed.next_retry_at is not None

    # while backoff is active, it should not be picked
    assert pipeline.next_pending_run() is None

    requeued = pipeline.requeue(run.run_id)
    assert requeued.status == "planned"
    assert pipeline.next_pending_run() is not None


def test_qlora_pipeline_priority_order(tmp_path: Path) -> None:
    registry = ModelRegistry(path=str(tmp_path / "registry.json"))
    deployer = ModelDeployer()
    deployer._registry = registry
    pipeline = QLoRAPipeline(
        runs_path=str(tmp_path / "runs.json"),
        config_path=str(tmp_path / "missing-qlora-config.yaml"),
        registry=registry,
        deployer=deployer,
    )
    pipeline.create_run(
        role=QLoRARole.BRAIN,
        base_model="aria-brain",
        adapter_name="adapter-brain-low",
        dataset_paths=[],
        priority=200,
    )
    high = pipeline.create_run(
        role=QLoRARole.BRAIN,
        base_model="aria-brain",
        adapter_name="adapter-brain-high",
        dataset_paths=[],
        priority=10,
    )
    picked = pipeline.next_pending_run()
    assert picked is not None
    assert picked.run_id == high.run_id


def test_qlora_pipeline_chunk_progress_to_trained(tmp_path: Path) -> None:
    registry = ModelRegistry(path=str(tmp_path / "registry.json"))
    deployer = ModelDeployer()
    deployer._registry = registry
    pipeline = QLoRAPipeline(
        runs_path=str(tmp_path / "runs.json"),
        config_path=str(tmp_path / "missing-qlora-config.yaml"),
        registry=registry,
        deployer=deployer,
    )
    run = pipeline.create_run(
        role=QLoRARole.CODER,
        base_model="aria-coder",
        adapter_name="adapter-coder",
        dataset_paths=[],
        priority=50,
    )
    run.training_metrics["target_steps"] = 20
    run.training_metrics["chunk_max_steps"] = 10
    pipeline._runs[run.run_id] = run
    pipeline._save_runs()

    first = pipeline.mark_training_chunk_complete(run.run_id, chunk_steps=10, duration_sec=30)
    assert first.status == "planned"
    assert first.training_metrics["completed_steps"] == 10

    second = pipeline.mark_training_chunk_complete(run.run_id, chunk_steps=10, duration_sec=30)
    assert second.status == "trained"
    assert second.training_metrics["completed_steps"] == 20


def test_qlora_pipeline_pressure_pause(tmp_path: Path) -> None:
    registry = ModelRegistry(path=str(tmp_path / "registry.json"))
    deployer = ModelDeployer()
    deployer._registry = registry
    pipeline = QLoRAPipeline(
        runs_path=str(tmp_path / "runs.json"),
        config_path=str(tmp_path / "missing-qlora-config.yaml"),
        registry=registry,
        deployer=deployer,
    )
    run = pipeline.create_run(
        role=QLoRARole.CODER,
        base_model="aria-coder",
        adapter_name="adapter-coder",
        dataset_paths=[],
        priority=20,
    )
    paused = pipeline.mark_training_paused(run.run_id, reason="cpu_busy", cooldown_seconds=120)
    assert paused.status == "planned"
    assert paused.next_retry_at is not None
    assert paused.training_metrics.get("pause_reason") == "cpu_busy"


def test_qlora_pipeline_create_run_ids_are_unique(tmp_path: Path) -> None:
    registry = ModelRegistry(path=str(tmp_path / "registry.json"))
    deployer = ModelDeployer()
    deployer._registry = registry
    pipeline = QLoRAPipeline(
        runs_path=str(tmp_path / "runs.json"),
        config_path=str(tmp_path / "missing-qlora-config.yaml"),
        registry=registry,
        deployer=deployer,
    )

    first = pipeline.create_run(
        role=QLoRARole.CODER,
        base_model="aria-coder",
        adapter_name="adapter-a",
        dataset_paths=[],
    )
    second = pipeline.create_run(
        role=QLoRARole.CODER,
        base_model="aria-coder",
        adapter_name="adapter-b",
        dataset_paths=[],
    )
    assert first.run_id != second.run_id
    assert len(pipeline.list_runs()) == 2


def test_qlora_pipeline_command_quotes_native_paths(tmp_path: Path) -> None:
    registry = ModelRegistry(path=str(tmp_path / "registry.json"))
    deployer = ModelDeployer()
    deployer._registry = registry
    pipeline = QLoRAPipeline(
        runs_path=str(tmp_path / "runs.json"),
        config_path=str(tmp_path / "missing-qlora-config.yaml"),
        registry=registry,
        deployer=deployer,
    )
    run = pipeline.create_run(
        role=QLoRARole.CODER,
        base_model="aria-coder",
        adapter_name="adapter-coder",
        dataset_paths=["data/with space/feedback.jsonl"],
    )
    args, command = pipeline.prepare_training_execution(
        run.run_id, output_dir=str(tmp_path / "with space" / "artifacts")
    )
    assert args[args.index("--dataset_name") + 1] == "data/with space/feedback.jsonl"
    assert (
        Path(args[args.index("--output_dir") + 1])
        == tmp_path / "with space" / "artifacts" / "adapter-coder" / run.run_id
    )
    if os.name == "nt":
        assert command == subprocess.list2cmdline(args)
        assert '"data/with space/feedback.jsonl"' in command
    else:
        assert shlex.split(command) == args
        assert "'data/with space/feedback.jsonl'" in command


def test_qlora_pipeline_build_training_args_uses_active_python(tmp_path: Path) -> None:
    registry = ModelRegistry(path=str(tmp_path / "registry.json"))
    deployer = ModelDeployer()
    deployer._registry = registry
    pipeline = QLoRAPipeline(
        runs_path=str(tmp_path / "runs.json"),
        config_path=str(tmp_path / "missing-qlora-config.yaml"),
        registry=registry,
        deployer=deployer,
    )
    run = pipeline.create_run(
        role=QLoRARole.CODER,
        base_model="aria-coder",
        adapter_name="adapter-coder",
        dataset_paths=["data/with space/feedback.jsonl"],
    )
    args = pipeline.build_training_args(run.run_id, output_dir="data/with space/artifacts")

    assert args[0] == (sys.executable or "python")
    assert args[1:3] == ["-m", "trl.scripts.sft"]
    assert "data/with space/feedback.jsonl" in args
    assert '"data/with space/feedback.jsonl"' not in args


def test_qlora_pipeline_evaluate_handles_non_dict_score_payloads(tmp_path: Path) -> None:
    registry = ModelRegistry(path=str(tmp_path / "registry.json"))
    deployer = ModelDeployer()
    deployer._registry = registry
    pipeline = QLoRAPipeline(
        runs_path=str(tmp_path / "runs.json"),
        config_path=str(tmp_path / "missing-qlora-config.yaml"),
        registry=registry,
        deployer=deployer,
    )
    run = pipeline.create_run(
        role=QLoRARole.CODER,
        base_model="aria-coder",
        adapter_name="adapter-coder",
        dataset_paths=[],
    )
    benchmark = tmp_path / "bench.json"
    benchmark.write_text(
        json.dumps(
            {
                "results": [
                    {
                        "model": "aria-coder",
                        "overall_score": "0.8",
                        "coding": "0.81",
                        "english": {"score": 0.72},
                        "persian": {"score": 0.71},
                    },
                ],
            },
        ),
        encoding="utf-8",
    )

    eval_result = pipeline.evaluate(run.run_id, str(benchmark))
    assert eval_result.overall == 0.8
    assert eval_result.coding == 0.81


def test_qlora_pipeline_rejects_benchmark_without_matching_model(tmp_path: Path) -> None:
    registry = ModelRegistry(path=str(tmp_path / "registry.json"))
    deployer = ModelDeployer()
    deployer._registry = registry
    pipeline = QLoRAPipeline(
        runs_path=str(tmp_path / "runs.json"),
        config_path=str(tmp_path / "missing-qlora-config.yaml"),
        registry=registry,
        deployer=deployer,
    )
    run = pipeline.create_run(
        role=QLoRARole.CODER,
        base_model="aria-coder",
        adapter_name="adapter-coder",
        dataset_paths=[],
    )
    benchmark = tmp_path / "bench.json"
    benchmark.write_text(
        json.dumps(
            {
                "results": [
                    {
                        "model": "different-a",
                        "overall_score": "N/A",
                        "coding": {"score": 0.1},
                        "english": {"score": 0.1},
                        "persian": {"score": 0.1},
                    },
                    {
                        "model": "different-b",
                        "overall_score": 0.77,
                        "coding": {"score": 0.82},
                        "english": {"score": 0.7},
                        "persian": {"score": 0.7},
                    },
                ],
            },
        ),
        encoding="utf-8",
    )

    try:
        pipeline.evaluate(run.run_id, str(benchmark))
        raised = False
    except ValueError as exc:
        raised = True
        assert "Benchmark result for the current run is missing" in str(exc)
    assert raised is True


def test_qlora_pipeline_rejects_out_of_range_scores(tmp_path: Path) -> None:
    registry = ModelRegistry(path=str(tmp_path / "registry.json"))
    deployer = ModelDeployer()
    deployer._registry = registry
    pipeline = QLoRAPipeline(
        runs_path=str(tmp_path / "runs.json"),
        config_path=str(tmp_path / "missing-qlora-config.yaml"),
        registry=registry,
        deployer=deployer,
    )
    run = pipeline.create_run(
        role=QLoRARole.CODER,
        base_model="aria-coder",
        adapter_name="adapter-coder",
        dataset_paths=[],
    )
    benchmark = tmp_path / "bench.json"
    benchmark.write_text(
        json.dumps(
            {
                "results": [
                    {
                        "model": "aria-coder",
                        "overall_score": 1.2,
                        "coding": {"score": 0.82},
                        "english": {"score": 0.7},
                        "persian": {"score": 0.7},
                    },
                ],
            },
        ),
        encoding="utf-8",
    )

    try:
        pipeline.evaluate(run.run_id, str(benchmark))
        raised = False
    except ValueError as exc:
        raised = True
        assert "out of range" in str(exc)
    assert raised is True
