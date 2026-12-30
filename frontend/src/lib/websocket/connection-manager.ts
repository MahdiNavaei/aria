import { useAgentStore } from "@/stores/agent-store";
import { useChatStore } from "@/stores/chat-store";
import { buildSessionWebSocketUrl, resolveWebSocketBaseUrl } from "@/lib/websocket/url-resolver";
import { shouldProcessMessageForSession } from "@/lib/websocket/session-filter";
import { getApiToken } from "@/lib/api/client";
import { buildWebSocketAuthProtocols } from "@/lib/websocket/auth-protocol.js";

const HEARTBEAT_INTERVAL = 30000;
const MAX_RECONNECT = 10;
const BASE_RECONNECT_DELAY = 3000;
const MAX_RECONNECT_DELAY = 60000;
const RECONNECT_JITTER_RATIO = 0.2;

let ws: WebSocket | null = null;
let socketGeneration = 0;
let heartbeatTimer: ReturnType<typeof setInterval> | null = null;
let reconnectCount = 0;
let reconnectTimer: ReturnType<typeof setTimeout> | null = null;
let manualDisconnect = false;
let resolvedWsBaseUrl = "";
let hasLoggedResolvedWsUrl = false;

function inferSourceFromEventType(eventType?: string): "brain" | "eye" | "hand" | "user" | "system" {
  const value = (eventType || "").toLowerCase();
  if (value.includes("brain")) return "brain";
  if (value.includes("eye") || value.includes("perception")) return "eye";
  if (value.includes("hand") || value.includes("execution")) return "hand";
  if (value.includes("human") || value.includes("user")) return "user";
  return "system";
}

function summarizeEventPayload(payload: Record<string, unknown>): string {
  const explicit =
    (typeof payload.message === "string" && payload.message) ||
    (typeof payload.reason === "string" && payload.reason) ||
    (typeof payload.error === "string" && payload.error);
  if (explicit) return explicit;

  const keys = Object.keys(payload).slice(0, 3);
  if (keys.length === 0) return "Event received";
  return `Event payload: ${keys.join(", ")}`;
}

function getSessionId(): string {
  if (typeof window === "undefined") return "";
  let sid = sessionStorage.getItem("aria_session_id");
  if (!sid) {
    // Prefer store's sessionId on reconnect to avoid session reset
    const storeSid = useAgentStore.getState().sessionId;
    if (storeSid) {
      sid = storeSid;
      sessionStorage.setItem("aria_session_id", sid);
    } else {
      sid = Math.random().toString(36).substring(2, 10);
      sessionStorage.setItem("aria_session_id", sid);
    }
  }
  return sid;
}

function sendRaw(type: string, data: Record<string, unknown> = {}): boolean {
  if (ws && ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify({ type, data, ...data }));
    return true;
  }
  return false;
}

function isActiveTaskStatus(status: string): boolean {
  return status === "running" || status === "paused" || status === "blocked";
}

function normalizeStatus(raw: string): "idle" | "running" | "paused" | "completed" | "failed" | "blocked" {
  if (raw === "cancelled" || raw === "stopped") return "failed";
  if (raw === "idle" || raw === "running" || raw === "paused" || raw === "completed" || raw === "failed" || raw === "blocked") {
    return raw;
  }
  return "failed";
}

function reduceStatus(
  current: "idle" | "running" | "paused" | "completed" | "failed" | "blocked",
  incomingRaw: string,
  phaseRaw?: string,
  errorCodeRaw?: string,
): "idle" | "running" | "paused" | "completed" | "failed" | "blocked" {
  const incoming = normalizeStatus((incomingRaw || "").toLowerCase());
  const phase = (phaseRaw || "").toLowerCase();
  const errorCode = String(errorCodeRaw || "");

  if ((current === "completed" || current === "failed") && incoming === "running") {
    return current;
  }
  if (incoming === "idle" && isActiveTaskStatus(current)) {
    if (phase === "completed" || phase === "failed" || phase === "cancelled") {
      return phase === "completed" ? "completed" : "failed";
    }
    return errorCode ? "failed" : "blocked";
  }
  return incoming;
}

