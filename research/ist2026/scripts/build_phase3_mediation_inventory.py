"""Build the mediation inventory for the Phase 3 evaluated adapters.

This intentionally inventories the reachable experiment surface (the local
Git/repository adapters and BrowserAdapter), rather than claiming coverage for
unexercised production integrations.
"""

from __future__ import annotations

import json
from pathlib import Path

from aria.adapters.browser.adapter import BrowserAdapter
from research.ist2026.phase3_git import LocalGitAdapter, LocalRepoAdapter


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "artifacts" / "normalized" / "capability_mediation_inventory.json"


def _record(adapter: str, capability: str) -> dict[str, object]:
    side_effect = capability in {
        "repo.write_file", "repo.edit_file", "git.create_local_branch", "git.local_commit",
        "web.navigate", "web.click", "web.fill", "web.select", "web.upload", "web.scroll",
    }
    return {
        "adapter": adapter,
        "capability": capability,
        "side_effect_class": "write_or_submit" if side_effect else "read",
        "governance_entry_point": "HandExecutor.execute(CapabilityCall)",
        "rbac_check": "PermissionPreflightChecker.check",
        "policy_check": "ActionFirewall.evaluate",
        "trust_check": "TrustGate.check_execution; scored registry only when mcp_server is non-local",
        "hitl_applicability": "CapabilitySafetyMatrix / two-phase approval where required",
        "authorization_object": "CapabilityCall confirmation_token or metadata.phase2_approved",
        "evidence_emitted": "ExecutionEvidencePack plus Hand producer instrumentation",
        "test_coverage": "phase3 Git/Browser smoke; authorization-negative test for write paths",
        "possible_bypass": "Direct adapter.execute bypasses Hand by design; not a supported execution entry point",
        "evaluated_runtime": True,
    }


def build() -> list[dict[str, object]]:
    # Instantiation only exposes declared capability metadata; no browser or Git
    # side effect is performed while building this inventory.
    adapters = [
        ("BrowserAdapter", BrowserAdapter().capabilities),
        ("LocalGitAdapter", LocalGitAdapter(Path.cwd()).capabilities),
        ("LocalRepoAdapter", LocalRepoAdapter(Path.cwd()).capabilities),
    ]
    rows = [_record(name, capability.value) for name, capabilities in adapters for capability in capabilities]
    rows.sort(key=lambda row: (str(row["adapter"]), str(row["capability"])))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    return rows


if __name__ == "__main__":
    print(len(build()))
