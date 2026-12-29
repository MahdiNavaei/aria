# Phase 04 Security Wall

## Objective
Implement a non-bypassable two-sided policy wall:
- Input Firewall before Brain/Teacher/Judge/tools.
- Output/Action Firewall before Hand adapter execution.

## Enforcement Points
- `src/aria/core/policy_wall/input_firewall.py`
- `src/aria/core/policy_wall/action_firewall.py`
- Eye integration: `src/aria/core/eye/eye.py`
- Hand integration: `src/aria/core/hand/executor.py`, `src/aria/core/hand/hand.py`

## Redaction Fail-Closed Boundary
- Shared redaction module: `src/aria/core/security/redaction.py`
- Producer boundary: `src/aria/adapters/kafka/event_bus.py`
- Log filter boundary: `src/aria/utils/logging.py`
- Teacher/Judge boundary: `src/aria/core/teacher_judge/redaction.py`

## Supply-Chain CI Controls
- Vendor pinning: `scripts/ci/check_vendor_pinning.py`
- Raw PII/secret gate: `scripts/ci/check_no_raw_pii_secrets.py`
- SBOM generation: `scripts/generate_sbom.py`
- Provenance generation: `scripts/generate_provenance.py`
- Gate orchestrator: `scripts/ci/check_phase4_security_gates.py`

## Workflow
- `.github/workflows/phase4_security_wall_gates.yml`
- Required status checks:
  - `phase4/security_policy_tests`
  - `phase4/security_supply_chain_gates`
  - `phase4/security_governance_parity`

## Strict Mode Notes
- CI/production default `policy_wall.mode=strict`.
- Missing signing env (`ARIA_SIGNING_KEY_REF`) fails supply-chain gate unless explicitly waived (local-only option).

## Local Repro
```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe -m pytest tests/unit/core/policy_wall tests/unit/core/security/test_redaction_fail_closed.py tests/unit/scripts/test_phase4_security_gate_scripts.py -q
.\.venv\Scripts\python.exe scripts/ci/check_phase4_security_gates.py --repo-root . --allow-missing-signing-config
```

