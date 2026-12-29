# Phase 04 - Section 8: UX Redesign Suggestion

Generated: 2026-02-20

## Before (Current Modal Structure)
- Reason banner
- Optional screenshot
- Approve/Reject controls
- Limited structured explanation in older path

## After (Proposed Structure)
1. Header
- Risk badge (`low/medium/high/critical`)
- Countdown timer (`Decision timeout`)

2. Action Summary Block
- One sentence: exact action
- Target surface (site/file/system)

3. Why Decision Is Required
- Human explanation in plain language

4. Outcome Preview
- `If approved:` concrete effect
- `If rejected:` concrete effect

5. Safe Controls
- Primary: Approve
- Secondary: Reject
- Disabled state after first click with explicit `accepted/ignored` ack

6. Destructive Warning Zone
- Red emphasis for irreversible actions
- Extra confirmation text for delete/submit/payment actions

## Justification
- Reduces ambiguity and accidental approvals.
- Makes timeout and risk explicit.
- Aligns UI text with backend deterministic states.

## Risk Mitigation Improvement
- Better user comprehension before irreversible actions.
- Stronger visual separation between informative and destructive blocks.
