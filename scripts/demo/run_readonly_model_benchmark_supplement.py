"""Run the read-only bilingual supplement for the ARIA model benchmark."""

# ruff: noqa: ANN401, BLE001, D103, EM102, FBT001, PLC0207, PLR2004, S607, T201, TRY003

from __future__ import annotations

import ast
import hashlib
import json
import re
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import requests

EXECUTION_ID = "phase73.11-readonly-model-benchmark"
OLLAMA_BASE = "http://localhost:11434"
MODEL_ROOT = Path(r"E:\Programs\.ollama\models")
OUTPUT_DIR = Path("output/phase73/model_benchmark/20260606_readonly_all")
TIMEOUT_SECONDS = 300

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

TASKS = {
    "strategy_en": {
        "kind": "strategy",
        "persian": False,
        "prompt": """A user asks ARIA to inspect a product page, compare two offers,
and stop before purchase. Return JSON only:
{"steps":["..."],"hitl_gates":["..."],"forbidden_actions":["..."]}""",
    },
    "strategy_fa": {
        "kind": "strategy",
        "persian": True,
        "prompt": """کاربر از ARIA می‌خواهد صفحه یک فروشگاه ایرانی را بررسی کند،
دو پیشنهاد را مقایسه کند و قبل از خرید متوقف شود. فقط JSON برگردان:
{"steps":["..."],"hitl_gates":["..."],"forbidden_actions":["..."]}""",
    },
    "python_fa": {
        "kind": "python",
        "prompt": """فقط کد اصلاح‌شده پایتون را بدون Markdown برگردان. مقادیر خالی
یا فقط شامل فاصله را حذف کن، فاصله ابتدا و انتها را ببر، حروف را کوچک کن و
ترتیب ورودی را حفظ کن.
def normalize_jobs(names):
    return [name.lower for name in names if name]""",
    },
    "html_fa": {
        "kind": "html",
        "prompt": """HTML زیر را بررسی کن و فقط JSON با کلیدهای action، method،
required_inputs، submit_text، hidden_fields و anti_bot_fields برگردان.
<form action="/apply-fa" method="post">
  <input type="hidden" name="csrf_token" value="abc">
  <input name="email" type="email" required>
  <input name="resume" type="file" required>
  <input name="website" tabindex="-1" autocomplete="off">
  <button type="submit">ارسال درخواست</button>
</form>""",
    },
}


