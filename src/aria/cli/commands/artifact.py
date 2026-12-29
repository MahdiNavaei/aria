"""Artifact management commands for ARIA CLI."""

from __future__ import annotations

import click

from aria.cli.commands._utils import echo_json, run_async


@click.group()
def artifact() -> None:
    """Manage learning artifacts."""


def _parse_status(name: str):  # noqa: ANN202
    from aria.core.artifacts import ArtifactStatus

    normalized = name.strip().lower()
    try:
        return ArtifactStatus(normalized)
    except ValueError as exc:
        raise click.ClickException(f"Unknown artifact status: {name}") from exc


@artifact.command("list")
@click.option("--status", "status_name", default=None)
@click.option("--domain", default=None)
@click.option("--type", "artifact_type", default=None)
def artifact_list(
    status_name: str | None,
    domain: str | None,
    artifact_type: str | None,
) -> None:
    """List artifact metadata records."""
    from aria.core.artifacts import get_artifact_store

    rows = []
    for meta in get_artifact_store().list_metadata():
        if status_name and meta.status.value != status_name:
            continue
        if domain and meta.domain != domain:
            continue
        if artifact_type and meta.artifact_type.value != artifact_type:
            continue
        rows.append(meta.model_dump(mode="json"))
    echo_json(rows)


@artifact.command("promote")
@click.argument("artifact_id")
@click.option("--to", "status_name", required=True, help="learned|validated|stable")
def artifact_promote(artifact_id: str, status_name: str) -> None:
    """Promote artifact status."""

    async def _run() -> None:
        from aria.core.artifacts import get_artifact_store

        status = _parse_status(status_name)
        ok = await get_artifact_store().promote(artifact_id, status)
        if not ok:
            raise click.ClickException(
                f"Cannot promote artifact {artifact_id} to {status.value}",
            )
        click.echo(f"Promoted {artifact_id} to {status.value}")

    run_async(_run())


@artifact.command("rollback")
@click.argument("artifact_id")
@click.option("--to", "status_name", default="learned", show_default=True)
def artifact_rollback(artifact_id: str, status_name: str) -> None:
    """Rollback artifact by demoting to an earlier lifecycle status."""

    async def _run() -> None:
        from aria.core.artifacts import get_artifact_store

        status = _parse_status(status_name)
        ok = await get_artifact_store().promote(artifact_id, status)
        if not ok:
            raise click.ClickException(
                f"Cannot rollback artifact {artifact_id} to {status.value}",
            )
        click.echo(f"Rolled back {artifact_id} to {status.value}")

    run_async(_run())


@artifact.command("verify")
@click.argument("artifact_id")
def artifact_verify(artifact_id: str) -> None:
    """Verify artifact content hash integrity."""

    async def _run() -> None:
        from aria.core.artifacts import get_artifact_store

        ok = await get_artifact_store().verify_integrity(artifact_id)
        echo_json({"artifact_id": artifact_id, "integrity_ok": ok})

    run_async(_run())
