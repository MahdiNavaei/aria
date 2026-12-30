"""Apply benchmark outputs to adaptive LLM routing state."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from aria.config import get_settings
from aria.core.llm.router import Language, TaskType, get_llm_router


def _task_quality(result: dict, key: str) -> float | None:
    section = result.get(key, {})
    if key == "coding" and section.get("status") != "measured":
        return None
    if section.get("errors") or section.get("error"):
        return None
    raw = section.get("score")
    try:
        return max(0.0, min(1.0, float(raw)))
    except (TypeError, ValueError):
        return None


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
    if payload.get("benchmark_schema_version") != 2:
        print("Unverified legacy benchmark; routing state not updated.")
        return 1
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
            for key, task, language, quality in (
                ("coding", TaskType.CODING, Language.EN, coding_quality),
                ("english", TaskType.GENERAL, Language.EN, english_quality),
                ("persian", TaskType.GENERAL, Language.FA, persian_quality),
            ):
                if quality is None:
                    continue
                router.observe_outcome(
                    model=model,
                    task_type=task,
                    language=language,
                    success=quality >= 0.6,
                    quality=quality,
                    latency_ms=_task_latency(row, key),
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
        default=1,
        help="Explicit sample multiplier per measured benchmark row",
    )
    args = parser.parse_args()

    return apply(Path(args.input), args.repeat)


if __name__ == "__main__":
    raise SystemExit(main())
