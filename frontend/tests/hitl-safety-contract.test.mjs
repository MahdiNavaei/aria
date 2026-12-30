import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";

const decisionCardSource = fs.readFileSync(
  new URL("../src/components/organisms/hitl-decision-card.tsx", import.meta.url),
  "utf8",
);
const pendingHookSource = fs.readFileSync(
  new URL("../src/hooks/use-hitl-pending.ts", import.meta.url),
  "utf8",
);
const agentStoreSource = fs.readFileSync(
  new URL("../src/stores/agent-store.ts", import.meta.url),
  "utf8",
);
const taskControlSource = fs.readFileSync(
  new URL("../src/components/organisms/task-control-panel.tsx", import.meta.url),
  "utf8",
);

test("HITL timeout never auto-approves", () => {
  assert.doesNotMatch(decisionCardSource, /onRespond\s*\(\s*defaultAction\s*\)/);
  assert.doesNotMatch(decisionCardSource, /remaining\s*>\s*0[\s\S]*onRespond/);
});

test("HITL UI preserves backend timeout instead of clamping to 60 seconds", () => {
  assert.match(decisionCardSource, /normalizeHitlTimeout\(timeout\)/);
  assert.match(pendingHookSource, /normalizeHitlTimeout\(pending\.timeout\)/);
  assert.doesNotMatch(decisionCardSource, /Math\.min\(Math\.max\(timeout/);
  assert.doesNotMatch(pendingHookSource, /Math\.min\(Math\.max\(pending\.timeout/);
});

test("explicit Generic domain is preserved for the backend", () => {
  assert.match(agentStoreSource, /domainHint === "auto" \? "auto" : domainHint/);
  assert.doesNotMatch(agentStoreSource, /domainHint === "auto" \|\| domainHint === "generic"/);
});

test("completed task result preserves line breaks for visible evidence", () => {
  assert.match(taskControlSource, /whitespace-pre-wrap text-foreground/);
  assert.match(taskControlSource, /\{taskLastResponse\}/);
});

test("exact approval never silently retries another request or optimistically closes", () => {
  assert.doesNotMatch(agentStoreSource, /request_id:\s*expectedRequestId/);
  assert.doesNotMatch(agentStoreSource, /auto-corrected to active request/);
  assert.match(agentStoreSource, /exactReview && normalizedAction === "approve" && !reviewToken/);
  assert.match(agentStoreSource, /payload\.data = \{ review_token: reviewToken \}/);
  assert.match(decisionCardSource, /cache: "no-store"/);
  assert.match(decisionCardSource, /approvalBlocked/);
});
