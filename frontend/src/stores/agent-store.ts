import { create } from "zustand";
import { validateAction } from "@/lib/contract/validator";
import { apiPost } from "@/lib/api/client";
import { sendWsMessage } from "@/lib/websocket/connection-manager";

export type ConnectionState = "disconnected" | "connecting" | "connected" | "reconnecting" | "failed";
export type TaskStatus = "idle" | "running" | "paused" | "completed" | "failed" | "blocked";
type TaskDomain = "job_apply" | "cursor" | "desktop" | "generic";

export interface PlanStep {
  name: string;
  status: "pending" | "running" | "completed" | "failed";
}

export interface HITLRequest {
  id: string;
  reason: string;
  context: Record<string, unknown>;
  taskId?: string;
  riskLevel: "low" | "medium" | "high";
  timeout: number;
  validActions: string[];
  /** What action will happen */
  actionSummary?: string;
  /** Why approval is needed */
  riskDescription?: string;
  /** What happens if approved */
  ifApproved?: string;
  /** What happens if rejected */
  ifRejected?: string;
  /** Overall human-readable explanation */
  userExplanation?: string;
}

function resolveHitlTaskId(request: HITLRequest | undefined): string | undefined {
  if (!request) return undefined;
  const directTaskId = typeof request.taskId === "string" ? request.taskId.trim() : "";
  if (directTaskId) return directTaskId;
  const contextTaskId = request.context && typeof request.context.task_id === "string"
    ? request.context.task_id.trim()
    : "";
  return contextTaskId || undefined;
}

function normalizeHitlAction(value: string): string {
  const normalized = String(value || "").trim().toLowerCase();
  if (normalized === "done") return "approve";
  if (normalized === "skip" || normalized === "abort") return "reject";
  return normalized;
}

export interface TimelineEvent {
  id: string;
  timestamp: string;
  type: string;
  source: "brain" | "eye" | "hand" | "user" | "system";
  message: string;
  traceId?: string;
}

export interface TaskHistoryItem {
  task_id: string;
  session_id?: string;
  goal?: string;
  domain?: string;
  status: TaskStatus | string;
  last_response?: string;
  result?: Record<string, unknown>;
  evidence_bundle_ref?: Record<string, unknown>;
  updated_at?: string;
}

interface AgentState {
  // Connection
  connectionState: ConnectionState;
  latency: number;
  sessionId: string;
  wsResolvedUrl: string;
  wsLastEventId: string;
  wsLastError: string | null;
  wsReconnectAttempts: number;

  // Task
  taskId: string | null;
  taskStatus: TaskStatus;
  taskGoal: string;
  taskLastResponse: string;
  taskHistory: TaskHistoryItem[];

  // Plan
  planSteps: PlanStep[];
  currentStepIndex: number;

  // Vision
  screenshot: string | null;
  currentUrl: string;

  // HITL
  hitlRequests: HITLRequest[];
  activeHitlId: string | null;

  // Activity
  events: TimelineEvent[];

  // Reasoning (ReAct)
  reasoningTrace: string | null;

  // --- Low-level setters (used by WS handlers) ---
  setConnectionState: (s: ConnectionState) => void;
  setSessionId: (id: string) => void;
  setWsResolvedUrl: (url: string) => void;
  setWsLastEventId: (eventId: string) => void;
  setWsLastError: (message: string | null) => void;
  setWsReconnectAttempts: (attempts: number) => void;
  setTaskStatus: (s: TaskStatus) => void;
  setTaskId: (id: string | null) => void;
  setTaskGoal: (g: string) => void;
  setTaskLastResponse: (r: string) => void;
  upsertTaskHistory: (item: TaskHistoryItem) => void;
  setTaskHistory: (items: TaskHistoryItem[]) => void;
  setScreenshot: (s: string | null) => void;
  setCurrentUrl: (u: string) => void;
  addEvent: (e: TimelineEvent) => void;
  addHitlRequest: (r: HITLRequest) => void;
  removeHitlRequest: (id: string) => void;
  clearHitlRequests: () => void;
  setPlanSteps: (steps: PlanStep[]) => void;
  setCurrentStepIndex: (i: number) => void;