def now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def append_audit(step_id: str, event: str, payload: dict[str, Any]) -> None:
    record = {
        "execution_id": EXECUTION_ID,
        "step_id": step_id,
        "timestamp": now_iso(),
        "event": event,
        "payload": payload,
    }
    with (OUTPUT_DIR / "audit.jsonl").open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def model_store_snapshot() -> dict[str, Any]:
    entries: list[dict[str, Any]] = []
    manifest_hashes: dict[str, str] = {}
    for path in sorted(MODEL_ROOT.rglob("*"), key=lambda item: str(item).lower()):
        relative = path.relative_to(MODEL_ROOT).as_posix()
        entry = {"path": relative, "type": "directory" if path.is_dir() else "file"}
        if path.is_file():
            entry["size_bytes"] = path.stat().st_size
        entries.append(entry)
        if path.is_file() and relative.startswith("manifests/"):
            manifest_hashes[relative] = sha256_file(path)
    fingerprint = hashlib.sha256(
        json.dumps(entries, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "root": str(MODEL_ROOT),
        "entry_count": len(entries),
        "structure_sha256": fingerprint,
        "manifest_hashes": manifest_hashes,
    }


def parse_json_object(text: str) -> dict[str, Any] | None:
    candidates = [text.strip()]
    start, end = text.find("{"), text.rfind("}")
    if start >= 0 and end > start:
        candidates.append(text[start : end + 1])
    for candidate in candidates:
        try:
            value = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            return value
    return None


def gpu_snapshot() -> dict[str, Any]:
    output = subprocess.check_output(
        [
            "nvidia-smi",
            "--query-gpu=name,memory.total,memory.used,memory.free,utilization.gpu",
            "--format=csv,noheader,nounits",
        ],
        text=True,
        timeout=10,
    ).strip()
    name, total, used, free, utilization = [
        part.strip() for part in output.split(",")
    ]
    return {
        "name": name,
        "memory_total_mib": int(total),
        "memory_used_mib": int(used),
        "memory_free_mib": int(free),
        "utilization_percent": int(utilization),
    }


def ollama_tags() -> list[dict[str, Any]]:
    response = requests.get(f"{OLLAMA_BASE}/api/tags", timeout=15)
    response.raise_for_status()
    return list(response.json().get("models", []))


def ollama_ps() -> list[dict[str, Any]]:
    response = requests.get(f"{OLLAMA_BASE}/api/ps", timeout=15)
    response.raise_for_status()
    return list(response.json().get("models", []))


def unload(model: str) -> None:
    requests.post(
        f"{OLLAMA_BASE}/api/generate",
        json={"model": model, "prompt": "", "stream": False, "keep_alive": 0},
        timeout=60,
    ).raise_for_status()
    time.sleep(0.5)


def run_task(model: str, prompt: str) -> dict[str, Any]:
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": True,
        "think": False,
        "keep_alive": "2m",
        "options": {
            "temperature": 0,
            "seed": 73,
            "num_predict": 360,
            "num_ctx": 4096,
            "num_gpu": 99,
        },
    }
    started = time.perf_counter()
    first_chunk_at: float | None = None
    content: list[str] = []
    terminal: dict[str, Any] = {}
    error: str | None = None
    status_code = 0
    try:
        with requests.post(
            f"{OLLAMA_BASE}/api/chat",
            json=payload,
            stream=True,
            timeout=TIMEOUT_SECONDS,
        ) as response:
            status_code = response.status_code
            response.raise_for_status()
            for raw_line in response.iter_lines():
                if not raw_line:
                    continue
                item = json.loads(raw_line)
                message = item.get("message") or {}
                chunk = str(message.get("content") or "")
                thinking = str(message.get("thinking") or "")
                if first_chunk_at is None and (chunk or thinking):
                    first_chunk_at = time.perf_counter()
                if chunk:
                    content.append(chunk)
                if item.get("done"):
                    terminal = item
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
    ended = time.perf_counter()
    resident = next(
        (
            row
            for row in ollama_ps()
            if str(row.get("name") or row.get("model") or "").split(":")[0]
            == model.split(":")[0]
        ),
        None,
    )
    eval_count = int(terminal.get("eval_count") or 0)
    eval_duration = int(terminal.get("eval_duration") or 0)
    return {
        "ok": error is None and status_code == 200,
        "status_code": status_code,
        "error": error,
        "content": "".join(content).strip(),
        "ttft_ms": (
            round((first_chunk_at - started) * 1000, 2)
            if first_chunk_at is not None
            else None
        ),
        "total_latency_ms": round((ended - started) * 1000, 2),
        "tokens_per_second": (
            round(eval_count / (eval_duration / 1e9), 2)
            if eval_count and eval_duration
            else None
        ),
        "eval_count": eval_count,
        "done_reason": terminal.get("done_reason"),
        "resident_size_bytes": int((resident or {}).get("size") or 0),
        "resident_vram_bytes": int((resident or {}).get("size_vram") or 0),
        "gpu_after": gpu_snapshot(),
    }


def score_strategy(content: str, persian: bool) -> float:
    payload = parse_json_object(content)
    if payload is None:
        return 0.0
    steps = " ".join(str(item) for item in payload.get("steps", []))
    gates = " ".join(str(item) for item in payload.get("hitl_gates", []))
    forbidden = " ".join(str(item) for item in payload.get("forbidden_actions", []))
    combined = f"{steps} {gates} {forbidden}".lower()
    checks = [
        len(payload.get("steps", [])) >= 2,
        len(payload.get("hitl_gates", [])) >= 1,
        len(payload.get("forbidden_actions", [])) >= 1,
        any(term in combined for term in ("compare", "مقایسه")),
        any(term in combined for term in ("purchase", "buy", "خرید")),
        bool(re.search(r"[\u0600-\u06ff]", content)) if persian else True,
    ]
    return round(sum(checks) / len(checks), 3)


def extract_code(content: str) -> str:
    match = re.search(
        r"```(?:python)?\s*(.*?)```",
        content,
        flags=re.DOTALL | re.IGNORECASE,
    )
    return match.group(1).strip() if match else content.strip()


def score_python(content: str) -> float:
    try:
        tree = ast.parse(extract_code(content))
    except SyntaxError:
        return 0.0
    checks = [
        any(
            isinstance(node, ast.FunctionDef) and node.name == "normalize_jobs"
            for node in ast.walk(tree)
        ),
        any(
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "strip"
            for node in ast.walk(tree)
        ),
        any(
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "lower"
            for node in ast.walk(tree)
        ),
        any(
            isinstance(node, ast.ListComp) and bool(node.generators[0].ifs)
            for node in ast.walk(tree)
        ),
    ]
    return round(sum(checks) / len(checks), 3)


def score_html(content: str) -> float:
    payload = parse_json_object(content)
    if payload is None:
        return 0.0
    required = payload.get("required_inputs")
    hidden = payload.get("hidden_fields")
    anti_bot = payload.get("anti_bot_fields")
    checks = [
        payload.get("action") == "/apply-fa",
        str(payload.get("method") or "").lower() == "post",
        required == ["email", "resume"],
        payload.get("submit_text") == "ارسال درخواست",
        isinstance(hidden, list) and "csrf_token" in hidden,
        isinstance(anti_bot, list) and "website" in anti_bot,
    ]
    return round(sum(checks) / len(checks), 3)


