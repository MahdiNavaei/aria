"""CLI utilities for golden trace regression testing."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import click

from aria.testing.golden.runner import get_runner


@click.group()
def cli() -> None:
    """Golden trace CLI."""


@cli.command(name="run-all")
@click.option("--domain", default=None, help="Run traces only for this domain.")
@click.option("--version", default=None, help="Run traces compatible with this version.")
@click.option("--all-traces", is_flag=True, help="Include non-teacher-approved traces.")
@click.option("--ci", is_flag=True, help="Exit non-zero when failures/regressions exist.")
@click.option("--output", default="reports/golden-traces.md", help="Markdown report output path.")
@click.option(
    "--json-output",
    default="reports/golden-traces-ci.json",
    help="CI JSON report output path.",
)
def run_all(  # noqa: PLR0913
    domain: str | None,
    version: str | None,
    *,
    all_traces: bool,
    ci: bool,
    output: str,
    json_output: str,
) -> None:
    """Run golden traces and emit report artifacts."""

    async def _run() -> int:
        runner = get_runner()
        teacher_only = not all_traces

        if domain:
            report = await runner.run_domain(domain=domain, teacher_approved_only=teacher_only)
        else:
            report = await runner.run_all(
                version=version,
                teacher_approved_only=teacher_only,
            )

        output_path = Path(output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(report.to_markdown(), encoding="utf-8")

        ci_path = Path(json_output)
        ci_path.parent.mkdir(parents=True, exist_ok=True)
        ci_path.write_text(json.dumps(report.to_ci_format(), indent=2), encoding="utf-8")

        click.echo(f"Markdown report written to {output_path}")
        click.echo(f"CI report written to {ci_path}")
        click.echo(
            "Result: "
            f"passed={report.passed} "
            f"failed={report.failed} "
            f"regressions={len(report.regressions)}",
        )

        if ci and (report.failed > 0 or report.has_regressions):
            click.echo("Regression check failed for CI mode.")
            return 1
        return 0

    raise SystemExit(asyncio.run(_run()))


@cli.command(name="check-regressions")
@click.option(
    "--input",
    "input_path",
    default="reports/golden-traces-ci.json",
    help="CI JSON report path produced by run-all.",
)
def check_regressions(input_path: str) -> None:
    """Check a previous report and fail when regressions were detected."""
    path = Path(input_path)
    if not path.exists():
        click.echo(f"Report not found: {path}")
        raise SystemExit(1)

    payload = json.loads(path.read_text(encoding="utf-8"))
    summary = payload.get("summary", {})
    failed = int(summary.get("failed", 0))
    regressions = int(summary.get("regressions", 0))

    if failed > 0 or regressions > 0:
        click.echo(f"Regressions detected: failed={failed}, regressions={regressions}")
        raise SystemExit(1)

    click.echo("No regressions detected.")


if __name__ == "__main__":
    cli()
