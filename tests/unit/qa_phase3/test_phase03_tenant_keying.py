from __future__ import annotations

from aria.core.reliability.effect_ledger import EffectLedger


def test_phase03_effect_ledger_key_is_tenant_namespaced() -> None:
    key_a = EffectLedger._ledger_key(tenant_id="tenant-a", idempotency_key="idem-1")  # noqa: SLF001
    key_b = EffectLedger._ledger_key(tenant_id="tenant-b", idempotency_key="idem-1")  # noqa: SLF001

    assert key_a.startswith("effect:tenant-a:")
    assert key_b.startswith("effect:tenant-b:")
    assert key_a != key_b
