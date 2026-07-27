"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/services/api";

export function useProjects(filters?: Record<string, string>) {
  return useQuery({
    queryKey: ["projects", filters],
    queryFn: async () => {
      const { data } = await apiClient.get("/api/v1/marketplace/projects", {
        params: filters,
      });
      return data;
    },
  });
}

export function useProject(projectId: string) {
  return useQuery({
    queryKey: ["project", projectId],
    queryFn: async () => {
      const { data } = await apiClient.get(
        `/api/v1/marketplace/projects/${projectId}`
      );
      return data;
    },
    enabled: !!projectId,
  });
}

export function usePortfolio(userId: string) {
  return useQuery({
    queryKey: ["portfolio", userId],
    queryFn: async () => {
      const { data } = await apiClient.get(
        `/api/v1/portfolio/users/${userId}`
      );
      return data;
    },
    enabled: !!userId,
  });
}

export function useAssessments() {
  return useQuery({
    queryKey: ["assessments"],
    queryFn: async () => {
      const { data } = await apiClient.get("/api/v1/assessments");
      return data;
    },
  });
}

export function useCareerCoach() {
  const queryClient = useQueryClient();

  const chatMutation = useMutation({
    mutationFn: async (message: string) => {
      const { data } = await apiClient.post("/api/v1/ai/coach/chat", {
        message,
      });
      return data;
    },
  });

  const analyzeMutation = useMutation({
    mutationFn: async () => {
      const { data } = await apiClient.post("/api/v1/ai/coach/analyze");
      return data;
    },
  });

  return { chatMutation, analyzeMutation };
}