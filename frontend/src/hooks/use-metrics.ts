import { useQuery } from "@tanstack/react-query";
import { apiGet } from "@/lib/api/client";
import { useLocalAuth } from "@/components/auth/api-auth-gate";

interface DashboardMetrics {
  tasks_today: number;
  tasks_delta: number;
  success_rate: number;
  success_delta: number;
  hitl_rate: number;
  hitl_delta: number;
  jobs_applied: number;
  jobs_delta: number;
}

interface SystemHealth {
  api: string;
  redis: string;
  kafka: string;
  qdrant: string;
  ollama: string;
  mcp: string;
  mcp_details?: {
    status: string;
    last_check_timestamp: string;
    last_error_code: string | null;
    last_error_message: string | null;
    endpoint: string;
    resolved_endpoint?: string;
    configured_endpoint?: string;
    transport?: string;
    retry_hint: string;
    start_command_hint: string;
    last_mcp_tool_failure?: {
      tool_name: string;
      error_code: string;
      timestamp: string;
      hint?: string;
    } | null;
  };
  llm_brain: string;
  llm_eye: string;
  llm_coder: string;
  ollama_missing_models: string[];
  llm_adaptive_routing: string;
  qlora_background_worker: string;
  qlora_pending_runs: number;
  qlora_running_runs: number;
}

interface RecentTask {
  id: string;
  goal: string;
  status: string;
  started_at: string;
  duration_minutes: number;
}

export function useDashboardMetrics() {
  const isAdmin = useLocalAuth()?.isAdmin === true;
  return useQuery({
    enabled: isAdmin,
    queryKey: ["metrics"],
    queryFn: () => apiGet<DashboardMetrics>("/api/metrics/"),
    refetchInterval: 10000,
  });
}

export function useSystemHealth() {
  const isAdmin = useLocalAuth()?.isAdmin === true;
  return useQuery({
    enabled: isAdmin,
    queryKey: ["metrics", "health"],
    queryFn: () => apiGet<SystemHealth>("/api/metrics/health"),
    refetchInterval: 15000,
  });
}

export function useRecentTasks(limit = 10) {
  const isAdmin = useLocalAuth()?.isAdmin === true;
  return useQuery({
    enabled: isAdmin,
    queryKey: ["metrics", "recent-tasks", limit],
    queryFn: () => apiGet<RecentTask[]>(`/api/metrics/recent-tasks?limit=${limit}`),
    refetchInterval: 10000,
  });
}
