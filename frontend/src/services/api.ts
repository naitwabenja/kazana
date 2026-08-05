import axios from "axios";
import type { AxiosInstance } from "axios";

/**
 * In-memory token store.
 *
 * Tokens are kept OUT of localStorage/sessionStorage so they are not readable
 * by, or recoverable after, XSS injection and are not persisted to disk.
 * Trade-off: a page reload clears the session; the refresh flow re-establishes
 * auth server-side. This is the recommended approach for SPAs handling JWTs.
 */
const tokenStore = (() => {
  let accessToken: string | null = null;
  return {
    setAccess: (t: string | null) => {
      accessToken = t;
    },
    getAccess: () => accessToken,
    clear: () => {
      accessToken = null;
    },
  };
})();

function baseUrl(): string {
  return process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
}

const apiClient: AxiosInstance = axios.create({
  baseURL: baseUrl(),
  headers: {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "X-Requested-With": "XMLHttpRequest",
  },
  timeout: 30000,
  withCredentials: true,
});

/**
 * An endpoint may respond with auth tokens (login/refresh). Persist them in
 * memory (observed by response interceptors via a callback).
 */
export function getAccessToken(): string | null {
  return tokenStore.getAccess();
}

export function setTokens(accessToken: string | null): void {
  tokenStore.setAccess(accessToken);
}

apiClient.interceptors.request.use((config) => {
  if (typeof window === "undefined") {
    return config;
  }
  const token = tokenStore.getAccess();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  // CSRF mitigation for cookie-based flows: require our custom header on
  // state-changing methods so cross-origin forms cannot be sent.
  config.headers["X-Requested-With"] = "XMLHttpRequest";
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    // Refresh flow will be driven server-side when HttpOnly cookies are used.
    // Here we only clear memory state on hard auth failures.
    if (
      error.response?.status === 401 &&
      !originalRequest._retry &&
      originalRequest.url !== "/api/v1/auth/refresh"
    ) {
      tokenStore.clear();
      if (typeof window !== "undefined") {
        window.location.href = "/login";
      }
    }
    return Promise.reject(error);
  }
);

export { apiClient };