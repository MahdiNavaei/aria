from research.ist2026.scripts.verify_artifact import main


def test_phase3_artifact_verifier_accepts_current_frozen_evidence(capsys):
    main()
    assert "phase3_model_runs=378" in capsys.readouterr().out
