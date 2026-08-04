"""Security helpers: JWT, password hashing, auth dependencies."""

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from fastapi import Depends, Header
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import unauthorized
from app.infrastructure.database.session import get_db

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_access_token(
    subject: str | UUID,
    *,
    extra: dict[str, Any] | None = None,
    expires_minutes: int | None = None,
) -> str:
    expire = datetime.now(UTC) + timedelta(
        minutes=expires_minutes or settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    payload: dict[str, Any] = {"sub": str(subject), "exp": expire}
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_token(token: str) -> dict[str, Any]:
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except JWTError as exc:
        raise unauthorized() from exc


async def get_current_user_id(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> UUID:
    """Extract user id from Bearer token (local JWT or Supabase JWT)."""
    from app.infrastructure.repositories.user_repository import UserRepository

    if not authorization or not authorization.lower().startswith("bearer "):
        raise unauthorized()

    token = authorization.split(" ", 1)[1].strip()

    # Prefer local JWT; fall back to Supabase JWT when configured
    try:
        payload = decode_token(token)
        user_id = UUID(payload["sub"])
    except Exception:
        if not settings.SUPABASE_JWT_SECRET:
            raise unauthorized()
        try:
            payload = jwt.decode(
                token,
                settings.SUPABASE_JWT_SECRET,
                algorithms=["HS256"],
                audience="authenticated",
            )
            user_id = UUID(payload["sub"])
        except (JWTError, KeyError, ValueError) as exc:
            raise unauthorized() from exc

    repo = UserRepository(db)
    user = await repo.get_by_id(user_id)
    if user is None or not user.is_active:
        raise unauthorized("User inactive or not found")
    return user_id