  // --- Intent-based actions (validate via UI Contract first) ---
  startTask: (goal: string, domainHint?: TaskDomain | "auto") => { success: boolean; reason?: string };
  pauseTask: () => { success: boolean; reason?: string };
  resumeTask: () => { success: boolean; reason?: string };
  stopTask: () => { success: boolean; reason?: string };
  respondToHitl: (id: string, action: string, reason?: string) => Promise<{ success: boolean; reason?: string }>;
  sendChat: (content: string) => { success: boolean; reason?: string };

  reset: () => void;
}

export const useAgentStore = create<AgentState>((set, get) => {
  const readPreferredMcpServer = (): string | null => {
    if (typeof window === "undefined") return null;
    try {
      const value = window.localStorage.getItem("aria.mcp.preferred_server");
      if (!value) return null;
      const trimmed = value.trim();
      return trimmed.length > 0 ? trimmed : null;
    } catch {
      return null;
    }
  };

  const inferTaskDomain = (goal: string): TaskDomain => {
    const text = goal.toLowerCase();

    const cursorHints = [
      "code", "coding", "repo", "git", "commit", "debug", "terminal", "cursor",
      "کد", "پروژه", "گیت", "کامیت", "دیباگ", "ترمینال",
    ];
    if (cursorHints.some((hint) => text.includes(hint))) {
      return "cursor";
    }

    const desktopHints = [
      "desktop", "windows", "window", "excel", "word", "outlook", "folder", "file", "click",
      "ویندوز", "پنجره", "اکسل", "ورد", "اوتلوک", "فایل", "پوشه", "کلیک",
    ];
    if (desktopHints.some((hint) => text.includes(hint))) {
      return "desktop";
    }

    const jobHints = [
      "job", "apply", "resume", "cv", "cover letter", "linkedin", "indeed",
      "کاریابی", "اپلای", "رزومه", "کاور لتر", "لینکدین",
    ];
    if (jobHints.some((hint) => text.includes(hint))) {
      return "job_apply";
    }

    return "generic";
  };

  const appendSystemEvent = (message: string, type = "ui") => {
    const event: TimelineEvent = {
      id: `${Date.now()}_${Math.random().toString(36).slice(2, 8)}`,
      timestamp: new Date().toISOString(),
      type,
      source: "system",
      message,
    };
    set((s) => ({ events: [...s.events.slice(-499), event] }));
  };

  return {
    // Initial state
    connectionState: "disconnected",
    latency: 0,
    sessionId: "",
    wsResolvedUrl: "",
    wsLastEventId: "",
    wsLastError: null,
    wsReconnectAttempts: 0,
    taskId: null,
    taskStatus: "idle",
    taskGoal: "",
    taskLastResponse: "",
    taskHistory: [],
    planSteps: [],
    currentStepIndex: 0,
    screenshot: null,
    currentUrl: "",
    hitlRequests: [],
    activeHitlId: null,
    events: [],

    reasoningTrace: null,
    // Low-level setters
    setConnectionState: (connectionState) => set({ connectionState }),
    setSessionId: (sessionId) => set({ sessionId }),
    setWsResolvedUrl: (wsResolvedUrl) => set({ wsResolvedUrl }),
    setWsLastEventId: (wsLastEventId) => set({ wsLastEventId }),
    setWsLastError: (wsLastError) => set({ wsLastError }),
    setWsReconnectAttempts: (wsReconnectAttempts) => set({ wsReconnectAttempts }),
    setTaskStatus: (taskStatus) => set({ taskStatus }),
    setTaskId: (taskId) => set({ taskId }),
    setTaskGoal: (taskGoal) => set({ taskGoal }),
    setTaskLastResponse: (taskLastResponse) => set({ taskLastResponse }),
    upsertTaskHistory: (item) =>
      set((s) => {
        const taskId = String(item.task_id || item.session_id || "").trim();
        if (!taskId) return s;
        const normalized = {
          ...item,
          task_id: taskId,
          updated_at: item.updated_at || new Date().toISOString(),
        };
        return {
          taskHistory: [
            normalized,
            ...s.taskHistory.filter((existing) => existing.task_id !== taskId),
          ].slice(0, 50),
        };
      }),
    setTaskHistory: (items) =>
      set({
        taskHistory: items
          .filter((item) => String(item.task_id || item.session_id || "").trim())
          .map((item) => ({ ...item, task_id: String(item.task_id || item.session_id) }))
          .slice(0, 50),
      }),
    setScreenshot: (screenshot) => set({ screenshot }),
    setCurrentUrl: (currentUrl) => set({ currentUrl }),
    addEvent: (e) => set((s) => ({ events: [...s.events.slice(-499), e] })),
    addHitlRequest: (r) =>
      set((s) => {
        const alreadyPresent = s.hitlRequests.some((existing) => existing.id === r.id);
        if (alreadyPresent) {
          if (s.activeHitlId === r.id) {
            return s;
          }
          return { activeHitlId: r.id };
        }
        const incomingTaskId = resolveHitlTaskId(r);
        const nextHitlRequests = [
          r,
          ...s.hitlRequests.filter((existing) => {
            const existingTaskId = resolveHitlTaskId(existing);
            if (!incomingTaskId || !existingTaskId) {
              return true;
            }
            return existingTaskId !== incomingTaskId;
          }),
        ];
        return {
          hitlRequests: nextHitlRequests,
          activeHitlId: r.id,
        };
      }),
    removeHitlRequest: (id) =>
      set((s) => {
        const remaining = s.hitlRequests.filter((h) => h.id !== id);
        if (remaining.length === s.hitlRequests.length) {
          return s;
        }
        return {
          hitlRequests: remaining,
          activeHitlId: remaining.length > 0 ? remaining[0].id : null,
        };
      }),
    clearHitlRequests: () =>
      set((s) => {
        if (s.hitlRequests.length === 0 && s.activeHitlId === null) {
          return s;
        }
        return {
          hitlRequests: [],
          activeHitlId: null,
        };
      }),
    setPlanSteps: (planSteps) => set({ planSteps }),
    setCurrentStepIndex: (currentStepIndex) => set({ currentStepIndex }),

    // Intent-based actions with Contract Validation
    startTask: (goal: string, domainHint: TaskDomain | "auto" = "auto") => {
      const state = get();
      const result = validateAction("start_task", {
        taskStatus: state.taskStatus,
        goal,
      });
      if (!result.allowed) {
        appendSystemEvent(result.reason || "Start task blocked by UI contract", "validation");
        return { success: false, reason: result.reason };
      }

      const inferredDomain = domainHint === "auto" ? inferTaskDomain(goal) : domainHint;
      // Explicit selections are authoritative; only Auto delegates routing.
      const domainForBackend = domainHint === "auto" ? "auto" : domainHint;
      const preferredMcpServer = readPreferredMcpServer();
      const userPreferences: Record<string, unknown> = {
        mcp: {
          auto_connect: true,
          ...(preferredMcpServer ? { preferred_server: preferredMcpServer } : {}),
        },
      };
      const sent = sendWsMessage("command", {
        command: "start",
        goal,
        domain: domainForBackend,
        user_preferences: userPreferences,
      });
      if (sent) {
        set({
          taskGoal: goal,
          taskStatus: "running",
          taskId: null,
          taskLastResponse: "",
        });
        appendSystemEvent(`Task start command sent (domain: ${inferredDomain})`, "command");
      } else {
        appendSystemEvent("Task start failed: WebSocket not connected", "error");
      }
      return { success: sent, reason: sent ? undefined : "WebSocket not connected" };
    },

    pauseTask: () => {
      const state = get();
      const result = validateAction("pause_task", { taskStatus: state.taskStatus });
      if (!result.allowed) {
        appendSystemEvent(result.reason || "Pause blocked by UI contract", "validation");
        return { success: false, reason: result.reason };
      }

      const sent = sendWsMessage("command", { command: "pause" });
      if (sent) {
        set({ taskStatus: "paused" });
        appendSystemEvent("Pause command sent", "command");
      } else {
        appendSystemEvent("Pause failed: WebSocket not connected", "error");
      }
      return { success: sent, reason: sent ? undefined : "WebSocket not connected" };
    },

    resumeTask: () => {
      const state = get();
      const result = validateAction("resume_task", { taskStatus: state.taskStatus });
      if (!result.allowed) {
        appendSystemEvent(result.reason || "Resume blocked by UI contract", "validation");
        return { success: false, reason: result.reason };
      }

      const sent = sendWsMessage("command", { command: "resume" });
      if (sent) {
        set({ taskStatus: "running" });
        appendSystemEvent("Resume command sent", "command");
      } else {
        appendSystemEvent("Resume failed: WebSocket not connected", "error");
      }
      return { success: sent, reason: sent ? undefined : "WebSocket not connected" };
    },

    stopTask: () => {
      const state = get();
      const result = validateAction("stop_task", {
        taskStatus: state.taskStatus,
        confirmed: true,
      });
      if (!result.allowed) {
        appendSystemEvent(result.reason || "Stop blocked by UI contract", "validation");
        return { success: false, reason: result.reason };
      }

      const sent = sendWsMessage("command", { command: "stop" });
      if (sent) {
        set({ taskStatus: "idle" });
        appendSystemEvent("Stop command sent", "command");
      } else {
        appendSystemEvent("Stop failed: WebSocket not connected", "error");
      }
      return { success: sent, reason: sent ? undefined : "WebSocket not connected" };
    },

    respondToHitl: async (id: string, action: string, reason?: string) => {
      const state = get();
      const result = validateAction("hitl_respond", {
        hitlActive: state.hitlRequests.length > 0,
        hitlAction: action,
      });
      if (!result.allowed) {
        appendSystemEvent(result.reason || "HITL response blocked by UI contract", "validation");
        return { success: false, reason: result.reason };
      }

      const request = state.hitlRequests.find((item) => item.id === id);
      const normalizedAction = normalizeHitlAction(action);
      const targetTaskId = resolveHitlTaskId(request) || state.taskId || state.sessionId;
      // Optimistic UI close: request should disappear immediately after action.
      get().removeHitlRequest(id);

      const payload: Record<string, unknown> = {
        request_id: id,
        action: normalizedAction,
      };
      if (reason) {
        payload.reason = reason;
      }

      if (targetTaskId) {
        try {
          const response = await apiPost<{ status?: string; action?: string; reason?: string; expected_request_id?: string }>(
            `/api/tasks/${encodeURIComponent(targetTaskId)}/hitl`,
            payload,
          );
          if (response?.status === "accepted") {
            appendSystemEvent(`HITL response accepted via API: ${normalizedAction}`, "command");
            return { success: true };
          }
          const ignoredReason = String(response?.reason || "ignored");
          const expectedRequestId = String(response?.expected_request_id || "").trim();
          if (ignoredReason === "request_id_mismatch" && expectedRequestId) {
            const retried = await apiPost<{ status?: string; action?: string }>(
              `/api/tasks/${encodeURIComponent(targetTaskId)}/hitl`,
              { ...payload, request_id: expectedRequestId },
            );
            if (retried?.status === "accepted") {
              get().removeHitlRequest(expectedRequestId);
              appendSystemEvent(
                `HITL response auto-corrected to active request and accepted: ${normalizedAction}`,
                "command",
              );
              return { success: true };
            }
          }
          appendSystemEvent(`HITL API response ignored: ${ignoredReason}`, "warning");
          return { success: false, reason: ignoredReason };
        } catch (error) {
          const message = error instanceof Error ? error.message : "unknown error";
          appendSystemEvent(`HITL API submit failed (falling back to websocket): ${message}`, "warning");
        }
      }

      const sent = sendWsMessage("hitl_response", payload);
      if (!sent) {
        // Restore request when no transport is available.
        if (request) {
          get().addHitlRequest(request);
        }
        appendSystemEvent("HITL response failed: transport unavailable", "error");
        return { success: false, reason: "HITL transport unavailable" };
      }
      appendSystemEvent(`HITL response sent via websocket: ${normalizedAction}`, "command");
      return { success: true };
    },

    sendChat: (content: string) => {
      const result = validateAction("send_chat", { message: content });
      if (!result.allowed) {
        appendSystemEvent(result.reason || "Chat blocked by UI contract", "validation");
        return { success: false, reason: result.reason };
      }

      const sent = sendWsMessage("chat", { content });
      if (!sent) {
        appendSystemEvent("Chat failed: WebSocket not connected", "error");
      }
      return { success: sent, reason: sent ? undefined : "WebSocket not connected" };
    },

    reset: () =>
      set({
        taskId: null,
        taskStatus: "idle",
        taskGoal: "",
        taskLastResponse: "",
        taskHistory: [],
        planSteps: [],
        currentStepIndex: 0,
        screenshot: null,
        currentUrl: "",
        hitlRequests: [],
        activeHitlId: null,
        events: [],
        reasoningTrace: null,
        wsLastEventId: "",
        wsLastError: null,
        wsReconnectAttempts: 0,
      }),
  };
});
