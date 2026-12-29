#!/usr/bin/env python3
"""Build Phase10 launch readiness evidence artifacts (D10)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
from typing import Any


RUNBOOK_FILES = [
    "docs/ops/phase10_load_soak_execution.md",
    "docs/ops/phase10_staging_to_prod_runbook.md",
    "docs/ops/phase10_incident_response.md",
    "docs/ops/phase10_real_users_e2e_plan.md",
    "docs/ops/phase10_launch_readiness_checklist.md",
    "docs/ops/phase10_compliance_checklist.md",
]


def _extract_links(text: str) -> list[str]:
    links = []
    pattern = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
    for match in pattern.finditer(text):
        target = match.group(1).strip()
        if target.startswith("http://") or target.startswith("https://"):
            continue
        links.append(target)
    return links


def _write(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate phase10 launch pack evidence")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--out-dir", default="evidence/phase10")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    out_dir = (repo_root / args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    errors: list[str] = []
    rows: list[dict[str, Any]] = []
    for rel in RUNBOOK_FILES:
        path = repo_root / rel
        exists = path.exists()
        row: dict[str, Any] = {"file": rel, "exists": exists, "links": []}
        if not exists:
            errors.append(f"missing_runbook:{rel}")
            rows.append(row)
            continue
        text = path.read_text(encoding="utf-8")
        local_links = _extract_links(text)
        missing_links = []
        for link in local_links:
            link_path = (path.parent / link).resolve()
            if not link_path.exists() and not (repo_root / link).exists():
                missing_links.append(link)
        row["links"] = local_links
        row["missing_links"] = missing_links
        row["pass"] = len(missing_links) == 0
        if missing_links:
            errors.extend(f"missing_link:{rel}:{link}" for link in missing_links)
        rows.append(row)

    compliance_path = repo_root / "Docs" / "ops" / "phase10_compliance_checklist.md"
    compliance_text = compliance_path.read_text(encoding="utf-8") if compliance_path.exists() else ""
    (out_dir / "D10_compliance_checklist.md").write_text(compliance_text, encoding="utf-8")

    final = {"pass": len(errors) == 0, "errors": errors, "checks": rows}
    _write(out_dir / "D10_runbook_links_check.json", final)
    print(json.dumps(final, ensure_ascii=False, indent=2))
    return 0 if final["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
