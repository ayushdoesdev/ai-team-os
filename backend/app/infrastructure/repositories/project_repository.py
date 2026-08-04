"""Workspace and project repositories."""

from __future__ import annotations

from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.infrastructure.database.models import Project, Workspace, WorkspaceMember
from app.infrastructure.repositories.base import BaseRepository


class WorkspaceRepository(BaseRepository[Workspace]):
    model = Workspace

    async def get_by_slug(self, slug: str) -> Optional[Workspace]:
        result = await self.session.execute(
            select(Workspace).where(Workspace.slug == slug)
        )
        return result.scalar_one_or_none()

    async def list_for_user(self, user_id: UUID) -> list[Workspace]:
        result = await self.session.execute(
            select(Workspace)
            .join(WorkspaceMember)
            .where(WorkspaceMember.user_id == user_id)
            .order_by(Workspace.created_at.desc())
        )
        return list(result.scalars().unique().all())

    async def get_membership(
        self, workspace_id: UUID, user_id: UUID
    ) -> Optional[WorkspaceMember]:
        result = await self.session.execute(
            select(WorkspaceMember).where(
                WorkspaceMember.workspace_id == workspace_id,
                WorkspaceMember.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()


class ProjectRepository(BaseRepository[Project]):
    model = Project

    async def list_by_workspace(
        self, workspace_id: UUID, *, offset: int = 0, limit: int = 50
    ) -> list[Project]:
        result = await self.session.execute(
            select(Project)
            .where(Project.workspace_id == workspace_id)
            .order_by(Project.updated_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def search(self, workspace_id: UUID, query: str) -> list[Project]:
        pattern = f"%{query}%"
        result = await self.session.execute(
            select(Project)
            .where(
                Project.workspace_id == workspace_id,
                (Project.name.ilike(pattern)) | (Project.description.ilike(pattern)),
            )
            .limit(20)
        )
        return list(result.scalars().all())

    async def get_with_tasks(self, project_id: UUID) -> Optional[Project]:
        result = await self.session.execute(
            select(Project)
            .options(selectinload(Project.tasks))
            .where(Project.id == project_id)
        )
        return result.scalar_one_or_none()
