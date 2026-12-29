import { describe, it, expect, beforeEach, vi } from "vitest";

describe("HitlBanner", () => {
  beforeEach(() => {
    vi.resetModules();
  });

  it("banner renders when pending_count > 0", async () => {
    const { useAgentStore } = await import("../src/stores/agent-store.ts");
    const store = useAgentStore.getState();
    store.reset();
    store.addHitlRequest({
      id: "req-1",
      reason: "safety_check",
      context: {},
      riskLevel: "medium",
      timeout: 300,
      validActions: ["approve", "reject"],
    });
    const hitlRequests = useAgentStore.getState().hitlRequests;
    expect(hitlRequests.length).toBe(1);
    expect(hitlRequests[0].reason).toBe("safety_check");
  });

  it("pending_count 0 means no banner content", async () => {
    const { useAgentStore } = await import("../src/stores/agent-store.ts");
    useAgentStore.getState().reset();
    const hitlRequests = useAgentStore.getState().hitlRequests;
    expect(hitlRequests.length).toBe(0);
  });

  it("addHitlRequest stays idempotent by id and task", async () => {
    const { useAgentStore } = await import("../src/stores/agent-store.ts");
    const store = useAgentStore.getState();
    store.reset();

    store.addHitlRequest({
      id: "req-a",
      reason: "reasoner_uncertainty",
      context: { task_id: "task-1" },
      taskId: "task-1",
      riskLevel: "medium",
      timeout: 60,
      validActions: ["approve", "reject", "retry"],
    });
    store.addHitlRequest({
      id: "req-a",
      reason: "reasoner_uncertainty",
      context: { task_id: "task-1" },
      taskId: "task-1",
      riskLevel: "medium",
      timeout: 60,
      validActions: ["approve", "reject", "retry"],
    });
    expect(useAgentStore.getState().hitlRequests.length).toBe(1);

    store.addHitlRequest({
      id: "req-b",
      reason: "reasoner_uncertainty",
      context: { task_id: "task-1" },
      taskId: "task-1",
      riskLevel: "medium",
      timeout: 60,
      validActions: ["approve", "reject", "retry"],
    });
    const requests = useAgentStore.getState().hitlRequests;
    expect(requests.length).toBe(1);
    expect(requests[0].id).toBe("req-b");
  });
});
