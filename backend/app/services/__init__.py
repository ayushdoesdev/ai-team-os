"""Application services."""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.catalog import AGENT_CATALOG, seed_agents_payload
from app.agents.runtime import Orchestrator, OpenAIClient
from app.core.exceptions import ForbiddenError, NotFoundError, ValidationError
from app.core.security import create_access_token, hash_password, verify_password
from app.domain.enums import (
    DocumentStatus,
    MessageRole,
    NotificationType,
    SubscriptionPlan,
    SubscriptionStatus,
    TaskStatus,
    UserRole,
)
from app.domain.schemas import (
    AgentCreate,
    AgentUpdate,
    AnalyticsSummary,
    ConversationCreate,
    LoginRequest,
    MessageCreate,
    ProjectCreate,
    ProjectUpdate,
    SearchResult,
    SignupRequest,
    TaskCreate,
    TaskMove,
    TaskUpdate,
    UserUpdate,
    WorkspaceCreate,
)
from app.infrastructure.database.models import (
    AIEmployee,
    AnalyticsEvent,
    Conversation,
    Document,
    Message,
    Notification,
    Project,
    Subscription,
    Task,
    User,
    Workspace,
    WorkspaceMember,
)
from app.infrastructure.repositories.project_repository import (
    ProjectRepository,
    WorkspaceRepository,
)
from app.infrastructure.repositories.task_repository import (
    AgentRepository,
    ConversationRepository,
    DocumentRepository,
    MessageRepository,
    NotificationRepository,
    TaskRepository,
)
from app.infrastructure.repositories.user_repository import UserRepository
from app.infrastructure.storage.supabase_storage import StorageService
from app.rag.service import RAGService


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug[:60] or "workspace"


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.users = UserRepository(session)
        self.session = session

    async def signup(self, payload: SignupRequest) -> tuple[User, str]:
        existing = await self.users.get_by_email(payload.email)
        if existing:
            raise ValidationError("Email already registered")
        user = User(
            email=payload.email.lower(),
            hashed_password=hash_password(payload.password),
            full_name=payload.full_name,
        )
        await self.users.create(user)
        # Default free subscription
        sub = Subscription(
            user_id=user.id,
            plan=SubscriptionPlan.FREE,
            status=SubscriptionStatus.ACTIVE,
        )
        self.session.add(sub)
        # Create personal workspace with default AI team
        workspace_service = WorkspaceService(self.session)
        first = payload.full_name.split()[0]
        await workspace_service.create_for_owner(
            user,
            WorkspaceCreate(
                name=f"{first}'s Team",
                description="Personal workspace",
            ),
        )
        token = create_access_token(user.id, extra={"email": user.email})
        return user, token

    async def login(self, payload: LoginRequest) -> tuple[User, str]:
        user = await self.users.get_by_email(payload.email)
        if not user or not user.hashed_password:
            raise ValidationError("Invalid email or password")
        if not verify_password(payload.password, user.hashed_password):
            raise ValidationError("Invalid email or password")
        if not user.is_active:
            raise ForbiddenError("Account is disabled")
        token = create_access_token(user.id, extra={"email": user.email})
        return user, token

    async def password_reset_token(self, email: str) -> Optional[str]:
        user = await self.users.get_by_email(email)
        if not user:
            return None
        return create_access_token(
            user.id,
            extra={"purpose": "password_reset"},
            expires_minutes=30,
        )

    async def reset_password(self, token: str, new_password: str) -> User:
        from app.core.security import decode_token

        payload = decode_token(token)
        if payload.get("purpose") != "password_reset":
            raise ValidationError("Invalid reset token")
        user = await self.users.get_by_id(UUID(payload["sub"]))
        if not user:
            raise NotFoundError("User")
        user.hashed_password = hash_password(new_password)
        await self.session.flush()
        return user


