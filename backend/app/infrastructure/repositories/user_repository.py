"""User repository."""

from __future__ import annotations

from typing import Optional
from uuid import UUID

from sqlalchemy import select

from app.infrastructure.database.models import User
from app.infrastructure.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    model = User

    async def get_by_email(self, email: str) -> Optional[User]:
        result = await self.session.execute(
            select(User).where(User.email == email.lower())
        )
        return result.scalar_one_or_none()

    async def get_by_supabase_id(self, supabase_id: str) -> Optional[User]:
        result = await self.session.execute(
            select(User).where(User.supabase_id == supabase_id)
        )
        return result.scalar_one_or_none()

    async def search(self, query: str, *, limit: int = 20) -> list[User]:
        pattern = f"%{query}%"
        result = await self.session.execute(
            select(User)
            .where((User.email.ilike(pattern)) | (User.full_name.ilike(pattern)))
            .limit(limit)
        )
        return list(result.scalars().all())
