"""Data transparency controls for the UI layer."""

from __future__ import annotations

from typing import Any

from aria.governance import DataCategory, get_deletion_engine, get_user_data_controls
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class DataTransparencyAPI:
    """Provides user-facing data control actions."""

    async def get_data_categories(self, user_id: str) -> list[dict[str, Any]]:
        from aria.governance.schema import RETENTION_POLICIES  # noqa: PLC0415

        categories: list[dict[str, Any]] = []
        for cat, policy in RETENTION_POLICIES.items():
            categories.append({
                "id": cat.value,
                "name": cat.value.replace("_", " ").title(),
                "description": self._describe(cat),
                "retention_days": policy.retention_window_days,
                "deletion_type": policy.deletion_type.value,
                "can_delete": cat in {DataCategory.USER_PROVIDED, DataCategory.MEMORY_LEARNED, DataCategory.CREDENTIALS_SECRETS},
            })
        return categories

    async def delete_category(self, user_id: str, category_id: str) -> dict[str, Any]:
        ctrl = get_user_data_controls()
        cat = DataCategory(category_id)
        return await ctrl.request_deletion(user_id, [cat])

    async def reset_skills(self, user_id: str) -> dict[str, Any]:
        ctrl = get_user_data_controls()
        return await ctrl.purge_memory(user_id)

    async def revoke_access(self, user_id: str) -> dict[str, Any]:
        ctrl = get_user_data_controls()
        return await ctrl.revoke_credentials(user_id)

    @staticmethod
    def _describe(cat: DataCategory) -> str:
        return {
            DataCategory.USER_PROVIDED: "Documents, resumes, and files you uploaded",
            DataCategory.CREDENTIALS_SECRETS: "API keys, login tokens, and secrets",
            DataCategory.EXECUTION_ARTIFACTS: "Screenshots, logs from task execution",
            DataCategory.MEMORY_LEARNED: "Skills, patterns, and knowledge ARIA learned",
            DataCategory.LOGS_AUDIT: "System audit logs (personal data redacted on delete)",
            DataCategory.SYSTEM_METADATA: "Internal system metadata",
        }.get(cat, cat.value)


_api: DataTransparencyAPI | None = None


def get_data_transparency_api() -> DataTransparencyAPI:
    global _api  # noqa: PLW0603
    if _api is None:
        _api = DataTransparencyAPI()
    return _api
