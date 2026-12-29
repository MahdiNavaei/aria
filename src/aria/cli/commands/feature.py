"""Feature flag commands for ARIA CLI."""

from __future__ import annotations

import click

from aria.cli.commands._utils import echo_json


@click.group()
def feature() -> None:
    """Manage feature flags."""


@feature.command("list")
def feature_list() -> None:
    """List all feature flags."""
    from aria.core.config import get_feature_flag_manager

    manager = get_feature_flag_manager()
    flags = manager.list_all()
    echo_json({name: flag.model_dump(mode="json") for name, flag in flags.items()})


@feature.command("enable")
@click.argument("flag_name")
@click.option("--rollout", default=100, type=int, show_default=True)
def feature_enable(flag_name: str, rollout: int) -> None:
    """Enable one feature flag."""
    from aria.core.config import get_feature_flag_manager

    updated = get_feature_flag_manager().enable(flag_name, rollout_percent=rollout)
    echo_json(updated.model_dump(mode="json"))


@feature.command("disable")
@click.argument("flag_name")
def feature_disable(flag_name: str) -> None:
    """Disable one feature flag."""
    from aria.core.config import get_feature_flag_manager

    updated = get_feature_flag_manager().disable(flag_name)
    echo_json(updated.model_dump(mode="json"))


@feature.command("check")
@click.argument("flag_name")
@click.option("--subject-id", default=None)
def feature_check(flag_name: str, subject_id: str | None) -> None:
    """Check one feature flag value."""
    from aria.core.config import get_feature_flag_manager

    enabled = get_feature_flag_manager().is_enabled(flag_name, subject_id=subject_id)
    echo_json({"flag": flag_name, "enabled": enabled, "subject_id": subject_id})
