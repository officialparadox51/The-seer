import axios from "axios";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export const api = axios.create({
  baseURL: `${API_URL}/api`,
  headers: { "Content-Type": "application/json" },
});

// Attach JWT automatically
api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("token");
    if (token) config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Auto-logout on 401
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401 && typeof window !== "undefined") {
      localStorage.removeItem("token");
      window.location.href = "/login";
    }
    return Promise.reject(err);
  }
);

// ── Auth ─────────────────────────────────────────────────────────────────────
export const authApi = {
  register: (data: { email: string; username: string; password: string }) =>
    api.post<{ access_token: string }>("/auth/register", data),

  login: (data: { email: string; password: string }) =>
    api.post<{ access_token: string }>("/auth/login", data),

  me: () => api.get("/auth/me"),
};

// ── Telegram ──────────────────────────────────────────────────────────────────
export const telegramApi = {
  sendCode: (phone: string) =>
    api.post<{ phone_code_hash: string; message: string }>("/telegram/send-code", { phone }),

  verifyCode: (data: {
    phone: string;
    code: string;
    phone_code_hash: string;
    password?: string;
  }) => api.post("/telegram/verify-code", data),

  getSession: () => api.get("/telegram/session"),

  disconnect: () => api.delete("/telegram/session"),

  getChats: () => api.get<import("@/types").TelegramChat[]>("/telegram/chats"),

  toggleMonitoring: (chatId: string, is_monitoring: boolean) =>
    api.patch(`/telegram/chats/${chatId}/monitoring`, { is_monitoring }),
};

// ── Chats ─────────────────────────────────────────────────────────────────────
export const chatsApi = {
  getCalls: (chatId: string, skip = 0, limit = 50) =>
    api.get<import("@/types").CryptoCall[]>(`/chats/${chatId}/calls`, {
      params: { skip, limit },
    }),
};

// ── Analytics ─────────────────────────────────────────────────────────────────
export const analyticsApi = {
  chatAnalytics: (chatId: string, timeframe: string) =>
    api.get<import("@/types").ChatAnalytics>(`/analytics/chats/${chatId}`, {
      params: { timeframe },
    }),

  overview: (timeframe: string) =>
    api.get<import("@/types").ChatAnalytics[]>("/analytics/overview", {
      params: { timeframe },
    }),
};
