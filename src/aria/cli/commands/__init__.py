"""CLI command modules."""

from aria.cli.commands.apply import apply
from aria.cli.commands.artifact import artifact
from aria.cli.commands.config_cmd import config
from aria.cli.commands.feature import feature
from aria.cli.commands.match import match
from aria.cli.commands.memory import memory
from aria.cli.commands.outcome import outcome
from aria.cli.commands.plugin import plugin

__all__ = [
    "apply",
    "artifact",
    "config",
    "feature",
    "match",
    "memory",
    "outcome",
    "plugin",
]
