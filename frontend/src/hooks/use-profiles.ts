import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiGet, apiPost } from "@/lib/api/client";

interface ProfileListResponse {
  profiles?: string[];
}

interface RawProfile {
  user_id?: string;
  full_name?: string;
  email?: string;
  skills?: unknown[];
  preferences?: Record<string, unknown>;
}

export interface UserProfile {
  user_id: string;
  name: string;
  email?: string;
  skills: string[];
  preferences: Record<string, unknown>;
}

function normalizeProfile(raw: RawProfile, fallbackUserId = ""): UserProfile {
  const userId = raw.user_id ?? fallbackUserId;
  const fallbackName = userId || "Unknown User";
  return {
    user_id: userId,
    name: raw.full_name ?? fallbackName,
    email: raw.email,
    skills: Array.isArray(raw.skills)
      ? raw.skills.map((skill) => String(skill)).filter(Boolean)
      : [],
    preferences: raw.preferences ?? {},
  };
}

export function useProfiles() {
  return useQuery({
    queryKey: ["profiles"],
    queryFn: async () => {
      const response = await apiGet<ProfileListResponse>("/api/profiles/");
      const ids = response.profiles ?? [];
      return ids.map((id) => normalizeProfile({ user_id: id, full_name: id }, id));
    },
  });
}

export function useProfile(userId: string | null) {
  return useQuery({
    queryKey: ["profiles", userId],
    queryFn: async () => {
      const response = await apiGet<RawProfile>(`/api/profiles/${userId}`);
      return normalizeProfile(response, userId ?? "");
    },
    enabled: !!userId,
  });
}

export function useUpdateProfile() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: { userId: string; profile: Record<string, unknown> }) =>
      apiPost(`/api/profiles/${data.userId}`, data.profile),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["profiles"] }),
  });
}
