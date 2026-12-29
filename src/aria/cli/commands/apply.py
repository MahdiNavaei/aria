"""Apply command for ARIA CLI."""

from __future__ import annotations

import click

from aria.cli.commands._utils import run_async


@click.command()
@click.option("--url", "-u", required=True, help="Job posting URL")
@click.option("--user-id", default="default", show_default=True, help="User profile id")
@click.option("--auto-apply/--no-auto-apply", default=True, show_default=True)
@click.option("--dry-run", is_flag=True, help="Do not submit application")
def apply(url: str, user_id: str, auto_apply: bool, dry_run: bool) -> None:
    """Process a job URL and optionally apply."""
    if dry_run:
        click.echo(f"[DRY RUN] Would process URL: {url}")
        return

    async def _apply_async() -> None:
        from aria.plugins.job_apply.service import JobApplyService

        service = JobApplyService(user_id=user_id)
        await service.initialize()
        job = await service.process_job_url(url, auto_apply=auto_apply)
        if job is None:
            raise click.ClickException("Failed to process job URL")
        click.echo(f"Job: {job.title} @ {job.company}")
        click.echo(f"Status: {job.status.value}")
        click.echo(f"Match Score: {job.match_score or 0:.2f}")

    run_async(_apply_async())
