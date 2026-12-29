import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { apiGet, apiPost } from "@/lib/api/client";

export interface Job {
  id: string;
  job_id: string;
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

interface JobsResponse {
  jobs: JobApiRecord[];
}

interface JobApiRecord {
  id?: string;
  job_id?: string;
  title?: string;
  company?: string;
  location?: string | null;
  url?: string;
  status?: string;
  match_score?: number | null;
  match_label?: string | null;
  match_decision?: string | null;
  recommendation?: string | null;
  top_matches?: string[] | null;
  missing_critical?: string[] | null;
  red_flags?: string[] | null;
  created_at?: string | null;
  description?: string | null;
}

function normalizeJob(record: JobApiRecord): Job {
  const jobId = record.job_id ?? record.id ?? "";
  return {
    id: record.id ?? jobId,
    job_id: jobId,
    title: record.title ?? "Unknown",
    company: record.company ?? "Unknown",
    location: record.location ?? "Unknown",
    url: record.url ?? "",
    status: record.status ?? "new",
    match_score: record.match_score ?? undefined,
    match_label: record.match_label ?? null,
    match_decision: record.match_decision ?? null,
    recommendation: record.recommendation ?? null,
    top_matches: record.top_matches ?? [],
    missing_critical: record.missing_critical ?? [],
    red_flags: record.red_flags ?? [],
    created_at: record.created_at ?? undefined,
    description: record.description ?? undefined,
  };
}

export function useJobs(status?: string, limit = 50) {
  const params = new URLSearchParams();
  if (status) params.set("status", status);
  params.set("limit", String(limit));

  return useQuery({
    queryKey: ["jobs", status, limit],
    queryFn: async () => {
      const response = await apiGet<JobsResponse | JobApiRecord[]>(`/api/jobs/?${params.toString()}`);
      const jobs = Array.isArray(response) ? response : response.jobs ?? [];
      return jobs.map(normalizeJob);
    },
  });
}

export function useExtractJob() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (url: string) => apiPost<JobApiRecord>("/api/jobs/extract", { url }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["jobs"] }),
  });
}

export function useMatchJob() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: { job_id: string; user_id?: string; use_llm?: boolean }) =>
      apiPost<JobApiRecord>("/api/jobs/match", {
        job_id: data.job_id,
        user_id: data.user_id ?? "default",
        use_llm: data.use_llm ?? true,
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["jobs"] }),
  });
}

export function useApplyToJob() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: { job_id: string; user_id: string }) =>
      apiPost("/api/jobs/apply", data),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["jobs"] }),
  });
}

export interface ApplicationDraft {
  task_id: string;
  job_id: string;
  request_id: string;
  fingerprint: string;
  status: "pending" | "approved_preview" | "rejected" | "expired" | "unavailable";
  submitted: false;
  target_url: string;
  title: string;
  company: string;
  candidate: Record<string, unknown>;
  expires_at: number | null;
  message: string;
}

export function usePrepareApplicationDraft() {
  return useMutation({
    mutationFn: (jobId: string) =>
      apiPost<ApplicationDraft>(`/api/jobs/${encodeURIComponent(jobId)}/application-draft`),
  });
}

export function useDecideApplicationDraft() {
  return useMutation({
    mutationFn: (data: {
      job_id: string;
      task_id: string;
      request_id: string;
      fingerprint: string;
      action: "approve" | "reject";
    }) =>
      apiPost<ApplicationDraft>(
        `/api/jobs/${encodeURIComponent(data.job_id)}/application-draft/${encodeURIComponent(data.task_id)}/decision`,
        { request_id: data.request_id, fingerprint: data.fingerprint, action: data.action },
      ),
  });
}

interface SearchJobsParams {
  search_term: string;
  location?: string;
  sites?: string[];
  results_wanted?: number;
}

interface SearchResult {
  jobs: {
    title: string;
    company: string;
    location: string;
    url: string;
    source: string;
    date_posted: string;
    description: string;
    salary: string | null;
    is_remote: boolean;
  }[];
  metadata: { search_term: string; location: string; sites: string[]; total_results: number };
  error?: string;
}

export function useSearchJobs() {
  return useMutation({
    mutationFn: (params: SearchJobsParams) =>
      apiPost<SearchResult>("/api/jobs/search", params),
  });
}

export function useGenerateCoverLetter() {
  return useMutation({
    mutationFn: (data: { job_id?: string; job_title: string; company: string; description: string }) =>
      apiPost<{ cover_letter: string }>("/api/jobs/cover-letter", {
        user_id: "default",
        job_id: data.job_id,
        job: {
          title: data.job_title,
          company: data.company,
          description: data.description,
        },
        template: null,
      }),
  });
}