class WorkspaceService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.workspaces = WorkspaceRepository(session)
        self.agents = AgentRepository(session)

    async def create_for_owner(self, user: User, payload: WorkspaceCreate) -> Workspace:
        base = slugify(payload.name)
        slug = base
        n = 1
        while await self.workspaces.get_by_slug(slug):
            n += 1
            slug = f"{base}-{n}"
        workspace = Workspace(
            name=payload.name,
            slug=slug,
            description=payload.description,
            owner_id=user.id,
        )
        await self.workspaces.create(workspace)
        member = WorkspaceMember(
            workspace_id=workspace.id,
            user_id=user.id,
            role=UserRole.OWNER,
        )
        self.session.add(member)
        await self._seed_agents(workspace.id)
        await self.session.flush()
        return workspace

    async def _seed_agents(self, workspace_id: UUID) -> None:
        for item in seed_agents_payload():
            agent = AIEmployee(
                workspace_id=workspace_id,
                name=item["name"],
                agent_type=item["agent_type"],
                title=item["title"],
                system_prompt=item["system_prompt"],
                tools=item["tools"],
                capabilities=item["capabilities"],
            )
            self.session.add(agent)

    async def require_member(
        self, workspace_id: UUID, user_id: UUID, *, min_role: UserRole | None = None
    ) -> WorkspaceMember:
        membership = await self.workspaces.get_membership(workspace_id, user_id)
        if not membership:
            raise ForbiddenError("Not a workspace member")
        if min_role:
            order = [UserRole.VIEWER, UserRole.MEMBER, UserRole.ADMIN, UserRole.OWNER]
            if order.index(membership.role) < order.index(min_role):
                raise ForbiddenError("Insufficient permissions")
        return membership

    async def list_for_user(self, user_id: UUID) -> list[Workspace]:
        return await self.workspaces.list_for_user(user_id)

    async def get(self, workspace_id: UUID, user_id: UUID) -> Workspace:
        await self.require_member(workspace_id, user_id)
        workspace = await self.workspaces.get_by_id(workspace_id)
        if not workspace:
            raise NotFoundError("Workspace")
        return workspace


class ProjectService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.projects = ProjectRepository(session)
        self.workspaces = WorkspaceService(session)

    async def create(
        self, workspace_id: UUID, user_id: UUID, payload: ProjectCreate
    ) -> Project:
        await self.workspaces.require_member(workspace_id, user_id, min_role=UserRole.MEMBER)
        project = Project(
            workspace_id=workspace_id,
            name=payload.name,
            description=payload.description,
            color=payload.color,
            github_repo=payload.github_repo,
            created_by=user_id,
        )
        return await self.projects.create(project)

    async def list(self, workspace_id: UUID, user_id: UUID) -> list[Project]:
        await self.workspaces.require_member(workspace_id, user_id)
        return await self.projects.list_by_workspace(workspace_id)

    async def get(self, project_id: UUID, user_id: UUID) -> Project:
        project = await self.projects.get_by_id(project_id)
        if not project:
            raise NotFoundError("Project")
        await self.workspaces.require_member(project.workspace_id, user_id)
        return project

    async def update(
        self, project_id: UUID, user_id: UUID, payload: ProjectUpdate
    ) -> Project:
        project = await self.get(project_id, user_id)
        await self.workspaces.require_member(
            project.workspace_id, user_id, min_role=UserRole.MEMBER
        )
        return await self.projects.update(project, payload.model_dump(exclude_unset=True))

    async def delete(self, project_id: UUID, user_id: UUID) -> None:
        project = await self.get(project_id, user_id)
        await self.workspaces.require_member(
            project.workspace_id, user_id, min_role=UserRole.ADMIN
        )
        await self.projects.delete(project)


