#!/usr/bin/env python3
"""Collect Phase-04 context/loading evidence."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


KEYWORDS = [
    "chaos",
    "concurrency",
    "determinism",
    "redis",
    "kafka",
    "websocket",
    "hitl",
    "restart",
    "fingerprint",
    "timeout",
    "idempotency",
    "orphan",
    "stuck",
]


def _write_json(path: Path, payload: Any) -> None:  # noqa: ANN401
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")


def _scan(base: Path) -> list[str]:
    return sorted(str(path.as_posix()) for path in base.rglob("*") if path.is_file())


def _keyword_hits(files: list[str], repo_root: Path) -> dict[str, Any]:
    patterns = {kw: re.compile(re.escape(kw), re.IGNORECASE) for kw in KEYWORDS}
    totals = {kw: 0 for kw in KEYWORDS}
    total_matches = 0
    for rel in files:
        path = repo_root / rel
        try:
            text = path.read_text(encoding="utf-8")
        except Exception:
            text = path.read_text(encoding="utf-8", errors="replace")
        for kw, pattern in patterns.items():
            count = len(pattern.findall(text))
            totals[kw] += count
            total_matches += count
    return {"files_scanned": len(files), "total_matches": total_matches, "keyword_totals": totals}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Collect Phase-04 context evidence")
    parser.add_argument("--repo-root", default=".", help="Repository root")
    parser.add_argument("--docs-root", default="Docs/Persian", help="Docs root")
    parser.add_argument("--out-dir", default="Docs/Persian/QA/report/Phase-04-Chaos/artifacts/logs", help="Output dir")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    repo_root = Path(args.repo_root).resolve()
    docs_root = (repo_root / args.docs_root).resolve()
    out_dir = (repo_root / args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    docs_inventory = [str(Path(path).resolve().relative_to(repo_root).as_posix()) for path in _scan(docs_root)]
    root_reports = [str(path.resolve().relative_to(repo_root).as_posix()) for path in repo_root.glob("PHASE*.md") if path.is_file()]
    qa_reports = [
        str(path.resolve().relative_to(repo_root).as_posix())
        for path in (repo_root / "Docs/Persian/QA/report").rglob("*.md")
        if path.is_file()
    ]

    _write_json(out_dir / "phase04_context_docs_inventory.json", {"count": len(docs_inventory), "files": docs_inventory})
    _write_json(out_dir / "phase04_context_root_phase_reports.json", {"count": len(root_reports), "files": sorted(root_reports)})
    _write_json(out_dir / "phase04_context_qa_reports.json", {"count": len(qa_reports), "files": sorted(qa_reports)})

    summary = {
        "docs_hits": _keyword_hits(docs_inventory, repo_root),
        "root_phase_hits": _keyword_hits(root_reports, repo_root),
        "qa_report_hits": _keyword_hits(qa_reports, repo_root),
        "entrypoints": {
            "api_main": "src/aria/api/main.py",
            "ws_server": "src/aria/api/websocket/server.py",
            "hitl_timeout_worker": "src/aria/hitl/timeout_worker.py",
            "kafka_consumer": "src/aria/adapters/kafka/consumer.py",
            "redis_state_store": "src/aria/adapters/redis/state_store.py",
            "brain_graph": "src/aria/core/brain/graph.py",
            "mcp_client": "src/aria/core/mcp/client.py",
        },
    }
    _write_json(out_dir / "phase04_context_summary.json", summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
