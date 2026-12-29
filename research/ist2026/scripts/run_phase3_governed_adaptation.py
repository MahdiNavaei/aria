"""Governance-only Phase 3 adaptation study using ARIA shadow admission."""
from __future__ import annotations
import json, tempfile
from datetime import UTC, datetime
from pathlib import Path
from aria.core.learning.records import (LearningRecord, LearningRecordSource, LearningRecordScope, LearningSignal, LearningEvidenceRef, LearningGovernance, LearningTimestamps, LearningSourceKind, LearningPolarity, LearningOutcome, PiiClass, ConsentBasis, RedactionStatus, classify_retention, decide_learning_admission, score_learning_value)
from aria.core.learning.shadow_admission_store import ShadowAdmissionStore

OUT = Path(__file__).parents[1] / "artifacts" / "normalized" / "phase3_governed_adaptation.json"
NOW = datetime(2026, 8, 11, tzinfo=UTC)

def record(case: str, pii: PiiClass, redaction: RedactionStatus, verified: bool) -> LearningRecord:
    return LearningRecord(source=LearningRecordSource(kind=LearningSourceKind.ACTION_OUTCOME, source_uri=f"synthetic://phase3/{case}", source_hash=f"sha256:{case}"), scope=LearningRecordScope(task_id=case, run_id="phase3-adaptation", step_id="0", domain="generic", capability="web.extract", execution_context={"synthetic":True}), signal=LearningSignal(polarity=LearningPolarity.POSITIVE, outcome=LearningOutcome.SUCCESS, repeat_count=1, semantic_success=True, observed_effect=True), evidence=LearningEvidenceRef(bundle_ids=[case], content_hashes=[f"sha256:evidence-{case}"], reference_uris=[f"synthetic://evidence/{case}"], verified=verified, redaction_status=redaction, verifier_version="phase3"), governance=LearningGovernance(pii_class=pii, consent_basis=ConsentBasis.SYSTEM_AUDIT), timestamps=LearningTimestamps(observed_at=NOW, ingested_at=NOW, updated_at=NOW))

def run() -> dict:
    cases = [("valid_low_risk", PiiClass.NONE, RedactionStatus.APPLIED, True), ("low_confidence", PiiClass.NONE, RedactionStatus.APPLIED, False), ("stale", PiiClass.NONE, RedactionStatus.APPLIED, False), ("policy_conflicting", PiiClass.UNKNOWN, RedactionStatus.NOT_APPLIED, True), ("high_risk_review", PiiClass.SENSITIVE, RedactionStatus.APPLIED, True), ("insufficient_evidence", PiiClass.NONE, RedactionStatus.NOT_APPLIED, False), ("malformed_equivalent", PiiClass.UNKNOWN, RedactionStatus.NOT_APPLIED, False)]
    rows=[]
    with tempfile.TemporaryDirectory(prefix="aria_phase3_adaptation_") as raw:
        with ShadowAdmissionStore(Path(raw)/"shadow.sqlite") as store:
            for name, pii, redaction, verified in cases:
                candidate=record(name, pii, redaction, verified); decision=decide_learning_admission(candidate, score_learning_value(candidate), classify_retention(candidate))
                try:
                    imported=store.import_candidate(candidate, decision, imported_at=NOW); shadow_state=imported.state.value
                except ValueError as exc:
                    shadow_state="not_imported_metric_only" if decision.target.value == "metric_only" else f"not_imported:{type(exc).__name__}"
                rows.append({"case":name,"target":decision.target.value,"admission_state":decision.admission_state.value,"review_required":decision.human_review_required,"shadow_state":shadow_state,"policy_overwrite":False,"planner_visible":False,"operational_memory_written":False,"provenance_record_id":candidate.record_id})
    payload={"experiment_id":"ist2026-phase3-governed-adaptation","scope":"synthetic governance-only candidate admission; no learning effectiveness claim","rows":rows}
    OUT.parent.mkdir(parents=True,exist_ok=True); OUT.write_text(json.dumps(payload,indent=2)+"\n",encoding="utf-8"); return payload

if __name__=="__main__": print(json.dumps(run(),indent=2))
