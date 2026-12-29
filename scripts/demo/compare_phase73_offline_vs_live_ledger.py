"""Compare Phase 73 offline importer ledgers with live shadow ledgers."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

CORE_ACTION_TYPES: frozenset[str] = frozenset(
    {
        "task_submission",
        "resume_api_call",
        "manual_hitl_approval",
        "browser_navigate",
        "browser_extract",
        "structured_result_verification",
        "evidence_hash_verification",
    }
)
HITL_ACTION_MARKERS = ("hitl", "human")


@dataclass(frozen=True)
class LedgerParityComparison:
    """Parity comparison result for offline and live shadow Phase 73 ledgers."""

    ok: bool
    offline_trace_dir: str
    live_trace_dir: str
    missing_core_action_types: list[str]
    extra_live_action_types: list[str]
    missing_live_outcomes: list[str]
    hitl_coverage_ok: bool
    evidence_ref_coverage_ok: bool
    offline_action_types: list[str]
    live_action_types: list[str]
    offline_evidence_ref_action_count: int
    live_evidence_ref_action_count: int
    errors: list[str]
    warnings: list[str]


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        value = json.loads(line)
        if isinstance(value, dict):
            rows.append(value)
    return rows


def _action_types(rows: list[dict[str, Any]]) -> set[str]:
    return {str(row.get("action_type") or "") for row in rows if str(row.get("action_type") or "")}


def _outcome_action_ids(rows: list[dict[str, Any]]) -> set[str]:
    return {str(row.get("action_id") or "") for row in rows if str(row.get("action_id") or "")}


def _has_evidence(row: dict[str, Any]) -> bool:
    refs = row.get("evidence_refs")
    return isinstance(refs, list) and bool(refs)


def _hitl_action_types(types: set[str]) -> set[str]:
    return {item for item in types if any(marker in item for marker in HITL_ACTION_MARKERS)}


def compare_phase73_offline_vs_live(
    offline_trace_dir: str | Path,
    live_trace_dir: str | Path,
    *,
    required_action_types: set[str] | None = None,
) -> LedgerParityComparison:
    """Compare core event coverage between offline and live shadow ledgers."""
    offline_path = Path(offline_trace_dir).resolve()
    live_path = Path(live_trace_dir).resolve()
    errors: list[str] = []
    warnings: list[str] = []

    offline_actions = _load_jsonl(offline_path / "action_ledger.jsonl")
    live_actions = _load_jsonl(live_path / "action_ledger.jsonl")
    live_outcomes = _load_jsonl(live_path / "outcome_ledger.jsonl")

    offline_types = _action_types(offline_actions)
    live_types = _action_types(live_actions)
    required_types = set(required_action_types or CORE_ACTION_TYPES)
    required_types &= offline_types or required_types
    missing_core = sorted(required_types - live_types)
    extra_live = sorted(live_types - offline_types)

    live_outcome_actions = _outcome_action_ids(live_outcomes)
    live_action_ids = {
        str(row.get("action_id") or "")
        for row in live_actions
        if str(row.get("status") or "") in {"executed", "approved"}
    }
    missing_live_outcomes = sorted(live_action_ids - live_outcome_actions)

    offline_hitl = _hitl_action_types(offline_types)
    live_hitl = _hitl_action_types(live_types)
    hitl_coverage_ok = not offline_hitl or bool(live_hitl)

    offline_evidence_count = sum(1 for row in offline_actions if _has_evidence(row))
    live_evidence_count = sum(1 for row in live_actions if _has_evidence(row))
    core_live_evidence = {
        str(row.get("action_type") or "")
        for row in live_actions
        if _has_evidence(row) and str(row.get("action_type") or "") in required_types
    }
    evidence_ref_coverage_ok = not required_types or bool(core_live_evidence)

    if missing_core:
        errors.append(f"missing_core_action_types:{','.join(missing_core)}")
    if missing_live_outcomes:
        errors.append(f"missing_live_outcomes:{','.join(missing_live_outcomes)}")
    if not hitl_coverage_ok:
        errors.append("missing_live_hitl_coverage")
    if not evidence_ref_coverage_ok:
        errors.append("missing_live_core_evidence_ref_coverage")
    if live_evidence_count < offline_evidence_count:
        warnings.append(
            f"live_evidence_ref_action_count_lower:{live_evidence_count}<{offline_evidence_count}"
        )

    return LedgerParityComparison(
        ok=not errors,
        offline_trace_dir=str(offline_path),
        live_trace_dir=str(live_path),
        missing_core_action_types=missing_core,
        extra_live_action_types=extra_live,
        missing_live_outcomes=missing_live_outcomes,
        hitl_coverage_ok=hitl_coverage_ok,
        evidence_ref_coverage_ok=evidence_ref_coverage_ok,
        offline_action_types=sorted(offline_types),
        live_action_types=sorted(live_types),
        offline_evidence_ref_action_count=offline_evidence_count,
        live_evidence_ref_action_count=live_evidence_count,
        errors=errors,
        warnings=warnings,
    )


def main(argv: list[str] | None = None) -> int:
    """Run the Phase 73 offline-vs-live ledger comparison CLI."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("offline_trace_dir", help="Phase 73.1 offline trace directory.")
    parser.add_argument("live_trace_dir", help="Phase 73.2 live shadow trace directory.")
    parser.add_argument("--json-out", default="", help="Optional output JSON path.")
    args = parser.parse_args(argv)

    result = compare_phase73_offline_vs_live(args.offline_trace_dir, args.live_trace_dir)
    payload = asdict(result)
    text = json.dumps(payload, indent=2, sort_keys=True)
    if args.json_out:
        Path(args.json_out).write_text(text, encoding="utf-8")
    sys.stdout.write(f"{text}\n")
    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