class TaskService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.tasks = TaskRepository(session)
        self.projects = ProjectService(session)
        self.notifications = NotificationRepository(session)

    async def create(
        self, project_id: UUID, user_id: UUID, payload: TaskCreate
    ) -> Task:
        project = await self.projects.get(project_id, user_id)
        count = await self.tasks.count(filters=[Task.project_id == project_id])
        task = Task(
            project_id=project.id,
            title=payload.title,
            description=payload.description,
            status=payload.status,
            priority=payload.priority,
            position=count,
            assignee_agent_id=payload.assignee_agent_id,
            assignee_user_id=payload.assignee_user_id,
            created_by=user_id,
            due_date=payload.due_date,
            labels=payload.labels,
        )
        task = await self.tasks.create(task)
        if payload.assignee_user_id:
            self.session.add(
                Notification(
                    user_id=payload.assignee_user_id,
                    type=NotificationType.TASK_ASSIGNED,
                    title="Task assigned",
                    body=task.title,
                    link=f"/projects/{project_id}/board",
                )
            )
        return task

    async def list(self, project_id: UUID, user_id: UUID) -> list[Task]:
        await self.projects.get(project_id, user_id)
        return await self.tasks.list_by_project(project_id)

    async def update(self, task_id: UUID, user_id: UUID, payload: TaskUpdate) -> Task:
        task = await self.tasks.get_by_id(task_id)
        if not task:
            raise NotFoundError("Task")
        await self.projects.get(task.project_id, user_id)
        data = payload.model_dump(exclude_unset=True)
        if data.get("status") == TaskStatus.DONE and task.status != TaskStatus.DONE:
            self.session.add(
                Notification(
                    user_id=user_id,
                    type=NotificationType.TASK_COMPLETED,
                    title="Task completed",
                    body=task.title,
                    link=f"/projects/{task.project_id}/board",
                )
            )
        return await self.tasks.update(task, data)

    async def move(self, task_id: UUID, user_id: UUID, payload: TaskMove) -> Task:
        return await self.update(
            task_id,
            user_id,
            TaskUpdate(status=payload.status, position=payload.position),
        )

    async def delete(self, task_id: UUID, user_id: UUID) -> None:
        task = await self.tasks.get_by_id(task_id)
        if not task:
            raise NotFoundError("Task")
        await self.projects.get(task.project_id, user_id)
        await self.tasks.delete(task)


class AgentService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.agents = AgentRepository(session)
        self.workspaces = WorkspaceService(session)

    async def list(self, workspace_id: UUID, user_id: UUID) -> list[AIEmployee]:
        await self.workspaces.require_member(workspace_id, user_id)
        return await self.agents.list_by_workspace(workspace_id)

    async def create(
        self, workspace_id: UUID, user_id: UUID, payload: AgentCreate
    ) -> AIEmployee:
        await self.workspaces.require_member(workspace_id, user_id, min_role=UserRole.ADMIN)
        catalog = AGENT_CATALOG.get(payload.agent_type, {})
        agent = AIEmployee(
            workspace_id=workspace_id,
            name=payload.name,
            agent_type=payload.agent_type,
            title=payload.title or catalog.get("title", ""),
            system_prompt=payload.system_prompt
            or catalog.get("system_prompt", "You are a helpful AI employee."),
            tools=catalog.get("tools", []),
            capabilities=payload.capabilities or catalog.get("capabilities", []),
            model=payload.model,
            temperature=payload.temperature,
        )
        return await self.agents.create(agent)

    async def update(
        self, agent_id: UUID, user_id: UUID, payload: AgentUpdate
    ) -> AIEmployee:
        agent = await self.agents.get_by_id(agent_id)
        if not agent:
            raise NotFoundError("Agent")
        await self.workspaces.require_member(
            agent.workspace_id, user_id, min_role=UserRole.ADMIN
        )
        return await self.agents.update(agent, payload.model_dump(exclude_unset=True))

    async def get(self, agent_id: UUID, user_id: UUID) -> AIEmployee:
        agent = await self.agents.get_by_id(agent_id)
        if not agent:
            raise NotFoundError("Agent")
        await self.workspaces.require_member(agent.workspace_id, user_id)
        return agent


