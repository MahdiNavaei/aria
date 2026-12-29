import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiGet, apiPost, apiPatch } from "@/lib/api/client";

// Types
interface ApplicationOutcome {
  outcome_id: string;
  application_id: string;
  job_url: string | null;
  company_name: string | null;
  job_title: string | null;
  platform: string | null;
  status: string;
  matching_data: { score_at_apply: number; label_at_apply: string } | null;
  timeline: { applied_at: string; first_response_at: string | null; interview_at: string | null; offer_at: string | null } | null;
  feedback: { user_notes: string | null; rejection_reason: string | null } | null;
  created_at: string;
  updated_at: string;
}

interface OutcomeStats {
  total: number;
  by_status: Record<string, number>;
  success_count: number;
  pending_count: number;
  success_rate: number;
}

interface FunnelData {
  total: number;
  response_rate: number;
  interview_rate: number;
  offer_rate: number;
  acceptance_rate: number;
}

interface InsightData {
  insight_id: string;
  title: string;
  description: string;
  severity: string;
  suggested_action: string;
  category: string;
}

// Hooks
export function useOutcomes(status?: string) {
  const params = new URLSearchParams();
  if (status && status !== "all") params.set("status", status);
  return useQuery({
    queryKey: ["outcomes", status],
    queryFn: () => apiGet<{ total: number; outcomes: ApplicationOutcome[] }>(`/api/outcomes?${params}`),
  });
}

export function useOutcomeStats() {
  return useQuery({
    queryKey: ["outcomes", "stats"],
    queryFn: () => apiGet<OutcomeStats>("/api/outcomes/stats"),
    refetchInterval: 60000,
  });
}

export function useOutcomeFunnel() {
  return useQuery({
    queryKey: ["outcomes", "funnel"],
    queryFn: () => apiGet<FunnelData>("/api/outcomes/funnel"),
    refetchInterval: 60000,
  });
}

export function useCreateOutcome() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: { application_id: string; job_url?: string; company_name?: string; job_title?: string; platform?: string }) =>
      apiPost("/api/outcomes", data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["outcomes"] }),
  });
}

export function useUpdateOutcomeStatus() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: { outcome_id: string; status: string; notes?: string }) =>
      apiPatch(`/api/outcomes/${data.outcome_id}/status`, { status: data.status, notes: data.notes }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["outcomes"] }),
  });
}

export function useBIDashboard() {
  return useQuery({
    queryKey: ["analytics", "dashboard"],
    queryFn: () => apiGet<Record<string, unknown>>("/api/analytics/dashboard"),
    refetchInterval: 300000,
  });
}

export function useInsights() {
  return useQuery({
    queryKey: ["analytics", "insights"],
    queryFn: () => apiGet<InsightData[]>("/api/analytics/insights"),
    refetchInterval: 300000,
  });
}
