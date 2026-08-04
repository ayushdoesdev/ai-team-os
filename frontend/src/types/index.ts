export type UserRole = "owner" | "admin" | "member" | "viewer";

export type TaskStatus =
  | "backlog"
  | "todo"
  | "in_progress"
  | "in_review"
  | "done"
  | "blocked";

export type TaskPriority = "low" | "medium" | "high" | "urgent";

export type AgentType =
  | "software_engineer"
  | "designer"
  | "qa"
  | "researcher"
  | "marketing"
  | "product_manager"
  | "content_writer"
  | "custom";

export interface User {
  id: string;
  email: string;
  full_name: string;
  avatar_url?: string | null;
  theme: string;
  is_active: boolean;
  created_at: string;
}

export interface Workspace {
  id: string;
  name: string;
  slug: string;
  description?: string | null;
  logo_url?: string | null;
  owner_id: string;
  created_at: string;
}

export interface Project {
  id: string;
  workspace_id: string;
  name: string;
  description?: string | null;
  status: "active" | "archived" | "completed";
  color: string;
  github_repo?: string | null;
  created_by: string;
  created_at: string;
  updated_at: string;
}

export interface Task {
  id: string;
  project_id: string;
  title: string;
  description?: string | null;
  status: TaskStatus;
  priority: TaskPriority;
  position: number;
  assignee_agent_id?: string | null;
  assignee_user_id?: string | null;
  created_by: string;
  due_date?: string | null;
  labels: string[];
  created_at: string;
  updated_at: string;
}

export interface Agent {
  id: string;
  workspace_id: string;
  name: string;
  agent_type: AgentType;
  title: string;
  avatar_url?: string | null;
  system_prompt: string;
  tools: string[];
  capabilities: string[];
  is_active: boolean;
  model: string;
  temperature: number;
  created_at: string;
}

export interface Conversation {
  id: string;
  workspace_id: string;
  project_id?: string | null;
  title: string;
  created_by: string;
  agent_ids: string[];
  is_orchestrated: boolean;
  created_at: string;
}

export interface ChatMessage {
  id: string;
  conversation_id: string;
  role: "user" | "assistant" | "system" | "tool";
  content: string;
  agent_id?: string | null;
  user_id?: string | null;
  citations: Array<Record<string, unknown>>;
  tool_calls: Array<Record<string, unknown>>;
  created_at: string;
  meta?: Record<string, unknown>;
}

export interface DocumentFile {
  id: string;
  project_id: string;
  filename: string;
  content_type: string;
  size_bytes: number;
  status: "pending" | "processing" | "ready" | "failed";
  source: string;
  error_message?: string | null;
  created_at: string;
}

export interface NotificationItem {
  id: string;
  type: string;
  title: string;
  body: string;
  link?: string | null;
  is_read: boolean;
  created_at: string;
}

export interface AnalyticsSummary {
  total_projects: number;
  total_tasks: number;
  tasks_by_status: Record<string, number>;
  total_agents: number;
  total_messages: number;
  total_documents: number;
  messages_last_7_days: number;
}

export interface Subscription {
  id: string;
  plan: "free" | "pro" | "team" | "enterprise";
  status: string;
  seats: number;
  current_period_end?: string | null;
}