class ChatService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.conversations = ConversationRepository(session)
        self.messages = MessageRepository(session)
        self.agents = AgentRepository(session)
        self.workspaces = WorkspaceService(session)
        self.projects = ProjectRepository(session)
        self.orchestrator = Orchestrator()
        self.openai = OpenAIClient()

    async def create_conversation(
        self, workspace_id: UUID, user_id: UUID, payload: ConversationCreate
    ) -> Conversation:
        await self.workspaces.require_member(workspace_id, user_id)
        if payload.project_id:
            project = await self.projects.get_by_id(payload.project_id)
            if not project or project.workspace_id != workspace_id:
                raise NotFoundError("Project")
        conversation = Conversation(
            workspace_id=workspace_id,
            project_id=payload.project_id,
            title=payload.title,
            created_by=user_id,
            agent_ids=[str(a) for a in payload.agent_ids],
            is_orchestrated=payload.is_orchestrated,
        )
        return await self.conversations.create(conversation)

    async def list_conversations(
        self, workspace_id: UUID, user_id: UUID
    ) -> list[Conversation]:
        await self.workspaces.require_member(workspace_id, user_id)
        return await self.conversations.list_by_workspace(workspace_id)

    async def get_messages(
        self, conversation_id: UUID, user_id: UUID
    ) -> list[Message]:
        conversation = await self.conversations.get_by_id(conversation_id)
        if not conversation:
            raise NotFoundError("Conversation")
        await self.workspaces.require_member(conversation.workspace_id, user_id)
        return await self.messages.list_by_conversation(conversation_id)

    async def send_message(
        self, conversation_id: UUID, user_id: UUID, payload: MessageCreate
    ) -> dict[str, Any]:
        conversation = await self.conversations.get_by_id(conversation_id)
        if not conversation:
            raise NotFoundError("Conversation")
        await self.workspaces.require_member(conversation.workspace_id, user_id)

        user_msg = Message(
            conversation_id=conversation.id,
            role=MessageRole.USER,
            content=payload.content,
            user_id=user_id,
        )
        await self.messages.create(user_msg)

        # RAG retrieval
        citations: list[dict[str, Any]] = []
        rag_context = ""
        if payload.use_rag and conversation.project_id:
            rag = RAGService(self.session, self.openai)
            chunks = await rag.retrieve(conversation.project_id, payload.content)
            rag_context = rag.format_context(chunks)
            citations = rag.citations(chunks)

        history_msgs = await self.messages.list_by_conversation(conversation_id)
        history = []
        for m in history_msgs:
            if m.role not in {MessageRole.USER, MessageRole.ASSISTANT}:
                continue
            role = m.role.value if m.role != MessageRole.TOOL else "assistant"
            history.append({"role": role, "content": m.content})

        workspace_agents = await self.agents.list_by_workspace(conversation.workspace_id)
        requested = [UUID(a) for a in conversation.agent_ids] if conversation.agent_ids else []
        if payload.agent_id:
            requested = [payload.agent_id]

        selected = self.orchestrator.select_agents(
            workspace_agents,
            requested_ids=requested or None,
            user_message=payload.content,
            orchestrate=payload.orchestrate or conversation.is_orchestrated,
        )

        project_name = None
        if conversation.project_id:
            project = await self.projects.get_by_id(conversation.project_id)
            project_name = project.name if project else None

        outputs = await self.orchestrator.run_team(
            selected,
            history,
            rag_context=rag_context,
            project_name=project_name,
        )

        assistant_messages: list[Message] = []
        for out in outputs:
            msg = Message(
                conversation_id=conversation.id,
                role=MessageRole.ASSISTANT,
                content=out["content"],
                agent_id=UUID(out["agent_id"]),
                citations=citations,
                token_usage=out.get("usage") or {},
                meta={
                    "model": out.get("model"),
                    "agent_name": out.get("agent_name"),
                    "agent_type": out.get("agent_type"),
                },
            )
            await self.messages.create(msg)
            assistant_messages.append(msg)

            # Persist a memory snippet
            agent = next((a for a in selected if str(a.id) == out["agent_id"]), None)
            if agent is not None:
                memory = dict(agent.memory or {})
                key = f"chat_{datetime.now(UTC).strftime('%Y%m%d_%H%M%S')}"
                memory[key] = payload.content[:200]
                agent.memory = memory

        if conversation.title == "New conversation":
            conversation.title = payload.content[:80]

        conversation.updated_at = datetime.now(UTC)
        self.session.add(
            Notification(
                user_id=user_id,
                type=NotificationType.AGENT_REPLY,
                title="AI teammates replied",
                body=conversation.title,
                link=f"/chat/{conversation.id}",
            )
        )
        await self.session.flush()
        return {
            "user_message": user_msg,
            "assistant_messages": assistant_messages,
            "citations": citations,
        }


