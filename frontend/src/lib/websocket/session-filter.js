function asString(value) {
  return typeof value === "string" ? value.trim() : "";
}

export function extractMessageSessionId(msg) {
  if (!msg || typeof msg !== "object") return "";
  const topLevel = asString(msg.session_id);
  if (topLevel) return topLevel;
  const data = msg.data && typeof msg.data === "object" ? msg.data : null;
  if (!data) return "";
  const nestedSession = asString(data.session_id);
  if (nestedSession) return nestedSession;
  const nestedTask = asString(data.task_id);
  if (nestedTask) return nestedTask;
  return "";
}

export function shouldProcessMessageForSession(params) {
  const {
    msg,
    currentSessionId,
    activeTaskId,
    passthroughTypes = new Set(["connected", "ready", "ack", "pong", "ping"]),
  } = params || {};
  const msgType = asString(msg?.type).toLowerCase();
  if (passthroughTypes.has(msgType)) return true;
  const targetSession = extractMessageSessionId(msg);
  const data = msg?.data && typeof msg.data === "object" ? msg.data : null;
  const routedConnection = asString(data?.connection_session_id);
  if (!targetSession) return true;
  const current = asString(currentSessionId);
  if (current && routedConnection === current) return true;
  const task = asString(activeTaskId);
  if (task && targetSession === task) return true;
  if (!current) return true;
  return targetSession === current;
}
