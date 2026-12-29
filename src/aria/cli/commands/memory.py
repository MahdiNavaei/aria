"""Memory inspection commands for ARIA CLI."""

from __future__ import annotations

import click

from aria.cli.commands._utils import echo_json, run_async


@click.group()
def memory() -> None:
    """Inspect or clear memory tiers."""


@memory.command("search")
@click.option("--query", "-q", required=True)
@click.option("--domain", default=None)
@click.option("--limit", default=5, type=int, show_default=True)
def memory_search(query: str, domain: str | None, limit: int) -> None:
    """Search semantic memory."""

    async def _run() -> None:
        from aria.core.memory.semantic import SemanticMemory

        semantic = SemanticMemory()
        skills = await semantic.find_skills(query, domain=domain, limit=limit)
        policies = await semantic.find_policies(query, limit=limit)
        knowledge = await semantic.search_knowledge(query, domain=domain, limit=limit)
        echo_json(
            {
                "skills": skills,
                "policies": policies,
                "knowledge": knowledge,
            },
        )

    run_async(_run())


@memory.command("working")
@click.option("--session-id", default="cli", show_default=True)
@click.option("--limit", default=20, type=int, show_default=True)
def memory_working(session_id: str, limit: int) -> None:
    """Show working memory items for a session."""

    async def _run() -> None:
        from aria.adapters.redis import get_state_store

        store = await get_state_store()
        items = await store.get_memory(session_id, limit=limit)
        echo_json(items)

    run_async(_run())


@memory.command("clear")
@click.option("--session-id", default="cli", show_default=True)
def memory_clear(session_id: str) -> None:
    """Clear working memory for a session."""

    async def _run() -> None:
        from aria.adapters.redis import get_state_store

        store = await get_state_store()
        await store.clear_memory(session_id)
        click.echo(f"Cleared working memory for session: {session_id}")

    run_async(_run())
