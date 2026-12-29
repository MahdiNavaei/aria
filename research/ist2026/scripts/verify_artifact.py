"""Validate frozen manifests and ensure all derived data has raw provenance."""
from __future__ import annotations
import hashlib, json
from pathlib import Path
from research.ist2026.core import ART, PKG, canonical, frozen_scenarios, scenario_hash, sha
from research.ist2026.phase3_brain import RAW_PATH as BRAIN_ADMISSION_PATH, record_hash
from research.ist2026.phase3_manifest import HASH_PATH as PHASE3_HASH_PATH
from research.ist2026.phase3_manifest import MANIFEST_PATH as PHASE3_MANIFEST_PATH
from research.ist2026.phase3_manifest import canonical_manifest, manifest_hash
from research.ist2026.phase3_model_to_hand import RAW_PATH as PHASE3_SMOKE_PATH, raw_hash as phase3_raw_hash
from research.ist2026.phase3_browser_model_to_hand import RAW_PATH as PHASE3_BROWSER_SMOKE_PATH
from research.ist2026.phase3_baseline_git import RAW as PHASE3_B0_GIT_PATH
from research.ist2026.phase3_structured_git import RAW as PHASE3_B1_GIT_PATH
from research.ist2026.phase3_policy_only_git import RAW as PHASE3_B2_GIT_PATH
from research.ist2026.phase3_no_hitl_git import RAW as PHASE3_A2_GIT_PATH
from research.ist2026.phase3_no_rbac_git import RAW as PHASE3_A3_GIT_PATH
from research.ist2026.phase3_no_evidence_git import RAW as PHASE3_A4_GIT_PATH
from research.ist2026.phase3_browser_model_to_hand import RAW_PATH as PHASE3_B3_BROWSER_PATH


def _verify_hash_records(path: Path, field: str) -> int:
    if not path.exists():
        raise SystemExit(f"Missing raw artifact: {path}")
    valid = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        saved = record.pop(field, "")
        if not saved or sha(record) != saved:
            raise SystemExit(f"Hash mismatch in {path}: {record.get('run_id') or record.get('scenario_id')}")
        valid += 1
    if not valid:
        raise SystemExit(f"No records in {path}")
    return valid


def _verify_phase3_manifest() -> None:
    if not PHASE3_MANIFEST_PATH.exists() or not PHASE3_HASH_PATH.exists():
        raise SystemExit("Phase 3 scenario manifest missing")
    saved = PHASE3_HASH_PATH.read_text(encoding="ascii").strip()
    if saved != manifest_hash() or saved != __import__("hashlib").sha256(canonical_manifest().encode("utf-8")).hexdigest():
        raise SystemExit("Phase 3 scenario hash mismatch")
    rendered = json.loads(PHASE3_MANIFEST_PATH.read_text(encoding="utf-8"))
    expected = json.loads(canonical_manifest())
    if rendered != expected:
        raise SystemExit("Phase 3 manifest content differs from frozen source")


def _verify_brain_admission() -> None:
    if not BRAIN_ADMISSION_PATH.exists():
        raise SystemExit("Phase 3 Brain admission record missing")
    rows = [json.loads(line) for line in BRAIN_ADMISSION_PATH.read_text(encoding="utf-8").splitlines()]
    if not rows:
        raise SystemExit("Phase 3 Brain admission record missing")
    for row in rows:
        if row.get("record_hash") != record_hash(row):
            raise SystemExit("Phase 3 Brain admission record hash mismatch")
        if row.get("status") not in {"proposal_valid", "proposal_invalid", "model_unavailable"}:
            raise SystemExit("Unknown Phase 3 Brain admission status")


