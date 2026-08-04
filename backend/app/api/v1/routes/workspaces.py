"""Workspace routes."""

from uuid import UUID

from fastapi import APIRouter, status

from app.core.deps import CurrentUserId, DbSession
from app.core.exceptions import AppError, http_error
from app.domain.schemas import WorkspaceCreate, WorkspaceResponse
from app.infrastructure.repositories.user_repository import UserRepository
from app.services import WorkspaceService

router = APIRouter()


@router.get("", response_model=list[WorkspaceResponse])
async def list_workspaces(
    user_id: CurrentUserId, db: DbSession
) -> list[WorkspaceResponse]:
    items = await WorkspaceService(db).list_for_user(user_id)
    return [WorkspaceResponse.model_validate(w) for w in items]


@router.post("", response_model=WorkspaceResponse, status_code=status.HTTP_201_CREATED)
async def create_workspace(
    payload: WorkspaceCreate, user_id: CurrentUserId, db: DbSession
) -> WorkspaceResponse:
    user = await UserRepository(db).get_by_id(user_id)
    assert user is not None
    workspace = await WorkspaceService(db).create_for_owner(user, payload)
    return WorkspaceResponse.model_validate(workspace)


@router.get("/{workspace_id}", response_model=WorkspaceResponse)
async def get_workspace(
    workspace_id: UUID, user_id: CurrentUserId, db: DbSession
) -> WorkspaceResponse:
    try:
        workspace = await WorkspaceService(db).get(workspace_id, user_id)
    except AppError as exc:
        raise http_error(403 if exc.code == "forbidden" else 404, exc.message) from exc
    return WorkspaceResponse.model_validate(workspace)
