import { useQuery, useMutation } from "@tanstack/react-query";
import { apiGet, apiPost } from "@/lib/api/client";

interface TeacherFeedback {
  trace_id: string;
  issues: { type: string; severity: string; description: string; suggestion: string }[];
  overall_score: number;
  promotion_eligible: boolean;
}

interface RawTeacherFeedback {
  trace_id?: string;
  verdict?: string;
  confidence?: string;
  summary?: string;
  should_learn?: boolean;
  scores?: Record<string, number>;
}

interface AnalyzeResponse {
  trace_id?: string;
  feedback?: RawTeacherFeedback;
  decision?: { action?: string };
}

function normalizeTeacherFeedback(
  raw: RawTeacherFeedback,
  traceId?: string,
  decisionAction?: string
): TeacherFeedback {
  const scoreValues = Object.values(raw.scores ?? {}).filter((n) => Number.isFinite(n));
  const meanScore =
    scoreValues.length > 0
      ? Math.round((scoreValues.reduce((a, b) => a + b, 0) / scoreValues.length) * 100)
      : 0;

  return {
    trace_id: traceId ?? raw.trace_id ?? "",
    issues: [],
    overall_score: meanScore,
    promotion_eligible: Boolean(raw.should_learn) || decisionAction === "promote",
  };
}

export function useAnalyzeTrace() {
  return useMutation({
    mutationFn: async (data: { traceId: string; taskDescription?: string }) => {
      const response = await apiPost<AnalyzeResponse>(
        `/api/teacher/analyze/${data.traceId}${data.taskDescription ? `?task_description=${encodeURIComponent(data.taskDescription)}` : ""}`
      );
      return normalizeTeacherFeedback(response.feedback ?? {}, response.trace_id ?? data.traceId, response.decision?.action);
    },
  });
}

export function useTraceFeedback(traceId: string | null) {
  return useQuery({
    queryKey: ["teacher", "feedback", traceId],
    queryFn: async () => {
      const response = await apiGet<RawTeacherFeedback>(`/api/teacher/feedback/${traceId}`);
      return normalizeTeacherFeedback(response, traceId ?? undefined);
    },
    enabled: !!traceId,
  });
}

interface PendingReviewsResponse {
  count: number;
  traces: { trace_id: string; summary: string; verdict: string }[];
}

export function usePendingReviews() {
  return useQuery({
    queryKey: ["teacher", "pending"],
    queryFn: () => apiGet<PendingReviewsResponse>("/api/teacher/pending-reviews"),
  });
}
