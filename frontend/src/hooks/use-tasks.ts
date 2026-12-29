import { useQuery, useMutation } from "@tanstack/react-query";
import { apiGet, apiPost } from "@/lib/api/client";

interface TaskResponse {
  task_id: string;
  session_id: string;
  goal: string;
  domain?: string;
  status: string;
  last_response?: string;
  result?: Record<string, unknown>;
  evidence_bundle_ref?: Record<string, unknown>;
  updated_at?: string;
}

interface TaskHistoryResponse {
  tasks: TaskResponse[];
}

export function useCreateTask() {
  return useMutation({
    mutationFn: (data: { goal: string; domain?: string }) =>
      apiPost<TaskResponse>("/api/tasks/", data),
  });
}

export function useTaskStatus(taskId: string | null) {
  return useQuery({
    queryKey: ["tasks", taskId],
    queryFn: () => apiGet<TaskResponse>(`/api/tasks/${taskId}`),
    enabled: !!taskId,
    refetchInterval: 3000,
  });
}

export function useTaskHistory() {
  return useQuery({
    queryKey: ["tasks", "history"],
    queryFn: () => apiGet<TaskHistoryResponse>("/api/tasks/"),
    refetchInterval: 5000,
  });
}

export function usePauseTask() {
  return useMutation({
    mutationFn: (taskId: string) => apiPost(`/api/tasks/${taskId}/pause`),
  });
}

export function useResumeTask() {
  return useMutation({
    mutationFn: (taskId: string) => apiPost(`/api/tasks/${taskId}/resume`),
  });
}

export function useStopTask() {
  return useMutation({
    mutationFn: (taskId: string) => apiPost(`/api/tasks/${taskId}/stop`),
  });
}

export function useHitlRespond() {
  return useMutation({
    mutationFn: (data: { taskId: string; action: string; reason?: string }) =>
      apiPost(`/api/tasks/${data.taskId}/hitl`, {
        action: data.action,
        reason: data.reason,
      }),
  });
}
