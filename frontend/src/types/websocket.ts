/* WebSocket Message Types */

/* Server -> Client */
export type WSServerMessageType =
  | "connected"
  | "ready"
  | "screenshot"
  | "execution"
  | "observation"
  | "plan"
  | "step"
  | "hitl_request"
  | "status"
  | "chat"
  | "error"
  | "why_not"
  | "heartbeat"
  | "pong"
  | "subscribed"
  | "ack";

/* Client -> Server */
export type WSClientMessageType =
  | "subscribe"
  | "ping"
  | "command"
  | "hitl_response"
  | "chat"
  | "human_action";

export interface WSMessage {
  type: string;
  data?: Record<string, unknown>;
  timestamp?: string;
}

export interface WSCommandMessage {
  type: "command";
  command: "start" | "pause" | "resume" | "stop";
  payload?: {
    goal?: string;
  };
}

export interface WSHITLResponseMessage {
  type: "hitl_response";
  action: "done" | "skip" | "abort" | "retry";
  reason?: string;
}

export interface WSChatMessage {
  type: "chat" | "human_action";
  action?: "chat";
  content: string;
}

export interface WSSubscribeMessage {
  type: "subscribe";
  topics: string[];
}
