"""CLI entrypoint for Production Readiness Review."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import click

from aria.testing.prr import get_prr_runner


@click.group()
def cli() -> None:
    """PRR commands."""


@cli.command("run")
@click.option("--skip-manual", is_flag=True, help="Skip manual checklist items.")
@click.option(
    "--output",
    default="reports/prr-report.md",
    show_default=True,
    help="Markdown report output path.",
)
@click.option(
    "--json-output",
    default="reports/prr-report.json",
    show_default=True,
    help="JSON report output path.",
)
@click.option("--ci", is_flag=True, help="Exit non-zero if release is not allowed.")
def run_command(
    *,
    skip_manual: bool,
    output: str,
    json_output: str,
    ci: bool,
) -> None:
    """Run PRR and generate markdown/json reports."""

    async def _run() -> int:
        report = await get_prr_runner().run_prr(skip_manual=skip_manual)

        output_path = Path(output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(report.to_markdown(), encoding="utf-8")

        json_path = Path(json_output)
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(
            json.dumps(report.model_dump(mode="json"), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        click.echo(f"PRR status: {'PASS' if report.release_allowed else 'FAIL'}")
        click.echo(report.release_recommendation)
        for item in report.results:
            if not item.passed and not item.skipped:
                click.echo(f"Failed check: {item.item_id} ({item.severity.value})")
        click.echo(f"Markdown report: {output_path}")
        click.echo(f"JSON report: {json_path}")

        if ci and not report.release_allowed:
            return 1
        return 0

    exit_code = asyncio.run(_run())
    if exit_code != 0:
        raise SystemExit(exit_code)


if __name__ == "__main__":
    cli()