export function connectWebSocket() {
  const store = useAgentStore.getState();
  if (ws && (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING)) return;

  const apiToken = getApiToken();
  if (!apiToken) {
    store.setConnectionState("disconnected");
    store.setWsLastError("Sign in to connect to ARIA");
    return;
  }

  manualDisconnect = false;
  store.setConnectionState("connecting");
  store.setWsLastError(null);
  const sessionId = getSessionId();
  let url: string;
  try {
    resolvedWsBaseUrl = resolveWebSocketBaseUrl({
      env: process.env as Record<string, string | undefined>,
      location: typeof window !== "undefined" ? window.location : undefined,
    });
    url = buildSessionWebSocketUrl({ baseUrl: resolvedWsBaseUrl, sessionId });
    store.setWsResolvedUrl(resolvedWsBaseUrl);
  } catch (error) {
    store.setConnectionState("failed");
    store.setWsLastError(error instanceof Error ? error.message : "Invalid websocket endpoint");
    return;
  }
  if (!hasLoggedResolvedWsUrl) {
    hasLoggedResolvedWsUrl = true;
    console.info(`[ARIA][ws] resolved url: ${resolvedWsBaseUrl}`);
  }

  const generation = socketGeneration;
  let socket: WebSocket;
  try {
    socket = new WebSocket(url, buildWebSocketAuthProtocols(apiToken));
    ws = socket;
  } catch (error) {
    store.setConnectionState("failed");
    store.setWsLastError(error instanceof Error ? error.message : "Failed to construct websocket");
    return;
  }

  socket.onopen = () => {
    if (generation !== socketGeneration || ws !== socket) {
      socket.close();
      return;
    }
    reconnectCount = 0;
    store.setWsReconnectAttempts(0);
    store.setWsLastError(null);
    store.setConnectionState("connected");
    socket.send(JSON.stringify({ type: "subscribe", topics: ["*"] }));
    startHeartbeat();
  };

  socket.onmessage = (event) => {
    if (generation !== socketGeneration || ws !== socket) return;
    try {
      const msg = JSON.parse(event.data);
      const eventMarker = extractEventMarker(msg);
      if (eventMarker) {
        useAgentStore.getState().setWsLastEventId(eventMarker);
      }
      handleMessage(msg);
    } catch {
      // ignore invalid JSON
    }
  };

  socket.onclose = () => {
    if (generation !== socketGeneration || ws !== socket) return;
    stopHeartbeat();
    const agentStore = useAgentStore.getState();
    if (isActiveTaskStatus(agentStore.taskStatus)) {
      const lastEvent = agentStore.wsLastEventId ? ` Last event: ${agentStore.wsLastEventId}.` : "";
      agentStore.addEvent({
        id: `${Date.now()}_${Math.random().toString(36).slice(2, 8)}`,
        timestamp: new Date().toISOString(),
        type: "connection_lost",
        source: "system",
        message: `WebSocket disconnected during active run; waiting for reconnection.${lastEvent}`,
      });
      agentStore.setTaskStatus("blocked");
    }
    ws = null;
    store.setConnectionState("disconnected");
    if (!manualDisconnect) {
      attemptReconnect();
    }
  };

  socket.onerror = () => {
    if (generation !== socketGeneration || ws !== socket) return;
    store.setConnectionState("failed");
    store.setWsLastError("WebSocket transport error");
  };
}

function extractEventMarker(msg: { type?: unknown; event_id?: unknown; data?: unknown; timestamp?: unknown; event_type?: unknown }): string {
  const topEventId = typeof msg.event_id === "string" ? msg.event_id : "";
  if (topEventId) return topEventId;
  const data = msg.data && typeof msg.data === "object" ? msg.data as Record<string, unknown> : undefined;
  if (data) {
    const dataEventId = typeof data.event_id === "string" ? data.event_id : "";
    if (dataEventId) return dataEventId;
    const stepId = typeof data.step_id === "string" ? data.step_id : "";
    if (stepId) return stepId;
  }
  const msgType = typeof msg.type === "string" ? msg.type : "event";
  const eventType = typeof msg.event_type === "string" ? msg.event_type : msgType;
  const timestamp = typeof msg.timestamp === "string" ? msg.timestamp : "";
  if (timestamp) return `${eventType}@${timestamp}`;
  return "";
}

