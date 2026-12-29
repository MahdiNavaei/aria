"""Job matching command for ARIA CLI."""

from __future__ import annotations

import json
from pathlib import Path

import click

from aria.cli.commands._utils import echo_json, run_async


@click.command()
@click.option("--url", "-u", help="Job posting URL")
@click.option("--job-file", type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.option("--user-id", default="default", show_default=True)
@click.option("--json-output", "json_output", is_flag=True, help="Print JSON output")
def match(
    url: str | None,
    job_file: Path | None,
    user_id: str,
    json_output: bool,
) -> None:
    """Match one job against user profile."""
    if not url and not job_file:
        raise click.ClickException("Provide either --url or --job-file")

    async def _run() -> None:
        from aria.config import get_settings
        from aria.plugins.job_apply.extractor import JobExtractor
        from aria.plugins.job_apply.matcher import JobMatcher
        from aria.plugins.job_apply.models.job import Job
        from aria.plugins.job_apply.models.profile import ProfileManager

        profiles_dir = Path(get_settings().job_apply.profiles_dir)
        profile = ProfileManager(profiles_dir).get_profile(user_id)
        if profile is None:
            raise click.ClickException(f"Profile not found for user_id={user_id}")

        if job_file:
            payload = json.loads(job_file.read_text(encoding="utf-8"))
            job = Job.model_validate(payload)
        else:
            extractor = JobExtractor()
            extracted = await extractor.extract_from_url(url or "")
            if extracted is None:
                raise click.ClickException("Failed to extract job from URL")
            job = extracted

        matcher = JobMatcher(profile)
        score, reasons, rejections = await matcher.match(job)
        result = {
            "job_id": job.job_id,
            "title": job.title,
            "company": job.company,
            "score": round(score, 2),
            "reasons": reasons,
            "rejections": rejections,
        }

        if json_output:
            echo_json(result)
            return

        click.echo(f"{result['title']} @ {result['company']}")
        click.echo(f"Score: {result['score']}")
        if reasons:
            click.echo("Reasons:")
            for item in reasons:
                click.echo(f"  - {item}")
        if rejections:
            click.echo("Rejections:")
            for item in rejections:
                click.echo(f"  - {item}")

    run_async(_run())
