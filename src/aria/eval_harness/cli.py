"""CLI interface for Phase 7 eval harness."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import click

from aria.eval_harness.change_detector import detect_subset_for_changes
from aria.eval_harness.models import EvalRunConfig
from aria.eval_harness.replay import replay_fixture_file
from aria.eval_harness.reporting import to_markdown
from aria.eval_harness.runner import get_eval_harness_runner


@click.group(name="eval")
def eval_group() -> None:
    """Evaluation harness commands."""


@eval_group.command(name="run")
@click.option("--suite", required=True, help="Suite id from evals/suites/*.yml")
@click.option("--subset", default="full", show_default=True, help="Subset tag (fast/policy/adapter/graph/...)")
@click.option("--seed", default=7, show_default=True, type=int)
@click.option("--concurrency", default=1, show_default=True, type=int)
@click.option("--output-dir", default="evals/results", show_default=True)
@click.option("--disable-cache", is_flag=True, help="Disable scenario result cache.")
@click.option("--ci", is_flag=True, help="Exit non-zero when suite has failures.")
def run_suite(  # noqa: PLR0913
    *,
    suite: str,
    subset: str,
    seed: int,
    concurrency: int,
    output_dir: str,
    disable_cache: bool,
    ci: bool,
) -> None:
    """Run one eval suite and write report artifacts."""

    async def _run() -> int:
        runner = get_eval_harness_runner()
        report = await runner.run_suite(
            EvalRunConfig(
                suite=suite,
                subset=subset,
                seed=seed,
                concurrency=concurrency,
                output_dir=output_dir,
                use_cache=not disable_cache,
            ),
        )
        out_dir = Path(output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        markdown_path = out_dir / f"{report.run_id}.md"
        markdown_path.write_text(to_markdown(report), encoding="utf-8")
        click.echo(f"Run ID: {report.run_id}")
        click.echo(f"Passed: {report.summary.passed} / {report.summary.total}")
        click.echo(f"Trace manifest: {report.trace_manifest_path}")
        click.echo(f"Replay proof: {report.replay_proof_path}")
        click.echo(f"Markdown report: {markdown_path}")
        if ci and report.summary.failed > 0:
            return 1
        return 0

    raise SystemExit(asyncio.run(_run()))


@eval_group.command(name="replay")
@click.option("--trace-fixture", required=True, help="Trace fixture JSON path.")
@click.option("--expected-hash", default="", help="Expected replay hash.")
@click.option("--out", default="evals/results/replay-proof.json", show_default=True)
def replay_command(*, trace_fixture: str, expected_hash: str, out: str) -> None:
    """Replay one trace fixture and emit deterministic hash proof."""

    async def _run() -> int:
        replay_result, replay_hash = await replay_fixture_file(trace_fixture)
        payload = {
            "trace_fixture": trace_fixture,
            "expected_hash": expected_hash or None,
            "replay_hash": replay_hash,
            "matched": expected_hash in {"", replay_hash},
            "summary": replay_result.to_summary(),
        }
        out_path = Path(out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        click.echo(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0 if payload["matched"] else 1

    raise SystemExit(asyncio.run(_run()))


@eval_group.command(name="report")
@click.option("--input", "input_path", required=True, help="Eval run JSON path.")
@click.option("--output", "output_path", required=True, help="Markdown output path.")
def report_command(*, input_path: str, output_path: str) -> None:
    """Convert one eval JSON report to markdown."""

    payload = json.loads(Path(input_path).read_text(encoding="utf-8"))
    from aria.eval_harness.models import EvalRunReport  # noqa: PLC0415

    report = EvalRunReport.model_validate(payload)
    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(to_markdown(report), encoding="utf-8")
    click.echo(f"Markdown written to {out_path}")


@eval_group.command(name="detect-subset")
@click.option("--changed-file", "changed_files", multiple=True, required=True)
def detect_subset_command(*, changed_files: tuple[str, ...]) -> None:
    """Compute required eval subset from changed paths."""

    selection = detect_subset_for_changes(list(changed_files))
    payload = {"subset": selection.subset, "reasons": selection.reasons}
    click.echo(json.dumps(payload, ensure_ascii=False, indent=2))

