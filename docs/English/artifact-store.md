---
title: "Artifact Store Specification"
version: v1
date: "2026-01-31"
---

# Artifact Store Specification

**Version:** v1 (2026-01-31)

## 1) Purpose

Artifact Store is the official repository of **non-event** data that must:

- be versioned
- be reviewable/diffable (especially in GitHub)
- be usable for replay and learning
- be stored outside Kafka (refs-only in events)

## 2) Artifact Categories

### 2.1 Knowledge Artifacts (reusable)

These are "learned assets":

- **Skills:** Execution macros (sequence of capabilities), often domain-specific
- **Policies:** Guard/route/safety rules, global or domain-specific
- **UIRefs:** Semantic anchors with multi-locator, learnable from human/vision
- **Selectors (optional):** Locator packs or strategies stored separately from UIRef

### 2.2 Runtime Artifacts (for replay/debug/learning)

Tied to a run:

- **Observations:** Environment state summary + metadata; usually JSON and can reference snapshots
- **Snapshots:** Screenshot; DOM snapshot (html); (optional) accessibility tree snapshot

## 3) Storage Backends

### 3.1 MVP Mode (Local + Git) — MVP decision

**In MVP only this mode is used:**

- **Path:** `artifacts/` in repo (or beside repo).
- **Knowledge Artifacts (skills, policies, ui_refs, selectors):** Stored in Git under `artifacts/` so PR review and versioning are possible.
- **Snapshots (screenshot, DOM, observations):** Stored **outside repo** (e.g. local folder `artifacts/snapshots/` in `.gitignore`, or temp path with short retention). In MVP snapshots are not committed to Git to keep repo light.
- **Summary:** MVP = Local + Git for Knowledge Artifacts; Snapshots local only and outside Git.

### 3.2 Local Object Store (MinIO) + Git hybrid (post-MVP)

skills/policies/ui_refs in Git; snapshots/observations in MinIO.

- **Pros:** Both reviewable and scalable storage.
- **Cons:** Requires local config and credentials.

## 4) Folder Layout & Naming Convention

### 4.1 Root Structure

```text
artifacts/
  skills/v1/...
  policies/v1/...
  ui_refs/v1/...
  selectors/v1/...
  observations/v1/...
  snapshots/v1/...
```

### 4.2 Scope Segmentation

Artifacts can be: **global/** (usable everywhere); **domain/<domain>/** (e.g. greenhouse/lever); (optional) **page_signature/** to limit reuse.

### 4.3 Canonical Filenames

Suggested rule: **&lt;type&gt;__&lt;semantic_or_name&gt;__&lt;date&gt;__&lt;shortid&gt;.&lt;ext&gt;**

Examples:

- skill__apply_greenhouse_simple__20260131__f91d2a.yaml
- policy__captcha_requires_human__20260131__91aa0f.yaml
- ui_ref__apply_button__pageSig_7b91__20260131__7a2c.yaml

**Rules:** All lowercase; separator: __; no spaces; domain in path, not in filename.

## 5) Reference Formats (artifact_ref / snapshot_ref)

### 5.1 Supported URI Schemes

- Local file: `file://artifacts/ui_refs/v1/domain/boards.greenhouse.io/ui_ref__apply_button__...yaml`
- Object store: `s3://agentic-artifacts/snapshots/v1/sessions/.../screenshot__...png`

### 5.2 Snapshot Refs (Content-Addressed)

For snapshots the ref must be content-addressed (ADR-008): **shot_sha256_&lt;first16&gt;**; **dom_sha256_&lt;first16&gt;**; **obs_sha256_&lt;first16&gt;**.

**Contract:** Ref must resolve to physical path (loader mapping); integrity check by re-hash must be possible.

## 6) Artifact Lifecycle (Learning → Stable)

### 6.1 States

- **learned:** Produced from human correction or traces; may be noisy
- **validated:** At least N successful replays/real-runs; conflicts with policies checked
- **stable:** Ready for general reuse; changes go through review

### 6.2 Promotion Rules (example)

- **UIRef:** learned → validated if resolved successfully 3 times in domain/pageSig
- **Skill:** learned → validated if success rate > 80% on golden traces
- **Policy:** validated → stable if low false-positive and no safety regression

## 7) Retention & Privacy

### 7.1 Data Minimization

Events must not carry raw PII; snapshots may contain PII → store with limits.

### 7.2 Retention Defaults (suggested)

- **snapshots:** Short-term (e.g. 7–30 days) or only for selected runs
- **observations:** Medium (e.g. 30–90 days)
- **skills/policies/ui_refs:** Long-term and versioned

### 7.3 Deletion Workflow

Deleting a session must include: deleting related snapshot and observation files; invalidating refs (if you have an index); keeping minimal metadata only if needed.

## 8) Access & Integrity

- Artifact store must be reliably read-after-write
- In object store, bucket policy/ACL must be clear
- For snapshots: verify hash on load

## 9) Operational Notes

- **Artifact Index (optional but recommended):** Maintain mapping ref → path/metadata; helps GC and search.
- **Garbage Collection:** Remove snapshots that are no longer referenced; or delete by retention window.

## 10) Appendix: Artifact Type Summary

| Artifact Type   | Format | Where        | Produced by           | Used by                 |
|-----------------|--------|--------------|------------------------|-------------------------|
| Skill           | YAML   | skills/      | Learning / Human demo  | Brain                   |
| Policy          | YAML   | policies/    | Learning / Manual      | Brain                   |
| UIRef           | YAML   | ui_refs/     | Learning / Human/Vision| Hand                    |
| Selector        | JSON   | selectors/   | Learning               | Hand                    |
| Observation     | JSON   | observations/| Hand                   | Brain/Replay/Learning    |
| Snapshot (shot/dom) | PNG/HTML | snapshots/ | Hand                   | Replay/Eye              |
