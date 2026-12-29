export type UIActionType =
  | "start_task"
  | "pause_task"
  | "resume_task"
  | "stop_task"
  | "hitl_respond"
  | "send_chat"
  | "change_settings"
  | "view_screenshot"
  | "view_activity_log"
  | "view_plan_steps"
  | "view_status";

export interface ValidationResult {
  allowed: boolean;
  action: UIActionType;
  reason?: string;
}

interface ContractContext {
  taskStatus?: string;
  hitlActive?: boolean;
  hitlAction?: string;
  goal?: string;
  message?: string;
  confirmed?: boolean;
}

const OBSERVATION_ACTIONS: UIActionType[] = [
  "view_screenshot",
  "view_activity_log",
  "view_plan_steps",
  "view_status",
];

// Rate limiting state
const actionTimestamps: Record<string, number[]> = {};
const RATE_LIMITS: Partial<Record<UIActionType, { max: number; windowSec: number }>> = {
  send_chat: { max: 10, windowSec: 60 },
  start_task: { max: 5, windowSec: 60 },
};

function checkRateLimit(action: UIActionType): ValidationResult | null {
  const limit = RATE_LIMITS[action];
  if (!limit) return null;

  const now = Date.now();
  const key = action;
  if (!actionTimestamps[key]) actionTimestamps[key] = [];

  const windowStart = now - limit.windowSec * 1000;
  actionTimestamps[key] = actionTimestamps[key].filter((t) => t > windowStart);

  if (actionTimestamps[key].length >= limit.max) {
    return { allowed: false, action, reason: `Rate limit: max ${limit.max} per ${limit.windowSec}s` };
  }

  actionTimestamps[key].push(now);
  return null;
}

export function validateAction(action: UIActionType, context: ContractContext): ValidationResult {
  // Observation actions always allowed
  if (OBSERVATION_ACTIONS.includes(action)) {
    return { allowed: true, action };
  }

  // Rate limit check
  const rateLimitResult = checkRateLimit(action);
  if (rateLimitResult) return rateLimitResult;

  // Precondition checks
  const status = context.taskStatus || "idle";

  switch (action) {
    case "start_task":
      if (!context.goal || context.goal.trim().length < 5) {
        return { allowed: false, action, reason: "Goal must be at least 5 characters" };
      }
      if (status !== "idle" && status !== "completed" && status !== "failed") {
        return { allowed: false, action, reason: "Cannot start: task already active" };
      }
      break;

    case "pause_task":
      if (status !== "running") {
        return { allowed: false, action, reason: "Cannot pause: task is not running" };
      }
      break;

    case "resume_task":
      if (status !== "paused") {
        return { allowed: false, action, reason: "Cannot resume: task is not paused" };
      }
      break;

    case "stop_task":
      if (status !== "running" && status !== "paused") {
        return { allowed: false, action, reason: "Cannot stop: no active task" };
      }
      if (!context.confirmed) {
        return { allowed: false, action, reason: "Stop requires confirmation" };
      }
      break;

    case "hitl_respond":
      if (!context.hitlActive) {
        return { allowed: false, action, reason: "No active HITL request" };
      }
      // Backend expects: approve, reject, retry, cancel (also done/skip/abort for legacy)
      const validHitlActions = ["approve", "reject", "retry", "cancel", "done", "skip", "abort"];
      if (!context.hitlAction || !validHitlActions.includes(context.hitlAction)) {
        return { allowed: false, action, reason: "Invalid HITL action" };
      }
      break;

    case "send_chat":
      if (context.message && context.message.length > 2000) {
        return { allowed: false, action, reason: "Message exceeds 2000 character limit" };
      }
      break;
  }

  return { allowed: true, action };
}
