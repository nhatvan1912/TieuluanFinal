export const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8090/api";

type HttpMethod = "GET" | "POST" | "PUT" | "DELETE" | "PATCH";

interface FetchOptions {
  method?: HttpMethod;
  body?: any;
  headers?: Record<string, string>;
  requireAuth?: boolean;
}

export async function fetchApi<T>(endpoint: string, options: FetchOptions = {}): Promise<T> {
  const { method = "GET", body, headers = {}, requireAuth = true } = options;
  
  const reqHeaders: Record<string, string> = {
    "Content-Type": "application/json",
    ...headers,
  };

  if (requireAuth) {
    if (typeof window !== "undefined") {
      const token = localStorage.getItem("token");
      if (token) {
        reqHeaders["Authorization"] = `Bearer ${token}`;
      }
    }
  }

  try {
    const response = await fetch(`${API_BASE}${endpoint}`, {
      method,
      headers: reqHeaders,
      body: body ? JSON.stringify(body) : undefined,
    });

    if (response.status === 401) {
      if (typeof window !== "undefined") {
        window.dispatchEvent(new CustomEvent("toast", { detail: { type: "error", message: "Phiên đăng nhập đã hết hạn!" } }));
        window.dispatchEvent(new Event("force-logout"));
      }
      throw new Error("Unauthorized");
    }

    if (response.status === 429) {
      if (typeof window !== "undefined") {
        window.dispatchEvent(new CustomEvent("toast", { detail: { type: "error", message: "Hệ thống đang bận. Vui lòng thử lại sau!" } }));
      }
      throw new Error("Too Many Requests");
    }

    if (!response.ok) {
      const errData = await response.json().catch(() => ({}));
      throw new Error(errData.detail || errData.error || `Lỗi máy chủ (${response.status})`);
    }

    // Xử lý 204 No Content
    if (response.status === 204) {
      return {} as T;
    }

    return await response.json();
  } catch (error: any) {
    throw error;
  }
}
