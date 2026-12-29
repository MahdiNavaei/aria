# Topic Ownership

Topic ownership is defined in `contracts/kafka/topics.yml`.

## Review Policy
1. Any new topic must include:
   - producer paths
   - consumer paths
   - schema subject
   - retention expectation
   - SLA (`P0/P1/P2`)
2. Any code reference to a topic not present in `topics.yml` fails CI via:
   - `scripts/ci/check_topic_ownership.py`
3. CODEOWNERS enforces review on critical paths:
   - `contracts/event_envelope/**`
   - `contracts/kafka/**`
   - `src/aria/adapters/kafka/**`
   - `src/aria/models/events/**`

## Related Governance Docs
- Schema governance and upgrade-order rule: `docs/schema-governance.md`
- Repository rulesets setup: `docs/repo-rulesets.md`
- Stable required CI checks: `docs/ci-required-checks.md`
