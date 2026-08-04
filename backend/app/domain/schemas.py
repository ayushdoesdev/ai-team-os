"""Pydantic request/response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.domain.enums import (
    AgentType,
    DocumentStatus,
    MessageRole,
    NotificationType,
    ProjectStatus,
    SubscriptionPlan,
    SubscriptionStatus,
    TaskPriority,
    TaskStatus,
    UserRole,
)


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ── Auth ────────────────────────────────────────────────────────────────────


class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=255)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str = Field(min_length=8, max_length=128)


# ── Users ───────────────────────────────────────────────────────────────────


class UserResponse(ORMModel):
    id: UUID
    email: EmailStr
    full_name: str
    avatar_url: Optional[str] = None
    theme: str = "system"
    is_active: bool = True
    created_at: datetime


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None
    theme: Optional[str] = None
    preferences: Optional[dict[str, Any]] = None


# ── Workspaces ──────────────────────────────────────────────────────────────


class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None


class WorkspaceUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    logo_url: Optional[str] = None
    settings: Optional[dict[str, Any]] = None


class WorkspaceResponse(ORMModel):
    id: UUID
    name: str
    slug: str
    description: Optional[str] = None
    logo_url: Optional[str] = None
    owner_id: UUID
    created_at: datetime


class MemberInvite(BaseModel):
    email: EmailStr
    role: UserRole = UserRole.MEMBER


class MemberResponse(ORMModel):
    id: UUID
    user_id: UUID
    workspace_id: UUID
    role: UserRole
    created_at: datetime


# ── Projects ────────────────────────────────────────────────────────────────


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None
    color: str = "#0EA5E9"
    github_repo: Optional[str] = None


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[ProjectStatus] = None
    color: Optional[str] = None
    github_repo: Optional[str] = None
    meta: Optional[dict[str, Any]] = None


class ProjectResponse(ORMModel):
    id: UUID
    workspace_id: UUID
    name: str
    description: Optional[str] = None
    status: ProjectStatus
    color: str
    github_repo: Optional[str] = None
    created_by: UUID
    created_at: datetime
    updated_at: datetime


# ── Tasks ───────────────────────────────────────────────────────────────────


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=512)
    description: Optional[str] = None
    status: TaskStatus = TaskStatus.TODO
    priority: TaskPriority = TaskPriority.MEDIUM
    assignee_agent_id: Optional[UUID] = None
    assignee_user_id: Optional[UUID] = None
    due_date: Optional[datetime] = None
    labels: list[str] = Field(default_factory=list)


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    position: Optional[int] = None
    assignee_agent_id: Optional[UUID] = None
    assignee_user_id: Optional[UUID] = None
    due_date: Optional[datetime] = None
    labels: Optional[list[str]] = None


class TaskMove(BaseModel):
    status: TaskStatus
    position: int


class TaskResponse(ORMModel):
    id: UUID
    project_id: UUID
    title: str
    description: Optional[str] = None
    status: TaskStatus
    priority: TaskPriority
    position: int
    assignee_agent_id: Optional[UUID] = None
    assignee_user_id: Optional[UUID] = None
    created_by: UUID
    due_date: Optional[datetime] = None
    labels: list[Any] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


# ── AI Employees ────────────────────────────────────────────────────────────


class AgentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    agent_type: AgentType
    title: str = ""
    system_prompt: Optional[str] = None
    capabilities: list[str] = Field(default_factory=list)
    model: str = "gpt-4.1-mini"
    temperature: float = Field(default=0.4, ge=0, le=2)


class AgentUpdate(BaseModel):
    name: Optional[str] = None
    title: Optional[str] = None
    system_prompt: Optional[str] = None
    tools: Optional[list[Any]] = None
    capabilities: Optional[list[str]] = None
    memory: Optional[dict[str, Any]] = None
    is_active: Optional[bool] = None
    model: Optional[str] = None
    temperature: Optional[float] = None
    avatar_url: Optional[str] = None


class AgentResponse(ORMModel):
    id: UUID
    workspace_id: UUID
    name: str
    agent_type: AgentType
    title: str
    avatar_url: Optional[str] = None
    system_prompt: str
    tools: list[Any] = Field(default_factory=list)
    capabilities: list[Any] = Field(default_factory=list)
    is_active: bool
    model: str
    temperature: float
    created_at: datetime


# ── Chat ────────────────────────────────────────────────────────────────────


class ConversationCreate(BaseModel):
    title: str = "New conversation"
    project_id: Optional[UUID] = None
    agent_ids: list[UUID] = Field(default_factory=list)
    is_orchestrated: bool = False


class ConversationResponse(ORMModel):
    id: UUID
    workspace_id: UUID
    project_id: Optional[UUID] = None
    title: str
    created_by: UUID
    agent_ids: list[Any] = Field(default_factory=list)
    is_orchestrated: bool
    created_at: datetime


class MessageCreate(BaseModel):
    content: str = Field(min_length=1)
    agent_id: Optional[UUID] = None
    use_rag: bool = True
    orchestrate: bool = False


class MessageResponse(ORMModel):
    id: UUID
    conversation_id: UUID
    role: MessageRole
    content: str
    agent_id: Optional[UUID] = None
    user_id: Optional[UUID] = None
    citations: list[Any] = Field(default_factory=list)
    tool_calls: list[Any] = Field(default_factory=list)
    created_at: datetime


class ChatResponse(BaseModel):
    user_message: MessageResponse
    assistant_messages: list[MessageResponse]
    citations: list[Any] = Field(default_factory=list)


# ── Documents ───────────────────────────────────────────────────────────────


class DocumentResponse(ORMModel):
    id: UUID
    project_id: UUID
    filename: str
    content_type: str
    size_bytes: int
    status: DocumentStatus
    source: str
    error_message: Optional[str] = None
    created_at: datetime


# ── Notifications ───────────────────────────────────────────────────────────


class NotificationResponse(ORMModel):
    id: UUID
    type: NotificationType
    title: str
    body: str
    link: Optional[str] = None
    is_read: bool
    created_at: datetime


# ── Billing ─────────────────────────────────────────────────────────────────


class SubscriptionResponse(ORMModel):
    id: UUID
    plan: SubscriptionPlan
    status: SubscriptionStatus
    seats: int
    current_period_end: Optional[datetime] = None


class CheckoutRequest(BaseModel):
    plan: SubscriptionPlan
    success_url: str
    cancel_url: str


# ── Analytics ───────────────────────────────────────────────────────────────


class AnalyticsSummary(BaseModel):
    total_projects: int
    total_tasks: int
    tasks_by_status: dict[str, int]
    total_agents: int
    total_messages: int
    total_documents: int
    messages_last_7_days: int


# ── Search ──────────────────────────────────────────────────────────────────


class SearchResult(BaseModel):
    type: str
    id: UUID
    title: str
    snippet: str
    project_id: Optional[UUID] = None


class SearchResponse(BaseModel):
    results: list[SearchResult]
    query: str
    total: int


# ── GitHub ──────────────────────────────────────────────────────────────────


class GitHubConnectResponse(BaseModel):
    authorize_url: str


class GitHubRepoImport(BaseModel):
    project_id: UUID
    owner: str
    repo: str
    path: str = ""
    branch: str = "main"


# ── Generic ─────────────────────────────────────────────────────────────────


class MessageOut(BaseModel):
    message: str


class Paginated(BaseModel):
    items: list[Any]
    total: int
    page: int
    page_size: int
