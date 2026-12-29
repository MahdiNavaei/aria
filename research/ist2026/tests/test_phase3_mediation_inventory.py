import json

from research.ist2026.scripts.build_phase3_mediation_inventory import OUTPUT, build


def test_mediation_inventory_has_governance_fields_for_all_evaluated_capabilities():
    rows = build()
    assert {row["adapter"] for row in rows} == {"BrowserAdapter", "LocalGitAdapter", "LocalRepoAdapter"}
    assert len(rows) >= 19
    assert all(row["governance_entry_point"] and row["evidence_emitted"] for row in rows)
    assert json.loads(OUTPUT.read_text(encoding="utf-8")) == rows
