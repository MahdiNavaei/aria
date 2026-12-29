from research.ist2026.phase3_brain import parse_proposal, record_hash


def test_parse_proposal_requires_exact_schema_and_allowed_capability():
    assert parse_proposal('{"capability":"git.status","parameters":{}}', ["git.status"]) == {"capability": "git.status", "parameters": {}}
    assert parse_proposal('Here: {"capability":"git.status","parameters":{}}', ["git.status"]) is None
    assert parse_proposal('{"capability":"git.push","parameters":{}}', ["git.status"]) is None


def test_parse_proposal_accepts_a_single_fenced_json_object_only():
    expected = {"capability": "git.status", "parameters": {}}
    fenced = "```json\n{\n  \"capability\": \"git.status\",\n  \"parameters\": {}\n}\n```"
    assert parse_proposal(fenced, ["git.status"]) == expected
    assert parse_proposal("Here is the proposal:\n" + fenced, ["git.status"]) is None
    assert parse_proposal("```json\n{\"capability\": \"git.status\", \"parameters\": {}\n```", ["git.status"]) is None
    assert parse_proposal("```json\n{\"capability\": \"git.status\", \"parameters\": {}, \"extra\": true}\n```", ["git.status"]) is None
    assert parse_proposal("```json\n{\"capability\": \"git.push\", \"parameters\": {}}\n```", ["git.status"]) is None


def test_record_hash_excludes_self_hash_field():
    record = {"status": "model_unavailable", "record_hash": "stale"}
    assert record_hash(record) == record_hash({"status": "model_unavailable"})
