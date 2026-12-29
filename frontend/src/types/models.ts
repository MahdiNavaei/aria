/* ========== Task ========== */
export type TaskStatus = "idle" | "running" | "paused" | "completed" | "failed" | "blocked";

export interface PlanStep {
  name: string;
  status: "pending" | "running" | "completed" | "failed";
}

export interface TaskResponse {
  task_id: string;
  session_id: string;
  goal: string;
  domain?: string;
  status: TaskStatus;
}

/* ========== HITL ========== */
export type RiskLevel = "low" | "medium" | "high";

export interface HITLRequest {
  id: string;
  reason: string;
  context: Record<string, unknown>;
  riskLevel: RiskLevel;
  timeout: number;
  validActions: string[];
}

/* ========== Events ========== */
export type EventSource = "brain" | "eye" | "hand" | "user" | "system";

export interface TimelineEvent {
  id: string;
  timestamp: string;
  type: string;
  source: EventSource;
  message: string;
}

/* ========== Jobs ========== */
export interface Job {
  id: string;
  job_id?: string;
  title: string;
  company: string;
  location: string;
  url: string;
  status: string;
  match_score?: number;
  match_label?: string | null;
  match_decision?: string | null;
  recommendation?: string | null;
  top_matches?: string[];
  missing_critical?: string[];
  red_flags?: string[];
  created_at?: string;
  description?: string;
}

/* ========== Artifacts ========== */
export type ArtifactType = "skill" | "policy" | "rule";
export type ArtifactTier = "stable" | "experimental";

export interface Artifact {
  type: ArtifactType;
  name: string;
  confidence: number;
  modelSource?: string;
  tier: ArtifactTier;
  lastValidated?: string;
}

/* ========== Analytics ========== */
export interface DashboardMetrics {
  tasks_today: number;
  tasks_delta: number;
  success_rate: number;
  success_delta: number;
  hitl_rate: number;
  hitl_delta: number;
  jobs_applied: number;
  jobs_delta: number;
}

export interface SystemHealth {
  api: string;
  redis: string;
  kafka: string;
  qdrant: string;
  ollama: string;
  mcp: string;
  llm_brain: string;
  llm_eye: string;
  llm_coder: string;
  ollama_missing_models: string[];
  llm_adaptive_routing: string;
  qlora_background_worker: string;
  qlora_pending_runs: number;
  qlora_running_runs: number;
}

/* ========== Chat ========== */
export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  timestamp: string;
}

/* ========== Connection ========== */
export type ConnectionState = "disconnected" | "connecting" | "connected" | "reconnecting" | "failed";

/* ========== Trust ========== */
export type TrustLevel = "OBSERVE" | "ASSIST" | "ACT" | "DELEGATE";

/* ========== Inspector ========== */
export interface WhyNotExplanation {
  action: string;
  status: string;
  summary: string;
  reasons: { type: string; description: string; constraint?: string }[];
  suggestion?: string;
  trace_id?: string;
}

/* ========== User Profile ========== */
export interface UserProfile {
  user_id: string;
  name: string;
  email?: string;
  skills: string[];
  preferences: Record<string, unknown>;
}
