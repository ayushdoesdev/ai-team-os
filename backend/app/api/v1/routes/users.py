"""User routes."""

from fastapi import APIRouter

from app.core.deps import CurrentUserId, DbSession
from app.domain.schemas import UserResponse, UserUpdate
from app.services import UserService

router = APIRouter()


@router.get("/me", response_model=UserResponse)
async def me(user_id: CurrentUserId, db: DbSession) -> UserResponse:
    user = await UserService(db).get(user_id)
    return UserResponse.model_validate(user)


@router.patch("/me", response_model=UserResponse)
async def update_me(
    payload: UserUpdate, user_id: CurrentUserId, db: DbSession
) -> UserResponse:
    user = await UserService(db).update(user_id, payload)
    return UserResponse.model_validate(user)
