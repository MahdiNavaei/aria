"""Local operator CLI for review-only shadow memory admissions."""

# ruff: noqa: T201

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from aria.core.learning.shadow_review_service import (
    DEFAULT_SHADOW_ADMISSION_STORE_DIR,
    ShadowCandidateFilter,
    ShadowCandidateNotFoundError,
    ShadowReviewError,
    ShadowReviewService,
)


def run_review_cli(argv: list[str] | None = None) -> int:
    """Run the review-only operator CLI."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    service = ShadowReviewService(store_dir=args.store_dir)
    try:
        payload = _dispatch(service, args)
    except ShadowCandidateNotFoundError as exc:
        print(
            json.dumps(
                {"ok": False, "error": "candidate_not_found", "candidate_id": exc.args[0]},
            ),
        )
        return 2
    except ShadowReviewError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        return 2
    except ValueError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        return 2
    print(json.dumps(payload, ensure_ascii=True, indent=2, sort_keys=True))
    return 0


def _dispatch(service: ShadowReviewService, args: argparse.Namespace) -> dict[str, Any]:
    if args.command == "list":
        return {
            "ok": True,
            "candidates": service.list_candidates(_filters_from_args(args)),
        }
    if args.command == "show":
        return {"ok": True, "candidate": service.get_candidate(args.candidate_id)}
    if args.command == "transition":
        candidate = service.review_candidate(
            args.candidate_id,
            to_state=args.to_state,
            reviewer=args.reviewer,
            reason=args.reason,
            transition_id=args.transition_id,
        )
        return {"ok": True, "candidate": candidate}
    if args.command == "summary":
        return {"ok": True, "summary": service.export_review_summary()}
    if args.command == "export":
        summary = service.write_review_artifacts()
        return {
            "ok": True,
            "summary": summary,
            "review_summary_path": str(service.store_dir / "review_summary.json"),
            "manifest_path": str(service.store_dir / "manifest.json"),
        }
    msg = f"unsupported command: {args.command}"
    raise ValueError(msg)


def _filters_from_args(args: argparse.Namespace) -> ShadowCandidateFilter:
    return ShadowCandidateFilter(
        state=args.state,
        admission_target=args.admission_target,
        pii_class=args.pii_class,
        redaction_status=args.redaction_status,
        source_kind=args.source_kind,
        task_id=args.task_id,
        domain=args.domain,
        min_score=args.min_score,
        requires_human_review=args.requires_human_review,
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--store-dir",
        type=Path,
        default=DEFAULT_SHADOW_ADMISSION_STORE_DIR,
        help="Shadow admission output directory.",
    )
    subcommands = parser.add_subparsers(dest="command", required=True)
    list_parser = subcommands.add_parser("list")
    _add_filter_args(list_parser)
    show_parser = subcommands.add_parser("show")
    show_parser.add_argument("candidate_id")
    transition_parser = subcommands.add_parser("transition")
    transition_parser.add_argument("candidate_id")
    transition_parser.add_argument("--to", dest="to_state", required=True)
    transition_parser.add_argument("--reviewer", required=True)
    transition_parser.add_argument("--reason", required=True)
    transition_parser.add_argument("--transition-id", required=True)
    subcommands.add_parser("summary")
    subcommands.add_parser("export")
    return parser


def _add_filter_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--state")
    parser.add_argument("--admission-target")
    parser.add_argument("--pii-class")
    parser.add_argument("--redaction-status")
    parser.add_argument("--source-kind")
    parser.add_argument("--task-id")
    parser.add_argument("--domain")
    parser.add_argument("--min-score", type=float)
    parser.add_argument("--requires-human-review", action="store_true", default=None)


def main() -> int:
    """CLI entrypoint."""
    return run_review_cli()


if __name__ == "__main__":
    raise SystemExit(main())
