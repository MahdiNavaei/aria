import { useQuery } from "@tanstack/react-query";
import { apiGet } from "@/lib/api/client";

interface RawAnalyticsData {
  skills_learned?: number;
  policies_active?: number;
  total_applications?: number;
  successful_applications?: number;
  success_rate?: number;
  applications?: number;
  applications_chart?: Array<{
    date?: string;
    applications?: number;
    successful?: number;
    tasks?: number;
  }>;
}

interface RawLearningProgress {
  skills?: Array<{
    id?: string;
    name?: string;
    confidence?: number;
    last_used?: string;
    created_at?: string;
    domain?: string;
  }>;
  policies?: Array<{
    id?: string;
    name?: string;
    conditions?: string;
    type?: string;
    created_at?: string;
  }>;
  uirefs?: unknown[] | number;
}

export interface AnalyticsData {
  skills_learned: number;
  policies_active: number;
  applications: number;
  success_rate: number;
  applications_chart: { date: string; tasks: number; applications: number }[];
}

export interface LearningProgress {
  skills: { id: string; name: string; confidence: number; last_used: string }[];
  policies: { id: string; name: string; priority: number; conditions: string }[];
  uirefs: number;
}

function normalizeAnalytics(data: RawAnalyticsData): AnalyticsData {
  const applications = data.applications ?? data.total_applications ?? 0;
  const successRate =
    data.success_rate ??
    (applications > 0 ? ((data.successful_applications ?? 0) / applications) * 100 : 0);

  const chart = (data.applications_chart ?? []).map((item) => ({
    date: item.date ?? "",
    applications: item.applications ?? 0,
    tasks: item.tasks ?? item.successful ?? 0,
  }));

  return {
    skills_learned: data.skills_learned ?? 0,
    policies_active: data.policies_active ?? 0,
    applications,
    success_rate: Number.isFinite(successRate) ? Number(successRate) : 0,
    applications_chart: chart,
  };
}

function normalizeLearning(data: RawLearningProgress): LearningProgress {
  const skills = (data.skills ?? []).map((skill, index) => ({
    id: skill.id ?? skill.name ?? `skill-${index}`,
    name: skill.name ?? "unknown",
    confidence: Math.min(1, Math.max(0, skill.confidence ?? 0.5)),
    last_used: skill.last_used ?? skill.created_at ?? "",
  }));

  const policies = (data.policies ?? []).map((policy, index) => ({
    id: policy.id ?? policy.name ?? `policy-${index}`,
    name: policy.name ?? "policy",
    priority: 1,
    conditions: policy.conditions ?? policy.type ?? "",
  }));

  const uirefs =
    typeof data.uirefs === "number"
      ? data.uirefs
      : Array.isArray(data.uirefs)
        ? data.uirefs.length
        : 0;

  return {
    skills,
    policies,
    uirefs,
  };
}

export function useAnalytics(period = "week") {
  return useQuery({
    queryKey: ["analytics", period],
    queryFn: async () => {
      const raw = await apiGet<RawAnalyticsData>(`/api/analytics/?period=${period}`);
      return normalizeAnalytics(raw);
    },
  });
}

export function useLearningProgress() {
  return useQuery({
    queryKey: ["analytics", "learning"],
    queryFn: async () => {
      const raw = await apiGet<RawLearningProgress>("/api/analytics/learning");
      return normalizeLearning(raw);
    },
  });
}
