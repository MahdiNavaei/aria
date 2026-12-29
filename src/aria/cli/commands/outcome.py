"""Outcome tracking commands for ARIA CLI."""

from __future__ import annotations

import click

from aria.cli.commands._utils import echo_json


@click.group()
def outcome() -> None:
    """Manage application outcomes."""


@outcome.command("list")
@click.option("--status", "status_name", help="Filter by status name")
@click.option("--limit", default=20, show_default=True, type=int)
def outcome_list(status_name: str | None, limit: int) -> None:
    """List tracked outcomes."""
    from aria.core.outcomes.schema import OutcomeStatus
    from aria.core.outcomes.tracker import get_outcome_tracker

    tracker = get_outcome_tracker()
    outcomes = list(tracker.list_all())
    if status_name:
        try:
            status = OutcomeStatus(status_name)
        except ValueError as exc:
            raise click.ClickException(f"Unknown status: {status_name}") from exc
        outcomes = [item for item in outcomes if item.status == status]
    echo_json([item.model_dump(mode="json") for item in outcomes[: max(1, limit)]])


@outcome.command("update")
@click.argument("outcome_id")
@click.option("--status", "status_name", required=True)
@click.option("--source", default="manual", show_default=True)
@click.option("--notes", default=None)
def outcome_update(
    outcome_id: str,
    status_name: str,
    source: str,
    notes: str | None,
) -> None:
    """Update one outcome status."""
    from aria.core.outcomes.schema import OutcomeStatus, StatusSource
    from aria.core.outcomes.tracker import get_outcome_tracker

    try:
        status = OutcomeStatus(status_name)
    except ValueError as exc:
        raise click.ClickException(f"Unknown status: {status_name}") from exc
    try:
        source_enum = StatusSource(source)
    except ValueError as exc:
        raise click.ClickException(f"Unknown source: {source}") from exc

    updated = get_outcome_tracker().update(outcome_id, status, source_enum, notes)
    if updated is None:
        raise click.ClickException(f"Outcome not found: {outcome_id}")
    echo_json(updated.model_dump(mode="json"))


@outcome.command("stats")
def outcome_stats() -> None:
    """Print outcome summary statistics."""
    from aria.core.outcomes.tracker import get_outcome_tracker

    echo_json(get_outcome_tracker().get_stats())
