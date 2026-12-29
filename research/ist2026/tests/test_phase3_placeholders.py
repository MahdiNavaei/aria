import json
from research.ist2026.scripts.build_phase3_placeholders import ROOT, build

def test_phase3_placeholders_are_explicitly_not_run():
    counts = build()
    assert counts == {"tables": 10, "figures": 8}
    rows = [json.loads(path.read_text(encoding="utf-8")) for path in (ROOT / "tables").glob("phase3_*_placeholder.json")]
    assert len(rows) == 10 and all(row["status"] == "NOT_RUN" for row in rows)