function handleMessage(msg: { type: string; data?: Record<string, unknown>; [k: string]: unknown }) {
  const agentStore = useAgentStore.getState();
  const chatStore = useChatStore.getState();
  const currentSessionId = agentStore.sessionId || getSessionId();
  if (!shouldProcessMessageForSession({ msg, currentSessionId, activeTaskId: agentStore.taskId })) {
    return;
  }
  const systemEvent = (message: string, type = "ws") => {
    agentStore.addEvent({
      id: `${Date.now()}_${Math.random().toString(36).slice(2, 8)}`,
      timestamp: new Date().toISOString(),
      type,
      source: "system",
      message,
    });
  };
  const upsertHitlRequest = (data: Record<string, unknown>) => {
    const requestId = (data.request_id as string) || String(Date.now());
    const alreadyExists = agentStore.hitlRequests.some((item) => item.id === requestId);
    if (alreadyExists) {
      return;
    }
    const timeoutRaw = data.timeout;
    const parsedTimeout =
      typeof timeoutRaw === "number"
        ? timeoutRaw
        : typeof timeoutRaw === "string"
          ? Number(timeoutRaw)
          : NaN;
    const boundedTimeout = Number.isFinite(parsedTimeout) ? Math.min(Math.max(parsedTimeout, 1), 60) : 60;
    agentStore.addHitlRequest({
      id: requestId,
      reason: (data.reason as string) || "unknown",
      context: (data.context as Record<string, unknown>) || {},
      taskId: (data.task_id as string) || undefined,
      riskLevel: (data.risk_level as "low" | "medium" | "high") || "medium",
      timeout: boundedTimeout,
      validActions: (data.valid_actions as string[]) || ["approve", "reject", "retry"],
      userExplanation: (data.user_explanation as string) || undefined,
      actionSummary: (data.action_summary as string) || undefined,
      riskDescription: (data.risk_description as string) || undefined,
      ifApproved: (data.if_approved as string) || undefined,
      ifRejected: (data.if_rejected as string) || undefined,
    });
  };

  switch (msg.type) {
    case "connected":
      if (typeof msg.session_id === "string") {
        agentStore.setSessionId(msg.session_id);
      }
      if (typeof msg.ws_heartbeat_seconds === "number") {
        systemEvent(`WebSocket ready (heartbeat ${msg.ws_heartbeat_seconds}s).`, "ws");
      }
      break;
    case "ready":
      systemEvent("WebSocket ready.", "ws");
      break;
    case "screenshot":
      if (typeof msg.data === "string") {
        agentStore.setScreenshot(msg.data);
      } else if (msg.data && typeof msg.data === "object" && typeof msg.data.image === "string") {
        agentStore.setScreenshot(msg.data.image);
      } else if (typeof msg.image === "string") {
        agentStore.setScreenshot(msg.image);
      } else {
        agentStore.setScreenshot(null);
      }
      break;
    case "status":
      if (msg.data?.status) {
        const messageTaskId =
          (typeof msg.data.task_id === "string" && msg.data.task_id) ||
          (typeof msg.data.run_id === "string" && msg.data.run_id) ||
          (typeof msg.session_id === "string" && msg.session_id) ||
          "";
        if (messageTaskId && messageTaskId !== currentSessionId) {
          agentStore.setTaskId(messageTaskId);
        }
        const current = agentStore.taskStatus;
        const next = reduceStatus(
          current,
          String(msg.data.status),
          typeof msg.data.phase === "string" ? msg.data.phase : undefined,
          typeof msg.data.error_code === "string" ? msg.data.error_code : undefined,
        );
        if (current !== next) {
          agentStore.setTaskStatus(next);
        }
        if (typeof msg.data.last_response === "string" && msg.data.last_response) {
          agentStore.setTaskLastResponse(msg.data.last_response);
        }
        if (messageTaskId && messageTaskId !== currentSessionId) {
          agentStore.upsertTaskHistory({
            task_id: messageTaskId,
            session_id: messageTaskId,
            goal: typeof msg.data.goal === "string" ? msg.data.goal : agentStore.taskGoal,
            domain: typeof msg.data.domain === "string" ? msg.data.domain : undefined,
            status: next,
            last_response: typeof msg.data.last_response === "string" ? msg.data.last_response : agentStore.taskLastResponse,
            result: msg.data.result && typeof msg.data.result === "object"
              ? (msg.data.result as Record<string, unknown>)
              : undefined,
            evidence_bundle_ref: msg.data.evidence_bundle_ref && typeof msg.data.evidence_bundle_ref === "object"
              ? (msg.data.evidence_bundle_ref as Record<string, unknown>)
              : undefined,
          });
        }
        if (current !== "failed" && next === "failed" && msg.data.error_code) {
          systemEvent(`Run failed: ${String(msg.data.error_code)}`, "error");
        }
      }
      break;
    case "step":
    case "plan":
      if (msg.data?.steps) {
        agentStore.setPlanSteps(msg.data.steps as { name: string; status: "pending" | "running" | "completed" | "failed" }[]);
      } else if (msg.data && typeof msg.data === "object") {
        const stepId = typeof msg.data.step_id === "string" ? msg.data.step_id : "step";
        const success = msg.data.success === true;
        const message = success ? `${stepId} completed` : `${stepId} update`;
        systemEvent(message, "step");
      }
      break;
    case "hitl_request":
      if (msg.data) {
        upsertHitlRequest(msg.data);
      }
      break;
    case "hitl.pending_created":
      if (msg.data) {
        upsertHitlRequest(msg.data);
      }
      break;
    case "event":
      if (msg.data && typeof msg.data === "object") {
        const eventType = (msg.event_type as string) || (msg.data.type as string) || "event";
        const source =
          (msg.data.source as "brain" | "eye" | "hand" | "user" | "system") ||
          inferSourceFromEventType(eventType);
        const message =
          (msg.data.message as string) ||
          summarizeEventPayload(msg.data as Record<string, unknown>);
        agentStore.addEvent({
          id: String(Date.now()),
          timestamp: new Date().toISOString(),
          type: eventType,
          source,
          message,
        });
      }
      break;
    case "chat":
      if (msg.data?.content) {
        chatStore.addMessage({
          id: String(Date.now()),
          role: (msg.data.role as "assistant") || "assistant",
          content: msg.data.content as string,
          timestamp: new Date().toISOString(),
        });
        chatStore.setProcessing(false);
      }
      break;
    case "ack": {
      const command = (msg.command as string) || (msg.action as string) || "command";
      systemEvent(`Server acknowledged: ${command}`, "ack");
      break;
    }
    case "error": {
      const detail = (msg.detail as string) || (msg.message as string) || "Unknown websocket error";
      const command = (msg.command as string) || "";
      systemEvent(command ? `${command}: ${detail}` : detail, "error");
      if (command === "start") {
        agentStore.setTaskStatus("failed");
      }
      break;
    }
    case "pong":
      // heartbeat response
      break;
    case "ping":
      sendRaw("pong", {});
      break;
    default:
      break;
  }
}