class DocumentService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.documents = DocumentRepository(session)
        self.projects = ProjectService(session)
        self.storage = StorageService()
        self.rag = RAGService(session)

    async def upload(
        self,
        project_id: UUID,
        user_id: UUID,
        *,
        filename: str,
        content_type: str,
        data: bytes,
        source: str = "upload",
    ) -> Document:
        project = await self.projects.get(project_id, user_id)
        max_bytes = settings_max_upload()
        if len(data) > max_bytes:
            raise ValidationError("File exceeds maximum upload size")
        path = await self.storage.upload(
            data=data,
            filename=filename,
            content_type=content_type,
            folder=f"projects/{project.id}",
        )
        document = Document(
            project_id=project.id,
            uploaded_by=user_id,
            filename=filename,
            content_type=content_type or "application/octet-stream",
            storage_path=path,
            size_bytes=len(data),
            status=DocumentStatus.PENDING,
            source=source,
        )
        document = await self.documents.create(document)
        return await self.rag.ingest_bytes(document, data)

    async def list(self, project_id: UUID, user_id: UUID) -> list[Document]:
        await self.projects.get(project_id, user_id)
        return await self.documents.list_by_project(project_id)

    async def delete(self, document_id: UUID, user_id: UUID) -> None:
        document = await self.documents.get_by_id(document_id)
        if not document:
            raise NotFoundError("Document")
        await self.projects.get(document.project_id, user_id)
        await self.documents.delete(document)


def settings_max_upload() -> int:
    from app.core.config import settings

    return settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024


class AnalyticsService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.workspaces = WorkspaceService(session)

    async def summary(self, workspace_id: UUID, user_id: UUID) -> AnalyticsSummary:
        await self.workspaces.require_member(workspace_id, user_id)
        project_ids = (
            await self.session.execute(
                select(Project.id).where(Project.workspace_id == workspace_id)
            )
        ).scalars().all()

        total_projects = len(project_ids)
        total_agents = (
            await self.session.execute(
                select(func.count()).select_from(AIEmployee).where(
                    AIEmployee.workspace_id == workspace_id
                )
            )
        ).scalar_one()

        if project_ids:
            total_tasks = (
                await self.session.execute(
                    select(func.count()).select_from(Task).where(Task.project_id.in_(project_ids))
                )
            ).scalar_one()
            status_rows = (
                await self.session.execute(
                    select(Task.status, func.count())
                    .where(Task.project_id.in_(project_ids))
                    .group_by(Task.status)
                )
            ).all()
            tasks_by_status = {
                str(s.value if hasattr(s, "value") else s): c for s, c in status_rows
            }
            total_documents = (
                await self.session.execute(
                    select(func.count()).select_from(Document).where(
                        Document.project_id.in_(project_ids)
                    )
                )
            ).scalar_one()
        else:
            total_tasks = 0
            tasks_by_status = {}
            total_documents = 0

        total_messages = (
            await self.session.execute(
                select(func.count())
                .select_from(Message)
                .join(Conversation)
                .where(Conversation.workspace_id == workspace_id)
            )
        ).scalar_one()

        week_ago = datetime.now(UTC) - timedelta(days=7)
        messages_last_7_days = (
            await self.session.execute(
                select(func.count())
                .select_from(Message)
                .join(Conversation)
                .where(
                    Conversation.workspace_id == workspace_id,
                    Message.created_at >= week_ago,
                )
            )
        ).scalar_one()

        return AnalyticsSummary(
            total_projects=total_projects,
            total_tasks=int(total_tasks),
            tasks_by_status=tasks_by_status,
            total_agents=int(total_agents),
            total_messages=int(total_messages),
            total_documents=int(total_documents),
            messages_last_7_days=int(messages_last_7_days),
        )

    async def track(
        self,
        *,
        event_name: str,
        user_id: UUID | None = None,
        workspace_id: UUID | None = None,
        properties: dict[str, Any] | None = None,
    ) -> None:
        self.session.add(
            AnalyticsEvent(
                event_name=event_name,
                user_id=user_id,
                workspace_id=workspace_id,
                properties=properties or {},
            )
        )