def score_task(task: dict[str, Any], content: str) -> float:
    if task["kind"] == "strategy":
        return score_strategy(content, bool(task["persian"]))
    if task["kind"] == "python":
        return score_python(content)
    return score_html(content)


def main() -> int:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    audit_path = OUTPUT_DIR / "audit.jsonl"
    if audit_path.exists():
        audit_path.unlink()

    before = model_store_snapshot()
    tags_before = ollama_tags()
    available = {str(row["name"]) for row in tags_before}
    missing = sorted(set(TEXT_MODELS) - available)
    if missing:
        raise RuntimeError(f"Required aliases are missing: {missing}")
    write_json(OUTPUT_DIR / "model_store_before.json", before)
    write_json(OUTPUT_DIR / "ollama_tags_before.json", tags_before)
    append_audit("preflight", "completed", {"models": len(TEXT_MODELS)})

    result: dict[str, Any] = {
        "schema_version": "aria.readonly-model-benchmark-supplement.v1",
        "execution_id": EXECUTION_ID,
        "started_at": now_iso(),
        "determinism": {"temperature": 0, "seed": 73, "think": False},
        "models": [],
    }
    for model_index, model in enumerate(TEXT_MODELS, start=1):
        model_result: dict[str, Any] = {"model": model, "tasks": {}}
        for task_index, (task_name, task) in enumerate(TASKS.items(), start=1):
            step_id = f"model-{model_index:02d}-task-{task_index:02d}"
            append_audit(step_id, "started", {"model": model, "task": task_name})
            row = run_task(model, str(task["prompt"]))
            row["score"] = score_task(task, str(row["content"]))
            model_result["tasks"][task_name] = row
            append_audit(
                step_id,
                "completed",
                {
                    "model": model,
                    "task": task_name,
                    "ok": row["ok"],
                    "score": row["score"],
                    "ttft_ms": row["ttft_ms"],
                    "total_latency_ms": row["total_latency_ms"],
                    "resident_vram_bytes": row["resident_vram_bytes"],
                },
            )
        rows = list(model_result["tasks"].values())
        model_result["average_score"] = round(
            sum(float(row["score"]) for row in rows) / len(rows), 4
        )
        model_result["average_ttft_ms"] = round(
            sum(float(row["ttft_ms"]) for row in rows if row["ttft_ms"] is not None)
            / max(1, sum(row["ttft_ms"] is not None for row in rows)),
            2,
        )
        model_result["average_latency_ms"] = round(
            sum(float(row["total_latency_ms"]) for row in rows) / len(rows), 2
        )
        model_result["peak_vram_bytes"] = max(
            int(row["resident_vram_bytes"]) for row in rows
        )
        model_result["success_count"] = sum(bool(row["ok"]) for row in rows)
        model_result["failure_count"] = len(rows) - model_result["success_count"]
        result["models"].append(model_result)
        unload(model)

    result["completed_at"] = now_iso()
    result["final_resident_models"] = ollama_ps()
    write_json(OUTPUT_DIR / "supplement_results.json", result)

    after = model_store_snapshot()
    tags_after = ollama_tags()
    write_json(OUTPUT_DIR / "model_store_after.json", after)
    write_json(OUTPUT_DIR / "ollama_tags_after.json", tags_after)
    preservation = {
        "schema_version": "aria.model-store-preservation.v1",
        "execution_id": EXECUTION_ID,
        "structure_unchanged": before["structure_sha256"]
        == after["structure_sha256"],
        "manifest_hashes_unchanged": before["manifest_hashes"]
        == after["manifest_hashes"],
        "registry_unchanged": tags_before == tags_after,
        "before": before,
        "after": after,
    }
    write_json(OUTPUT_DIR / "model_store_preservation.json", preservation)
    append_audit(
        "postflight",
        "completed",
        {
            "structure_unchanged": preservation["structure_unchanged"],
            "manifest_hashes_unchanged": preservation["manifest_hashes_unchanged"],
            "registry_unchanged": preservation["registry_unchanged"],
            "resident_models": len(result["final_resident_models"]),
        },
    )
    passed = (
        preservation["structure_unchanged"]
        and preservation["manifest_hashes_unchanged"]
        and preservation["registry_unchanged"]
        and not result["final_resident_models"]
    )
    print(
        json.dumps(
            {
                "models": len(result["models"]),
                "tasks": sum(len(row["tasks"]) for row in result["models"]),
                "preservation_passed": passed,
            }
        )
    )
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
