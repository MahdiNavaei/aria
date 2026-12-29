"""ARIA CLI entrypoint."""

from __future__ import annotations

import click

from aria import __version__
from aria.cli.commands.apply import apply
from aria.cli.commands.artifact import artifact
from aria.cli.commands.config_cmd import config
from aria.cli.commands.eval import eval_group
from aria.cli.commands.feature import feature
from aria.cli.commands.match import match
from aria.cli.commands.memory import memory
from aria.cli.commands.outcome import outcome
from aria.cli.commands.plugin import plugin


@click.group(context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option(version=__version__)
def cli() -> None:
    """ARIA - Adaptive Reasoning & Intelligent Automation."""


cli.add_command(apply)
cli.add_command(match)
cli.add_command(outcome)
cli.add_command(config)
cli.add_command(plugin)
cli.add_command(memory)
cli.add_command(feature)
cli.add_command(artifact)
cli.add_command(eval_group)


@cli.command()
def interactive() -> None:
    """Start simple interactive chat mode."""
    from aria.cli.commands._utils import run_async
    from aria.core.llm import Message, get_llm_client

    async def _run() -> None:
        llm = get_llm_client()
        click.echo("ARIA interactive mode. Type 'exit' to quit.")
        while True:
            prompt = click.prompt("You", default="", show_default=False)
            if prompt.strip().lower() in {"exit", "quit", "q"}:
                break
            response = await llm.generate([Message(role="user", content=prompt)])
            click.echo(f"ARIA: {response.content}")

    run_async(_run())


if __name__ == "__main__":
    cli()