class SearchService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.workspaces = WorkspaceService(session)
        self.projects = ProjectRepository(session)
        self.tasks = TaskRepository(session)

    async def search(
        self, workspace_id: UUID, user_id: UUID, query: str
    ) -> list[SearchResult]:
        await self.workspaces.require_member(workspace_id, user_id)
        results: list[SearchResult] = []
        for project in await self.projects.search(workspace_id, query):
            results.append(
                SearchResult(
                    type="project",
                    id=project.id,
                    title=project.name,
                    snippet=project.description or "",
                    project_id=project.id,
                )
            )
        project_ids = [
            p.id for p in await self.projects.list_by_workspace(workspace_id, limit=200)
        ]
        for task in await self.tasks.search(project_ids, query):
            results.append(
                SearchResult(
                    type="task",
                    id=task.id,
                    title=task.title,
                    snippet=(task.description or "")[:200],
                    project_id=task.project_id,
                )
            )
        agents = await AgentRepository(self.session).list_by_workspace(workspace_id)
        q = query.lower()
        for agent in agents:
            if q in agent.name.lower() or q in agent.title.lower():
                results.append(
                    SearchResult(
                        type="agent",
                        id=agent.id,
                        title=agent.name,
                        snippet=agent.title,
                    )
                )
        return results[:30]


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self.users = UserRepository(session)

    async def get(self, user_id: UUID) -> User:
        user = await self.users.get_by_id(user_id)
        if not user:
            raise NotFoundError("User")
        return user

    async def update(self, user_id: UUID, payload: UserUpdate) -> User:
        user = await self.get(user_id)
        return await self.users.update(user, payload.model_dump(exclude_unset=True))


class NotificationService:
    def __init__(self, session: AsyncSession) -> None:
        self.notifications = NotificationRepository(session)

    async def list(self, user_id: UUID, *, unread_only: bool = False) -> list[Notification]:
        return await self.notifications.list_for_user(user_id, unread_only=unread_only)

    async def mark_read(self, notification_id: UUID, user_id: UUID) -> Notification:
        note = await self.notifications.get_by_id(notification_id)
        if not note or note.user_id != user_id:
            raise NotFoundError("Notification")
        note.is_read = True
        await self.notifications.session.flush()
        return note

    async def mark_all_read(self, user_id: UUID) -> int:
        notes = await self.notifications.list_for_user(user_id, unread_only=True, limit=500)
        for note in notes:
            note.is_read = True
        await self.notifications.session.flush()
        return len(notes)


class BillingService:
    """Billing-ready architecture with Stripe hooks (no-op without keys)."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_subscription(self, user_id: UUID) -> Subscription:
        result = await self.session.execute(
            select(Subscription).where(Subscription.user_id == user_id)
        )
        sub = result.scalar_one_or_none()
        if not sub:
            sub = Subscription(user_id=user_id)
            self.session.add(sub)
            await self.session.flush()
            await self.session.refresh(sub)
        return sub

    async def create_checkout(
        self, user_id: UUID, plan: SubscriptionPlan, success_url: str, cancel_url: str
    ) -> dict[str, str]:
        from app.core.config import settings

        if not settings.STRIPE_SECRET_KEY:
            # Dev stub: upgrade immediately
            sub = await self.get_subscription(user_id)
            sub.plan = plan
            sub.status = SubscriptionStatus.ACTIVE
            await self.session.flush()
            return {
                "checkout_url": success_url,
                "mode": "stub",
                "message": "Stripe not configured; plan updated locally.",
            }
        # Stripe Checkout Session would be created here
        return {
            "checkout_url": success_url,
            "mode": "stripe",
            "message": "Configure Stripe price IDs to enable hosted checkout.",
        }
