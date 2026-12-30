"""Benchmark local Ollama models for quality + speed.

Outputs:
- JSON machine-readable report
- Markdown summary report
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import requests
import yaml

OLLAMA_API = "http://localhost:11434/api/chat"


@dataclass(slots=True)
class TextTask:
    name: str
    prompt: str
    validator: Callable[[str], bool]


def _chat(model: str, prompt: str, *, num_predict: int = 256, temperature: float = 0.0) -> dict:
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "options": {"temperature": temperature, "num_predict": num_predict},
    }
    start = time.perf_counter()
    response = requests.post(OLLAMA_API, json=payload, timeout=240)
    latency_ms = int((time.perf_counter() - start) * 1000)
    if response.status_code != 200:
        return {"ok": False, "error": response.text[:400], "latency_ms": latency_ms}

    body = response.json()
    text = (body.get("message", {}) or {}).get("content", "") or ""
    eval_count = int(body.get("eval_count") or 0)
    eval_duration = int(body.get("eval_duration") or 0)
    tps = (eval_count / (eval_duration / 1e9)) if eval_duration > 0 else None
    return {
        "ok": True,
        "text": text.strip(),
        "latency_ms": latency_ms,
        "tokens": eval_count,
        "tps": round(tps, 2) if tps is not None else None,
    }


def _extract_code(text: str) -> str:
    block = re.search(r"```(?:python)?\s*(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
    return block.group(1).strip() if block else text.strip()


def _coding_score(model: str) -> dict:
    prompt = (
        "Return only Python code. Implement:\n"
        "1) two_sum(nums, target) -> tuple(i,j) for first i<j pair, else None.\n"
        "2) longest_common_prefix(words) -> shared prefix; empty list => ''."
    )
    out = _chat(model, prompt, num_predict=700, temperature=0.0)
    # Do not execute model output on the host. A subprocess alone is not
    # a sandbox. Keep the generation observation, but never invent a
    # functional score until a verified isolated evaluator is available.
    observation = {
        "status": "not_scored",
        "score": None,
        "passed": None,
        "total": 8,
        "latency_ms": out["latency_ms"],
        "tps": out.get("tps"),
        "reason": "isolated_code_evaluator_not_available",
        "syntax_valid": False,
        "expected_functions_present": False,
    }
    if not out["ok"]:
        observation["error"] = out["error"]
        return observation
    code = _extract_code(out["text"])
    if len(code.encode("utf-8")) > 32768:
        observation["error"] = "generated_code_exceeds_static_parse_budget"
        return observation
    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError, RecursionError):
        observation["error"] = "invalid_python_syntax"
        return observation
    names = {node.name for node in tree.body if isinstance(node, ast.FunctionDef)}
    observation["syntax_valid"] = True
    observation["expected_functions_present"] = {"two_sum", "longest_common_prefix"}.issubset(names)
    return observation


def _text_score(model: str, tasks: list[TextTask], *, num_predict: int = 128) -> dict:
    passed = 0
    latencies: list[int] = []
    tps_values: list[float] = []
    errors: list[str] = []
    for task in tasks:
        out = _chat(model, task.prompt, num_predict=num_predict, temperature=0.0)
        latencies.append(int(out.get("latency_ms", 0)))
        if out.get("tps") is not None:
            tps_values.append(float(out["tps"]))
        if not out["ok"]:
            errors.append(f"{task.name}: {out['error']}")
            continue
        if task.validator(out["text"]):
            passed += 1

    total = len(tasks)
    return {
        "score": (passed / total) if total else 0.0,
        "passed": passed,
        "total": total,
        "avg_latency_ms": int(sum(latencies) / len(latencies)) if latencies else 0,
        "avg_tps": round(sum(tps_values) / len(tps_values), 2) if tps_values else None,
        "errors": errors,
    }


def _default_models() -> list[str]:
    llm_path = Path("config/llm.yaml")
    if not llm_path.exists():
        return ["aria-brain", "aria-coder", "aria-persian-chat", "aria-eye"]
    data = yaml.safe_load(llm_path.read_text(encoding="utf-8")) or {}
    models = data.get("llm", {}).get("ollama", {}).get("models", {})
    candidates = [
        models.get("brain"),
        models.get("coder"),
        models.get("brain_persian"),
        models.get("eye"),
    ]
    deduped: list[str] = []
    for model in candidates:
        if isinstance(model, str) and model and model not in deduped:
            deduped.append(model)
    return deduped or ["aria-brain", "aria-coder", "aria-persian-chat", "aria-eye"]


def _overall_score(coding: float | None, english: float, persian: float, avg_latency_ms: int) -> float | None:
    # An unmeasured coding component invalidates the combined ranking.
    if coding is None:
        return None
    # Balance quality-heavy weighting while still rewarding speed.
    quality = (coding * 0.45) + (english * 0.30) + (persian * 0.25)
    latency_penalty = min(avg_latency_ms / 5000.0, 0.2)  # max 0.2 penalty
    return max(quality - latency_penalty, 0.0)


def _to_markdown(report: dict) -> str:
    lines = [
        "# LLM Runtime Benchmark",
        "",
        f"- Generated at: `{report['generated_at']}`",
        "",
        "Coding: generation-only inspection; functional evaluation not scored without isolation.",
        "",
        "| Model | Overall | Coding | English | Persian | Avg Latency (ms) | Avg TPS |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    def display_score(value: float | None) -> str:
        return "not scored" if value is None else f"{value:.3f}"

    for row in report["results"]:
        lines.append(
            "| {model} | {overall} | {coding} | {english:.3f} | {persian:.3f} | {latency} | {tps} |".format(
                model=row["model"],
                overall=display_score(row["overall_score"]),
                coding=display_score(row["coding"]["score"]),
                english=row["english"]["score"],
                persian=row["persian"]["score"],
                latency=row["avg_latency_ms"],
                tps=row["avg_tps"] if row["avg_tps"] is not None else "-",
            ),
        )
    return "\n".join(lines) + "\n"


def run(models: list[str]) -> dict:
    english_tasks = [
        TextTask("math_1", "What is 17 * 13? Reply with the number only.", lambda text: "221" in text),
        TextTask(
            "logic_1",
            "If all A are B and some B are C, must some A be C? Reply only yes or no.",
            lambda text: "no" in text.lower(),
        ),
        TextTask("unit_1", "Convert 3.5 hours to minutes. Number only.", lambda text: "210" in text),
    ]
    persian_tasks = [
        TextTask("fa_math_1", "اگر قیمت 500 و سود 20 درصد باشد، قیمت نهایی چند است؟ فقط عدد.", lambda text: "600" in text),
        TextTask("fa_math_2", "حاصل 2^10 چیست؟ فقط عدد.", lambda text: "1024" in text),
        TextTask(
            "fa_logic_1",
            "اگر همه Aها B باشند و بعضی Bها C باشند، آیا حتما بعضی Aها C هستند؟ فقط «بله» یا «خیر».",
            lambda text: "خیر" in text,
        ),
    ]

    results: list[dict] = []
    for model in models:
        coding = _coding_score(model)
        english = _text_score(model, english_tasks)
        persian = _text_score(model, persian_tasks)
        avg_latency_ms = int(
            (
                coding.get("latency_ms", 0)
                + english.get("avg_latency_ms", 0)
                + persian.get("avg_latency_ms", 0)
            )
            / 3
        )
        tps_values = [value for value in [coding.get("tps"), english.get("avg_tps"), persian.get("avg_tps")] if value is not None]
        avg_tps = round(sum(tps_values) / len(tps_values), 2) if tps_values else None
        overall = _overall_score(coding["score"], english["score"], persian["score"], avg_latency_ms)

        results.append(
            {
                "model": model,
                "overall_score": round(overall, 4) if overall is not None else None,
                "avg_latency_ms": avg_latency_ms,
                "avg_tps": avg_tps,
                "coding": coding,
                "english": english,
                "persian": persian,
            },
        )

    # Rank only genuinely measured complete rows. Generation-only rows
    # preserve the requested order and cannot become the winner.
    results.sort(key=lambda item: (item["overall_score"] is not None, item["overall_score"] or 0.0), reverse=True)
    return {
        "benchmark_schema_version": 2,
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "models": models,
        "results": results,
        "winner": results[0]["model"] if results and results[0]["overall_score"] is not None else None,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark local Ollama runtime models.")
    parser.add_argument("--model", action="append", dest="models", help="Model name (repeatable).")
    parser.add_argument("--json-output", default="reports/llm-benchmark.json", help="JSON report path.")
    parser.add_argument("--md-output", default="reports/llm-benchmark.md", help="Markdown report path.")
    args = parser.parse_args()

    models = args.models or _default_models()
    report = run(models)

    json_path = Path(args.json_output)
    md_path = Path(args.md_output)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)

    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    md_path.write_text(_to_markdown(report), encoding="utf-8")

    print(f"Wrote JSON report: {json_path}")
    print(f"Wrote Markdown report: {md_path}")
    if report["winner"]:
        print(f"Top model: {report['winner']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
