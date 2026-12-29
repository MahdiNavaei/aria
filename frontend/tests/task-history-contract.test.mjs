import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";

const agentStoreSource = fs.readFileSync(
  new URL("../src/stores/agent-store.ts", import.meta.url),
  "utf8",
);
const connectionManagerSource = fs.readFileSync(
  new URL("../src/lib/websocket/connection-manager.ts", import.meta.url),
  "utf8",
);
const taskHookSource = fs.readFileSync(
  new URL("../src/hooks/use-tasks.ts", import.meta.url),
  "utf8",
);
const taskPageSource = fs.readFileSync(
  new URL("../src/app/tasks/page.tsx", import.meta.url),
  "utf8",
);
const taskDetailPageSource = fs.readFileSync(
  new URL("../src/app/tasks/[taskId]/page.tsx", import.meta.url),
  "utf8",
);
const dashboardPageSource = fs.readFileSync(
  new URL("../src/app/page.tsx", import.meta.url),
  "utf8",
);

test("task start waits for server-assigned task id", () => {
  assert.match(agentStoreSource, /taskId:\s*null/);
  assert.doesNotMatch(agentStoreSource, /taskId:\s*state\.sessionId \|\| state\.taskId/);
});

test("websocket status adopts fresh task id from server", () => {
  assert.match(connectionManagerSource, /messageTaskId/);
  assert.match(connectionManagerSource, /agentStore\.setTaskId\(messageTaskId\)/);
  assert.match(connectionManagerSource, /agentStore\.upsertTaskHistory/);
});

test("task view loads persisted backend history after reload", () => {
  assert.match(taskHookSource, /useTaskHistory/);
  assert.match(taskHookSource, /apiGet<TaskHistoryResponse>\("\/api\/tasks\/"\)/);
  assert.match(taskPageSource, /Task History/);
  assert.match(taskPageSource, /historyQuery\.data\?\.tasks/);
  assert.match(taskPageSource, /JSON\.stringify\(task\.result, null, 2\)/);
});

test("dashboard shows backend task history and evidence after reload", () => {
  assert.match(dashboardPageSource, /useTaskHistory/);
  assert.match(dashboardPageSource, /Recent Demo Runs/);
  assert.match(dashboardPageSource, /historyQuery\.data\?\.tasks/);
  assert.match(dashboardPageSource, /task\.evidence_bundle_ref/);
  assert.match(dashboardPageSource, /Object\.entries\(result\)/);
});

test("task detail route is read-only and loads backend task by id", () => {
  assert.match(taskDetailPageSource, /Read-only proof view/);
  assert.match(taskDetailPageSource, /useParams/);
  assert.match(taskDetailPageSource, /useTaskStatus\(taskId\)/);
  assert.match(taskDetailPageSource, /Structured Result/);
  assert.match(taskDetailPageSource, /Evidence Bundle Reference/);
  assert.doesNotMatch(taskDetailPageSource, /useCreateTask/);
  assert.doesNotMatch(taskDetailPageSource, /useResumeTask/);
  assert.doesNotMatch(taskDetailPageSource, /useHitlRespond/);
  assert.doesNotMatch(taskDetailPageSource, /apiPost/);
});
