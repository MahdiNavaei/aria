#!/usr/bin/env python3
"""Collect Phase-02 context-loading evidence for Event Fabric Integrity."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


KEYWORDS = [
    "kafka",
    "redis",
    "websocket",
    "ws",
    "hitl",
    "idempot",
    "dlq",
    "quarantine",
    "correlation",
    "session.ended",
    "session.started",
    "assistant.message",
    "replay",
    "orphan",
    "ttl",
]


def _write_json(path: Path, payload: Any) -> None:  # noqa: ANN401
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")


def _safe_read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="utf-8", errors="replace")


def _collect_inventory(base: Path, *, patterns: tuple[str, ...] = ("*",)) -> list[str]:
    rows: list[str] = []
    for pattern in patterns:
        for path in base.rglob(pattern):
            if path.is_file():
                rows.append(str(path.as_posix()))
    return sorted(set(rows))


def _keyword_hits(files: list[str], repo_root: Path) -> dict[str, Any]:
    compiled = {kw: re.compile(re.escape(kw), re.IGNORECASE) for kw in KEYWORDS}
    matched_files: list[dict[str, Any]] = []
    totals = {kw: 0 for kw in KEYWORDS}
    total_matches = 0
    for rel in files:
        abs_path = repo_root / Path(rel)
        if not abs_path.exists() or not abs_path.is_file():
            continue
        text = _safe_read_text(abs_path)
        per_file_counts: dict[str, int] = {}
        per_file_total = 0
        for kw, pattern in compiled.items():
            count = len(pattern.findall(text))
            if count <= 0:
                continue
            per_file_counts[kw] = count
            totals[kw] += count
            per_file_total += count
            total_matches += count
        if per_file_total > 0:
            matched_files.append(
                {
                    "path": rel,
                    "matches": per_file_total,
                    "keywords": per_file_counts,
                },
            )
    matched_files.sort(key=lambda item: int(item["matches"]), reverse=True)
    return {
        "files_scanned": len(files),
        "files_with_hits": len(matched_files),
        "total_matches": total_matches,
        "keyword_totals": totals,
        "top_files": matched_files[:200],
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Collect Phase-02 context load evidence.")
    parser.add_argument("--repo-root", default=".", help="Repository root.")
    parser.add_argument("--docs-root", default="Docs/Persian", help="Docs/Persian root path.")
    parser.add_argument("--qa-report-root", default="Docs/Persian/QA/report", help="QA report root path.")
    parser.add_argument(
        "--out-dir",
        default="Docs/Persian/QA/report/artifacts/phase-02/logs",
        help="Output directory for context evidence JSON files.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    repo_root = Path(args.repo_root).resolve()
    docs_root = (repo_root / args.docs_root).resolve()
    qa_report_root = (repo_root / args.qa_report_root).resolve()
    out_dir = (repo_root / args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    docs_inventory_abs = _collect_inventory(docs_root, patterns=("*",))
    docs_inventory_rel = [str(Path(path).resolve().relative_to(repo_root).as_posix()) for path in docs_inventory_abs]
    _write_json(out_dir / "context_docs_persian_inventory.json", {"count": len(docs_inventory_rel), "files": docs_inventory_rel})

    root_report_abs = sorted(
        {
            str(path.resolve())
            for path in repo_root.glob("*.md")
            if path.is_file()
        },
    )
    root_report_rel = [str(Path(path).resolve().relative_to(repo_root).as_posix()) for path in root_report_abs]
    _write_json(out_dir / "context_root_reports_inventory.json", {"count": len(root_report_rel), "files": root_report_rel})

    qa_report_abs = _collect_inventory(qa_report_root, patterns=("*.md", "*.json", "*.log"))
    qa_report_rel = [str(Path(path).resolve().relative_to(repo_root).as_posix()) for path in qa_report_abs]
    _write_json(out_dir / "context_existing_qa_report_inventory.json", {"count": len(qa_report_rel), "files": qa_report_rel})

    docs_hits = _keyword_hits(docs_inventory_rel, repo_root)
    root_hits = _keyword_hits(root_report_rel, repo_root)
    qa_hits = _keyword_hits(qa_report_rel, repo_root)
    _write_json(out_dir / "context_docs_persian_event_fabric_hits.json", docs_hits)
    _write_json(out_dir / "context_root_reports_event_fabric_hits.json", root_hits)
    _write_json(out_dir / "context_existing_qa_report_event_fabric_hits.json", qa_hits)

    summary = {
        "docs_inventory_count": len(docs_inventory_rel),
        "root_report_count": len(root_report_rel),
        "qa_report_inventory_count": len(qa_report_rel),
        "docs_event_fabric_total_matches": docs_hits["total_matches"],
        "root_event_fabric_total_matches": root_hits["total_matches"],
        "qa_event_fabric_total_matches": qa_hits["total_matches"],
        "keywords": KEYWORDS,
    }
    _write_json(out_dir / "context_keyword_summary.json", summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
