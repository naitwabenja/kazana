"use client";

import { useState, useEffect, useCallback } from "react";
import { apiClient, setTokens } from "@/services/api";

export interface User {
  id: string;
  email: string;
  display_name: string | null;
  avatar_url: string | null;
  is_verified: boolean;
  is_active: boolean;
  roles: string[];
}

interface AuthState {
  user: User | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  mfaRequired: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, display_name: string) => Promise<void>;
  logout: () => Promise<void>;
}

export function useAuth(): AuthState {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [mfaRequired, setMfaRequired] = useState(false);

  useEffect(() => {
    // Attempt to restore a session server-side via the refresh cookie flow.
    apiClient
      .post("/api/v1/auth/refresh", {}, { withCredentials: true })
      .then((res) => {
        setTokens(res.data.access_token);
        return apiClient.get("/api/v1/auth/me");
      })
      .then((res) => setUser(res.data))
      .catch(() => setTokens(null))
      .finally(() => setIsLoading(false));
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const { data } = await apiClient.post("/api/v1/auth/login", {
      email,
      password,
    });
    if (data.mfa_required) {
      setMfaRequired(true);
      return;
    }
    setMfaRequired(false);
    setTokens(data.access_token);
    const userData = await apiClient.get("/api/v1/auth/me");
    setUser(userData.data);
  }, []);

  const register = useCallback(
    async (email: string, password: string, display_name: string) => {
      await apiClient.post("/api/v1/auth/register", {
        email,
        password,
        display_name,
      });
    },
    []
  );

  const logout = useCallback(async () => {
    try {
      // Revoke the refresh token server-side before clearing memory state.
      await apiClient.post("/api/v1/auth/logout", {}, { withCredentials: true });
    } catch {
      // Best-effort: always clear local state even if the server is unreachable.
    }
    setTokens(null);
    setUser(null);
  }, []);

  return {
    user,
    isLoading,
    isAuthenticated: !!user,
    mfaRequired,
    login,
    register,
    logout,
  };
}
