"""Apply benchmark outputs to adaptive LLM routing state."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from aria.config import get_settings
from aria.core.llm.router import Language, TaskType, get_llm_router


def _task_quality(result: dict, key: str) -> float:
    section = result.get(key, {})
    raw = section.get("score", 0.0)
    try:
        return max(0.0, min(1.0, float(raw)))
    except (TypeError, ValueError):
        return 0.0


def _task_latency(result: dict, key: str) -> int:
    if key == "coding":
        value = result.get("coding", {}).get("latency_ms")
    else:
        value = result.get(key, {}).get("avg_latency_ms")
    try:
        return max(1, int(value))
    except (TypeError, ValueError):
        return 2500


def apply(report_path: Path, repeat: int) -> int:
    payload = json.loads(report_path.read_text(encoding="utf-8"))
    results = payload.get("results", [])
    if not isinstance(results, list) or not results:
        print(f"No benchmark results found in {report_path}")
        return 1

    settings = get_settings().llm
    if not settings.adaptive_routing.enabled:
        print("Adaptive routing is disabled in config/llm.yaml; nothing to update.")
        return 0

    router = get_llm_router()
    for row in results:
        model = str(row.get("model") or "").strip()
        if not model:
            continue
        coding_quality = _task_quality(row, "coding")
        english_quality = _task_quality(row, "english")
        persian_quality = _task_quality(row, "persian")
        for _ in range(max(1, repeat)):
            router.observe_outcome(
                model=model,
                task_type=TaskType.CODING,
                language=Language.EN,
                success=coding_quality >= 0.6,
                quality=coding_quality,
                latency_ms=_task_latency(row, "coding"),
            )
            router.observe_outcome(
                model=model,
                task_type=TaskType.GENERAL,
                language=Language.EN,
                success=english_quality >= 0.6,
                quality=english_quality,
                latency_ms=_task_latency(row, "english"),
            )
            router.observe_outcome(
                model=model,
                task_type=TaskType.GENERAL,
                language=Language.FA,
                success=persian_quality >= 0.6,
                quality=persian_quality,
                latency_ms=_task_latency(row, "persian"),
            )

    print(
        "Adaptive routing state updated:",
        settings.adaptive_routing.state_path,
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Ingest benchmark report into adaptive routing state."
    )
    parser.add_argument(
        "--input",
        default="reports/llm-benchmark.json",
        help="Path to benchmark JSON produced by benchmark_runtime_models.py",
    )
    parser.add_argument(
        "--repeat",
        type=int,
        default=2,
        help="Synthetic sample multiplier per benchmark row",
    )
    args = parser.parse_args()

    return apply(Path(args.input), args.repeat)


if __name__ == "__main__":
    raise SystemExit(main())
