import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiGet, apiPatch, apiPost, apiPut } from "@/lib/api/client";

interface UserContextData {
  user_id: string;
  identity: { user_id: string; name: string; email: string | null };
  profile: {
    display_name: string;
    headline: string | null;
    summary: string | null;
    skills: { name: string; level: string; years: number | null }[];
    experience: { company: string; title: string; start_date: string; end_date: string | null }[];
    education: { institution: string; degree: string; field_of_study: string | null }[];
  } | null;
  preferences: {
    language: string;
    response_style: string;
    confirm_before_submit: boolean;
    auto_apply_threshold: number;
    anonymize_logs: boolean;
  };
}

export function useUserContext(userId = "default_user") {
  return useQuery({
    queryKey: ["user-context", userId],
    queryFn: () => apiGet<UserContextData>(`/api/user-context/${userId}`),
  });
}

export function useUpdateProfile(userId = "default_user") {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: { display_name?: string; headline?: string; summary?: string; email?: string }) =>
      apiPut(`/api/user-context/${userId}/profile`, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["user-context"] }),
  });
}

export function useUploadResume(userId = "default_user") {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (file: File) => {
      const formData = new FormData();
      formData.append("file", file);
      const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/api/user-context/${userId}/profile/resume`, {
        method: "POST",
        body: formData,
      });
      if (!res.ok) throw new Error(await res.text());
      return res.json() as Promise<{ parsed: boolean; skills_count: number; experience_count: number }>;
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["user-context"] }),
  });
}

export function useUpdatePreferences(userId = "default_user") {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: Record<string, unknown>) =>
      apiPatch(`/api/user-context/${userId}/preferences`, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["user-context"] }),
  });
}

export function useSubmitFeedback(userId = "default_user") {
  return useMutation({
    mutationFn: (data: { rating?: number; text?: string; category?: string; domain?: string }) =>
      apiPost(`/api/user-context/${userId}/feedback`, data),
  });
}
