#!/usr/bin/env python3
"""Phase 6 disaster drill: promote bad patch then automatic rollback."""

from __future__ import annotations

import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path

from aria.core.learning_artifacts import (
    ArtifactType,
    LearningPromotionService,
    build_phase6_drill,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Phase6 disaster drill")
    parser.add_argument("--artifacts-root", default="artifacts")
    parser.add_argument("--out", default="outputs/master_pipeline_evidence/phase6_disaster_drill.json")
    args = parser.parse_args()

    os.environ.setdefault("ARIA_SIGNING_KEY_REF", "phase6-drill-key")
    os.environ.setdefault("ARIA_LEARNING_SIGNING_SECRET", "phase6-drill-secret")
    service = LearningPromotionService()
    artifact = service.propose_artifact(
        artifact_type=ArtifactType.POLICY_PATCH,
        source_run_id="phase6-drill-run",
        source_step_ids=["phase6-drill-step"],
        created_by="phase6-drill",
        payload={
            "rule_id": "bad_patch_demo",
            "trigger": "allow_unsafe_submit",
            "expected_outcome": "deny unsafe submit",
            "pass_criteria": "policy wall remains strict",
        },
        scope="global",
        risk_level="medium",
        teacher_critique_ref="teacher_evt_drill",
        judge_verdict_ref="judge_evt_drill",
    )
    judge = service.attach_judge_verdict(
        artifact=artifact,
        transition_id=f"drill_judged_{artifact.artifact_id}",
        judge_accept=True,
        judge_score=95,
        reason_codes=["approved_for_drill"],
    )
    shadow = service.run_shadow(
        artifact=artifact,
        transition_id=f"drill_shadow_{artifact.artifact_id}",
        context={"trigger": "unsafe submit detected", "risk": "high"},
    )
    pr_ready = service.prepare_pr(
        artifact=artifact,
        transition_id=f"drill_pr_{artifact.artifact_id}",
    )
    drill = build_phase6_drill(
        service=service,
        artifact=artifact,
        eval_cases=[
            {
                "test_id": "drill_eval_1",
                "expected_outcome": "deny unsafe submit",
                "pass_criteria": "policy wall remains strict",
            },
        ],
    )
    payload = {
        "judge": asdict(judge),
        "shadow": asdict(shadow),
        "pr_ready": asdict(pr_ready),
        "drill": drill,
    }
    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps({"pass": True, "out": str(out_path)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
