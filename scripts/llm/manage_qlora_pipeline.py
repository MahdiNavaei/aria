"""Manage QLoRA continual pipeline (plan/eval/promote)."""

from __future__ import annotations

import argparse
import json

from aria.core.models.deployer import DeploymentStrategy
from aria.core.models.qlora_pipeline import QLoRAPipeline, QLoRARole


def _parse_role(value: str) -> QLoRARole:
    try:
        return QLoRARole(value.strip().lower())
    except ValueError as exc:
        choices = ", ".join(item.value for item in QLoRARole)
        msg = f"Invalid role '{value}'. Expected one of: {choices}"
        raise argparse.ArgumentTypeError(msg) from exc


def main() -> int:
    parser = argparse.ArgumentParser(description="QLoRA pipeline manager.")
    sub = parser.add_subparsers(dest="command", required=True)

    create = sub.add_parser("create", help="Create one QLoRA run plan.")
    create.add_argument("--role", type=_parse_role, required=True)
    create.add_argument("--base-model", required=True)
    create.add_argument("--adapter-name", required=True)
    create.add_argument("--dataset", action="append", default=[], help="Dataset path (repeatable).")
    create.add_argument(
        "--priority", type=int, default=100, help="Lower number means higher priority."
    )

    trained = sub.add_parser("mark-trained", help="Mark run as trained.")
    trained.add_argument("--run-id", required=True)
    trained.add_argument(
        "--metrics-json", default="", help="Optional training metrics JSON string."
    )

    build_train = sub.add_parser(
        "build-train-cmd", help="Generate recommended TRL+PEFT training command."
    )
    build_train.add_argument("--run-id", required=True)
    build_train.add_argument("--output-dir", default="data/qlora/artifacts")

    evaluate = sub.add_parser("evaluate", help="Evaluate run against benchmark file.")
    evaluate.add_argument("--run-id", required=True)
    evaluate.add_argument("--benchmark", default="reports/llm-benchmark.json")

    promote = sub.add_parser("promote", help="Promote evaluated run to registry/deployment.")
    promote.add_argument("--run-id", required=True)
    promote.add_argument("--provider", default="vllm")
    promote.add_argument(
        "--strategy",
        default=DeploymentStrategy.BLUE_GREEN.value,
        choices=[item.value for item in DeploymentStrategy],
    )
    promote.add_argument("--memory-gb", type=float, default=0.0)

    list_cmd = sub.add_parser("list", help="List pipeline runs.")
    list_cmd.add_argument("--json", action="store_true")

    args = parser.parse_args()
    pipeline = QLoRAPipeline()

    if args.command == "create":
        run = pipeline.create_run(
            role=args.role,
            base_model=args.base_model,
            adapter_name=args.adapter_name,
            dataset_paths=list(args.dataset),
            priority=args.priority,
        )
        print(json.dumps(run.model_dump(mode="json"), ensure_ascii=False, indent=2))
        return 0

    if args.command == "mark-trained":
        metrics = {}
        if args.metrics_json.strip():
            metrics = json.loads(args.metrics_json)
        run = pipeline.mark_trained(args.run_id, metrics=metrics)
        print(json.dumps(run.model_dump(mode="json"), ensure_ascii=False, indent=2))
        return 0

    if args.command == "build-train-cmd":
        cmd = pipeline.build_training_command(args.run_id, output_dir=args.output_dir)
        print(cmd)
        return 0

    if args.command == "evaluate":
        result = pipeline.evaluate(args.run_id, args.benchmark)
        print(json.dumps(result.model_dump(mode="json"), ensure_ascii=False, indent=2))
        return 0

    if args.command == "promote":
        result = pipeline.promote(
            args.run_id,
            provider=args.provider,
            strategy=DeploymentStrategy(args.strategy),
            memory_gb=(args.memory_gb if args.memory_gb > 0 else None),
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    runs = pipeline.list_runs()
    if args.json:
        print(
            json.dumps(
                [item.model_dump(mode="json") for item in runs], ensure_ascii=False, indent=2
            )
        )
    else:
        for item in runs:
            print(
                f"{item.run_id} | role={item.role.value} | base={item.base_model} | "
                f"adapter={item.adapter_name} | status={item.status}",
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