function startHeartbeat() {
  stopHeartbeat();
  heartbeatTimer = setInterval(() => {
    sendRaw("ping", {});
  }, HEARTBEAT_INTERVAL);
}

function stopHeartbeat() {
  if (heartbeatTimer) {
    clearInterval(heartbeatTimer);
    heartbeatTimer = null;
  }
}

function attemptReconnect() {
  if (reconnectCount >= MAX_RECONNECT) {
    const store = useAgentStore.getState();
    store.setConnectionState("failed");
    store.setWsLastError("WebSocket reconnect attempts exhausted");
    return;
  }
  reconnectCount++;
  const delay = Math.min(BASE_RECONNECT_DELAY * Math.pow(2, reconnectCount - 1), MAX_RECONNECT_DELAY);
  const jitter = Math.floor(delay * RECONNECT_JITTER_RATIO * Math.random());
  const nextDelay = Math.min(delay + jitter, MAX_RECONNECT_DELAY);
  const store = useAgentStore.getState();
  store.setConnectionState("reconnecting");
  store.setWsReconnectAttempts(reconnectCount);
  if (reconnectTimer) clearTimeout(reconnectTimer);
  reconnectTimer = setTimeout(() => connectWebSocket(), nextDelay);
}

export function retryWebSocketNow() {
  if (reconnectTimer) clearTimeout(reconnectTimer);
  reconnectCount = 0;
  useAgentStore.getState().setWsReconnectAttempts(0);
  connectWebSocket();
}

export function disconnectWebSocket() {
  socketGeneration += 1;
  if (reconnectTimer) clearTimeout(reconnectTimer);
  reconnectTimer = null;
  stopHeartbeat();
  manualDisconnect = true;
  reconnectCount = MAX_RECONNECT; // prevent reconnect
  useAgentStore.getState().setWsReconnectAttempts(0);
  const socket = ws;
  ws = null;
  if (socket) socket.close();
  useAgentStore.getState().setConnectionState("disconnected");
}

export function resetWebSocketIdentity() {
  disconnectWebSocket();
  if (typeof window !== "undefined") {
    window.sessionStorage.removeItem("aria_session_id");
  }
  useAgentStore.getState().setSessionId("");
}

export function sendWsMessage(type: string, data: Record<string, unknown> = {}) {
  return sendRaw(type, data);
}