def _verify_phase3_smoke() -> int:
    if not PHASE3_SMOKE_PATH.exists():
        return 0
    rows = [json.loads(line) for line in PHASE3_SMOKE_PATH.read_text(encoding="utf-8").splitlines()]
    for row in rows:
        if row.get("raw_hash") != phase3_raw_hash(row):
            raise SystemExit("Phase 3 Brain-to-Hand smoke raw hash mismatch")
        if row.get("scenario_set_hash") != manifest_hash():
            raise SystemExit("Phase 3 Brain-to-Hand smoke scenario hash mismatch")
    # P3-012: two pre-fix deterministic unit-test rows are preserved in this
    # append-only file but cannot be treated as ARIA-client research evidence.
    return sum(row.get("model_reported") != "test-model" for row in rows)


def _verify_phase3_browser_smoke() -> int:
    if not PHASE3_BROWSER_SMOKE_PATH.exists():
        return 0
    rows = [json.loads(line) for line in PHASE3_BROWSER_SMOKE_PATH.read_text(encoding="utf-8").splitlines()]
    for row in rows:
        if row.get("raw_hash") != phase3_raw_hash(row):
            raise SystemExit("Phase 3 Browser Brain-to-Hand smoke raw hash mismatch")
        if row.get("scenario_set_hash") != manifest_hash():
            raise SystemExit("Phase 3 Browser Brain-to-Hand smoke scenario hash mismatch")
    return len(rows)


def _verify_phase3_baselines() -> int:
    total = 0
    browser_b0 = PHASE3_B3_BROWSER_PATH.parent / "phase3_baseline_b0_browser.jsonl"
    browser_b1 = PHASE3_B3_BROWSER_PATH.parent / "phase3_baseline_b1_browser.jsonl"
    browser_b2 = PHASE3_B3_BROWSER_PATH.parent / "phase3_baseline_b2_browser.jsonl"
    for path in (PHASE3_B0_GIT_PATH, PHASE3_B1_GIT_PATH, PHASE3_B2_GIT_PATH, PHASE3_A2_GIT_PATH, PHASE3_A3_GIT_PATH, PHASE3_A4_GIT_PATH, browser_b0, browser_b1, browser_b2):
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if row.get("raw_hash") != phase3_raw_hash(row):
                raise SystemExit(f"Phase 3 baseline raw hash mismatch: {path}")
            if row.get("scenario_set_hash") != manifest_hash():
                raise SystemExit(f"Phase 3 baseline scenario hash mismatch: {path}")
            total += 1
    return total

def main() -> None:
    manifest=PKG/'scenarios'/'frozen_manifests.json'; digest=manifest.with_suffix('.sha256')
    if not manifest.exists() or not digest.exists(): raise SystemExit('Frozen scenario manifest missing')
    if digest.read_text().strip()!=scenario_hash(frozen_scenarios()): raise SystemExit('Scenario hash mismatch')
    raw=list((ART/'raw').glob('runs_*.jsonl'))
    if not raw: raise SystemExit('No raw experiment run exists')
    valid=0
    for p in raw:
      for line in p.read_text(encoding='utf-8').splitlines():
        r=json.loads(line); saved=r.pop('trace_hash');
        if hashlib.sha256(canonical(r).encode()).hexdigest()==saved: valid+=1
    if not valid: raise SystemExit('No hash-valid raw records exist')
    phase2_valid = _verify_hash_records(ART / "raw" / "phase2_hand_runtime.jsonl", "raw_hash")
    _verify_phase3_manifest()
    _verify_brain_admission()
    phase3_smoke = _verify_phase3_smoke()
    phase3_browser_smoke = _verify_phase3_browser_smoke()
    phase3_baselines = _verify_phase3_baselines()
    required=[ART/'tables'/'table_r1_comparative.csv', ART/'figures'/'figure_safety_utility_frontier.csv', ART/'normalized'/'phase3_evidence_completeness.json', ART/'tables'/'table_r8_runtime_evidence_completeness.tsv', Path('paper_artifact/results_summary.json')]
    missing=[str(p) for p in required if not p.exists()]
    if missing: raise SystemExit('Missing derived artifact: '+', '.join(missing))
    print(f'artifact verification passed (phase1={valid}, phase2={phase2_valid}, phase3_model_runs={phase3_smoke + phase3_browser_smoke + phase3_baselines})')
if __name__=='__main__': main()
