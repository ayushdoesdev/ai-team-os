"""Task, agent, conversation, document repositories."""

from __future__ import annotations

from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.domain.enums import TaskStatus
from app.infrastructure.database.models import (
    AIEmployee,
    Conversation,
    Document,
    DocumentChunk,
    Message,
    Notification,
    Task,
)
from app.infrastructure.repositories.base import BaseRepository


class TaskRepository(BaseRepository[Task]):
    model = Task

    async def list_by_project(self, project_id: UUID) -> list[Task]:
        result = await self.session.execute(
            select(Task)
            .where(Task.project_id == project_id)
            .order_by(Task.status, Task.position, Task.created_at)
        )
        return list(result.scalars().all())

    async def list_by_status(self, project_id: UUID, status: TaskStatus) -> list[Task]:
        result = await self.session.execute(
            select(Task)
            .where(Task.project_id == project_id, Task.status == status)
            .order_by(Task.position)
        )
        return list(result.scalars().all())

    async def search(self, project_ids: list[UUID], query: str) -> list[Task]:
        if not project_ids:
            return []
        pattern = f"%{query}%"
        result = await self.session.execute(
            select(Task)
            .where(
                Task.project_id.in_(project_ids),
                (Task.title.ilike(pattern)) | (Task.description.ilike(pattern)),
            )
            .limit(20)
        )
        return list(result.scalars().all())


class AgentRepository(BaseRepository[AIEmployee]):
    model = AIEmployee

    async def list_by_workspace(self, workspace_id: UUID) -> list[AIEmployee]:
        result = await self.session.execute(
            select(AIEmployee)
            .where(AIEmployee.workspace_id == workspace_id)
            .order_by(AIEmployee.created_at)
        )
        return list(result.scalars().all())


class ConversationRepository(BaseRepository[Conversation]):
    model = Conversation

    async def list_by_workspace(
        self, workspace_id: UUID, *, limit: int = 50
    ) -> list[Conversation]:
        result = await self.session.execute(
            select(Conversation)
            .where(Conversation.workspace_id == workspace_id)
            .order_by(Conversation.updated_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_with_messages(self, conversation_id: UUID) -> Optional[Conversation]:
        result = await self.session.execute(
            select(Conversation)
            .options(selectinload(Conversation.messages))
            .where(Conversation.id == conversation_id)
        )
        return result.scalar_one_or_none()


class MessageRepository(BaseRepository[Message]):
    model = Message

    async def list_by_conversation(
        self, conversation_id: UUID, *, limit: int = 200
    ) -> list[Message]:
        result = await self.session.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at)
            .limit(limit)
        )
        return list(result.scalars().all())


class DocumentRepository(BaseRepository[Document]):
    model = Document

    async def list_by_project(self, project_id: UUID) -> list[Document]:
        result = await self.session.execute(
            select(Document)
            .where(Document.project_id == project_id)
            .order_by(Document.created_at.desc())
        )
        return list(result.scalars().all())


class ChunkRepository(BaseRepository[DocumentChunk]):
    model = DocumentChunk

    async def delete_by_document(self, document_id: UUID) -> None:
        result = await self.session.execute(
            select(DocumentChunk).where(DocumentChunk.document_id == document_id)
        )
        for chunk in result.scalars().all():
            await self.session.delete(chunk)
        await self.session.flush()


class NotificationRepository(BaseRepository[Notification]):
    model = Notification

    async def list_for_user(
        self, user_id: UUID, *, unread_only: bool = False, limit: int = 50
    ) -> list[Notification]:
        stmt = select(Notification).where(Notification.user_id == user_id)
        if unread_only:
            stmt = stmt.where(Notification.is_read.is_(False))
        stmt = stmt.order_by(Notification.created_at.desc()).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
