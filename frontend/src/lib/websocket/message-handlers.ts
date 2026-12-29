import { useAgentStore } from "@/stores/agent-store";
import { useChatStore } from "@/stores/chat-store";
import type { TaskStatus } from "@/stores/agent-store";

export interface WSIncomingMessage {
  type: string;
  data?: Record<string, unknown>;
  [key: string]: unknown;
}

/**
 * Route an incoming WebSocket message to the appropriate Zustand store update.
 * Called from connection-manager.ts on each message.
 */
export function handleIncomingMessage(msg: WSIncomingMessage): void {
  const agent = useAgentStore.getState();
  const chat = useChatStore.getState();

  switch (msg.type) {
    case "connected":
      agent.setConnectionState("connected");
      break;

    case "screenshot":
      agent.setScreenshot((msg.data?.image as string) || null);
      break;

    case "status":
      if (msg.data?.status) {
        agent.setTaskStatus(msg.data.status as TaskStatus);
      }
      break;

    case "step":
    case "plan":
      if (msg.data?.steps) {
        agent.setPlanSteps(
          msg.data.steps as { name: string; status: "pending" | "running" | "completed" | "failed" }[]
        );
      }
      break;

    case "hitl_request":
    case "hitl.pending_created":
      if (msg.data) {
        agent.addHitlRequest({
          id: (msg.data.request_id as string) || String(Date.now()),
          reason: (msg.data.reason as string) || "unknown",
          context: (msg.data.context as Record<string, unknown>) || {},
          riskLevel: (msg.data.risk_level as "low" | "medium" | "high") || "medium",
          timeout: (msg.data.timeout as number) || 300,
          validActions: (msg.data.valid_actions as string[]) || ["done", "skip", "abort", "retry"],
          actionSummary: msg.data.action_summary as string | undefined,
          riskDescription: msg.data.risk_description as string | undefined,
          ifApproved: msg.data.if_approved as string | undefined,
          ifRejected: msg.data.if_rejected as string | undefined,
          userExplanation: msg.data.user_explanation as string | undefined,
        });
      }
      break;

    case "observation":
      if (msg.data?.url) {
        agent.setCurrentUrl(msg.data.url as string);
      }
      break;

    case "why_not":
      // Why NOT? explanations - add as special event for Activity Log
      if (msg.data) {
        agent.addEvent({
          id: String(Date.now()) + Math.random().toString(36).slice(2, 6),
          timestamp: new Date().toISOString(),
          type: "why_not",
          source: "system",
          message: `[Why NOT?] ${(msg.data.action as string) || "unknown"}: ${(msg.data.summary as string) || ""}`,
        });
      }
      break;

    case "event":
      if (msg.data) {
        // Capture reasoning trace from ReAct Reasoner events
        if ((msg.data.type as string) === "reasoning" && msg.data.reasoning) {
          (agent as unknown as Record<string, unknown>).reasoningTrace = msg.data.reasoning as string;
        }
        agent.addEvent({
          id: String(Date.now()) + Math.random().toString(36).slice(2, 6),
          timestamp: new Date().toISOString(),
          type: (msg.data.type as string) || "unknown",
          source: (msg.data.source as "brain" | "eye" | "hand" | "user" | "system") || "system",
          message: (msg.data.message as string) || "",
        });
      }
      break;

    case "chat":
      if (msg.data?.content) {
        chat.addMessage({
          id: String(Date.now()),
          role: (msg.data.role as "assistant") || "assistant",
          content: msg.data.content as string,
          timestamp: new Date().toISOString(),
        });
        chat.setProcessing(false);
      }
      break;

    case "error":
      agent.addEvent({
        id: String(Date.now()),
        timestamp: new Date().toISOString(),
        type: "error",
        source: "system",
        message: (msg.data?.message as string) || "Unknown error",
      });
      break;

    case "pong":
    case "subscribed":
    case "ack":
      // Silently handled
      break;

    default:
      // Unknown message type - log for debugging
      if (typeof console !== "undefined") {
        console.debug("[WS] Unhandled message type:", msg.type);
      }
      break;
  }
}
