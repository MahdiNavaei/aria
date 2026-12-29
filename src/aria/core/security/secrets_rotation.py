"""Runtime secrets rotation scheduler."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Callable

from aria.core.security.secrets import SecretsManager, get_secrets_manager


@dataclass(slots=True)
class RotationRule:
    """Rotation policy for one secret."""

    name: str
    every_seconds: int
    last_rotated_at: datetime | None = None

    def due(self, now: datetime) -> bool:
        if self.last_rotated_at is None:
            return True
        return now - self.last_rotated_at >= timedelta(seconds=max(1, self.every_seconds))


class SecretRotationScheduler:
    """Evaluate and execute due secret rotations."""

    def __init__(self, secrets: SecretsManager | None = None) -> None:
        self._secrets = secrets or get_secrets_manager()
        self._rules: dict[str, RotationRule] = {}

    def register(self, secret_name: str, *, every_seconds: int) -> RotationRule:
        """Register one rotation rule."""
        rule = RotationRule(name=secret_name, every_seconds=every_seconds)
        self._rules[secret_name] = rule
        return rule

    def rotate_due(
        self,
        fetch_new_value: Callable[[str], str | None],
    ) -> int:
        """Rotate all due secrets using fetch callback."""
        now = datetime.now(UTC)
        rotated = 0
        for name, rule in self._rules.items():
            if not rule.due(now):
                continue
            new_value = fetch_new_value(name)
            if not new_value:
                continue
            updated = self._secrets.rotate_secret(name, new_value)
            if updated is None:
                continue
            rule.last_rotated_at = now
            rotated += 1
        return rotated


_scheduler: SecretRotationScheduler | None = None


def get_secret_rotation_scheduler() -> SecretRotationScheduler:
    """Return singleton rotation scheduler."""
    global _scheduler  # noqa: PLW0603
    if _scheduler is None:
        _scheduler = SecretRotationScheduler()
    return _scheduler
