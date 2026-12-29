"""User rights and data controls."""

from __future__ import annotations

from typing import Any

from aria.governance.deletion import DeletionEngine, get_deletion_engine
from aria.governance.schema import DataCategory


class UserDataControls:
    def __init__(self, deletion_engine: DeletionEngine | None = None) -> None:
        self._deletion = deletion_engine or get_deletion_engine()

    async def request_deletion(self, user_id: str, categories: list[DataCategory]) -> dict[str, Any]:
        results: dict[str, Any] = {}
        for cat in categories:
            rec = await self._deletion.delete_data(
                category=cat, data_ids=[f"{user_id}:{cat.value}"],
                trigger="user_deletion_request", operator=f"user:{user_id}",
            )
            results[cat.value] = {"deletion_id": rec.deletion_id, "type": rec.deletion_type.value}
        return results

    async def purge_memory(self, user_id: str) -> dict[str, Any]:
        rec = await self._deletion.delete_data(
            category=DataCategory.MEMORY_LEARNED,
            data_ids=[f"{user_id}:memory_learned"],
            trigger="user_triggered_purge",
            operator=f"user:{user_id}",
        )
        return {DataCategory.MEMORY_LEARNED.value: {"deletion_id": rec.deletion_id, "type": rec.deletion_type.value}}

    async def revoke_credentials(self, user_id: str) -> dict[str, Any]:
        rec = await self._deletion.delete_data(
            category=DataCategory.CREDENTIALS_SECRETS,
            data_ids=[f"{user_id}:credentials_secrets"],
            trigger="manual_revoke",
            operator=f"user:{user_id}",
        )
        return {DataCategory.CREDENTIALS_SECRETS.value: {"deletion_id": rec.deletion_id, "type": rec.deletion_type.value}}


_ctrl: UserDataControls | None = None


def get_user_data_controls() -> UserDataControls:
    global _ctrl  # noqa: PLW0603
    if _ctrl is None:
        _ctrl = UserDataControls()
    return _ctrl
