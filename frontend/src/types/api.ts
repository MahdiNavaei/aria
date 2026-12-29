/* API Response Types */

export interface HealthResponse {
  status: string;
  version?: string;
}

export interface ReadyResponse {
  status: string;
  redis?: string;
  kafka?: string;
  qdrant?: string;
  ollama?: string;
}

export interface TaskCreateRequest {
  goal: string;
  domain?: string;
  auto_execute?: boolean;
  user_id?: string;
}

export interface HITLResponseRequest {
  action: "done" | "skip" | "abort" | "retry";
  reason?: string;
  data?: Record<string, unknown>;
}

export interface JobExtractRequest {
  url: string;
}

export interface JobApplyRequest {
  job_id: string;
  user_id: string;
  auto_fill?: boolean;
  session_id?: string;
}

export interface AnalyticsData {
  skills_learned: number;
  policies_active: number;
  applications: number;
  success_rate: number;
  applications_chart?: { date: string; tasks: number; applications: number }[];
  learning_chart?: { date: string; skills: number; policies: number }[];
}

export interface LearningProgress {
  skills: { name: string; confidence: number; last_used: string }[];
  policies: { name: string; priority: number; conditions: string }[];
  uirefs: number;
}

export interface ReplayRequest {
  trace_id: string;
  mode?: "exact" | "counterfactual";
  stop_on_divergence?: boolean;
  counterfactuals?: Record<string, unknown>;
}

export interface ReplayResult {
  trace_id: string;
  status: string;
  steps_replayed: number;
  diverged: boolean;
  divergence_point?: number;
}

export interface TeacherFeedback {
  trace_id: string;
  issues: { type: string; severity: string; description: string; suggestion: string }[];
  overall_score: number;
  promotion_eligible: boolean;
}

export interface LatencyBudget {
  trace_id: string;
  total_budget_ms: number;
  elapsed_ms: number;
  remaining_ms: number;
  components: Record<string, { budget_ms: number; elapsed_ms: number }>;
}
