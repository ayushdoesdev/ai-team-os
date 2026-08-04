import type {
  Agent,
  AnalyticsSummary,
  ChatMessage,
  Conversation,
  DocumentFile,
  NotificationItem,
  Project,
  Subscription,
  Task,
  User,
  Workspace,
} from "@/types";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

function getToken() {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("aiteamos_token");
}

async function request<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const token = getToken();
  const headers = new Headers(options.headers || {});
  if (!(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  if (token) headers.set("Authorization", `Bearer ${token}`);

  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, { ...options, headers });
  } catch {
    throw new ApiError(0, "Unable to reach API. Is the backend running?");
  }

  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = await response.json();
      detail = body.detail || JSON.stringify(body);
    } catch {
      /* ignore */
    }
    throw new ApiError(response.status, typeof detail === "string" ? detail : "Request failed");
  }

  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export const api = {
  signup: (data: { email: string; password: string; full_name: string }) =>
    request<{ access_token: string; user: User }>("/auth/signup", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  login: (data: { email: string; password: string }) =>
    request<{ access_token: string; user: User }>("/auth/login", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  resetPassword: (email: string) =>
    request<{ message: string }>("/auth/password-reset", {
      method: "POST",
      body: JSON.stringify({ email }),
    }),
  me: () => request<User>("/users/me"),
  updateMe: (data: Partial<User>) =>
    request<User>("/users/me", { method: "PATCH", body: JSON.stringify(data) }),
  workspaces: () => request<Workspace[]>("/workspaces"),
  createWorkspace: (data: { name: string; description?: string }) =>
    request<Workspace>("/workspaces", { method: "POST", body: JSON.stringify(data) }),
  projects: (workspaceId: string) =>
    request<Project[]>(`/projects?workspace_id=${workspaceId}`),
  createProject: (workspaceId: string, data: { name: string; description?: string; color?: string }) =>
    request<Project>(`/projects?workspace_id=${workspaceId}`, {
      method: "POST",
      body: JSON.stringify(data),
    }),
  project: (id: string) => request<Project>(`/projects/${id}`),
  tasks: (projectId: string) => request<Task[]>(`/tasks?project_id=${projectId}`),
  createTask: (projectId: string, data: Partial<Task> & { title: string }) =>
    request<Task>(`/tasks?project_id=${projectId}`, {
      method: "POST",
      body: JSON.stringify(data),
    }),
  updateTask: (taskId: string, data: Partial<Task>) =>
    request<Task>(`/tasks/${taskId}`, { method: "PATCH", body: JSON.stringify(data) }),
  moveTask: (taskId: string, data: { status: string; position: number }) =>
    request<Task>(`/tasks/${taskId}/move`, { method: "POST", body: JSON.stringify(data) }),
  agents: (workspaceId: string) =>
    request<Agent[]>(`/agents?workspace_id=${workspaceId}`),
  conversations: (workspaceId: string) =>
    request<Conversation[]>(`/chat/conversations?workspace_id=${workspaceId}`),
  createConversation: (
    workspaceId: string,
    data: { title?: string; project_id?: string; agent_ids?: string[]; is_orchestrated?: boolean },
  ) =>
    request<Conversation>(`/chat/conversations?workspace_id=${workspaceId}`, {
      method: "POST",
      body: JSON.stringify(data),
    }),
  messages: (conversationId: string) =>
    request<ChatMessage[]>(`/chat/conversations/${conversationId}/messages`),
  sendMessage: (
    conversationId: string,
    data: { content: string; agent_id?: string; use_rag?: boolean; orchestrate?: boolean },
  ) =>
    request<{
      user_message: ChatMessage;
      assistant_messages: ChatMessage[];
      citations: unknown[];
    }>(`/chat/conversations/${conversationId}/messages`, {
      method: "POST",
      body: JSON.stringify(data),
    }),
  documents: (projectId: string) =>
    request<DocumentFile[]>(`/documents?project_id=${projectId}`),
  uploadDocument: async (projectId: string, file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<DocumentFile>(`/documents?project_id=${projectId}`, {
      method: "POST",
      body: form,
    });
  },
  notifications: (unreadOnly = false) =>
    request<NotificationItem[]>(`/notifications?unread_only=${unreadOnly}`),
  markNotificationRead: (id: string) =>
    request<NotificationItem>(`/notifications/${id}/read`, { method: "POST" }),
  analytics: (workspaceId: string) =>
    request<AnalyticsSummary>(`/analytics/summary?workspace_id=${workspaceId}`),
  search: (workspaceId: string, q: string) =>
    request<{ results: Array<{ type: string; id: string; title: string; snippet: string }>; total: number }>(
      `/search?workspace_id=${workspaceId}&q=${encodeURIComponent(q)}`,
    ),
  subscription: () => request<Subscription>("/billing/subscription"),
  checkout: (data: { plan: string; success_url: string; cancel_url: string }) =>
    request<{ checkout_url: string }>("/billing/checkout", {
      method: "POST",
      body: JSON.stringify(data),
    }),
};
