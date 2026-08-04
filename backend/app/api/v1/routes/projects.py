"""Project routes."""

from uuid import UUID

from fastapi import APIRouter, Query, status

from app.core.deps import CurrentUserId, DbSession
from app.core.exceptions import AppError, http_error
from app.domain.schemas import ProjectCreate, ProjectResponse, ProjectUpdate
from app.services import ProjectService

router = APIRouter()


def _map_error(exc: AppError) -> None:
    code = 403 if exc.code == "forbidden" else 404 if exc.code == "not_found" else 400
    raise http_error(code, exc.message) from exc


@router.get("", response_model=list[ProjectResponse])
async def list_projects(
    workspace_id: UUID = Query(...),
    user_id: CurrentUserId = None,  # type: ignore[assignment]
    db: DbSession = None,  # type: ignore[assignment]
) -> list[ProjectResponse]:
    try:
        items = await ProjectService(db).list(workspace_id, user_id)
    except AppError as exc:
        _map_error(exc)
    return [ProjectResponse.model_validate(p) for p in items]


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    payload: ProjectCreate,
    workspace_id: UUID = Query(...),
    user_id: CurrentUserId = None,  # type: ignore[assignment]
    db: DbSession = None,  # type: ignore[assignment]
) -> ProjectResponse:
    try:
        project = await ProjectService(db).create(workspace_id, user_id, payload)
    except AppError as exc:
        _map_error(exc)
    return ProjectResponse.model_validate(project)


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: UUID, user_id: CurrentUserId, db: DbSession
) -> ProjectResponse:
    try:
        project = await ProjectService(db).get(project_id, user_id)
    except AppError as exc:
        _map_error(exc)
    return ProjectResponse.model_validate(project)


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: UUID, payload: ProjectUpdate, user_id: CurrentUserId, db: DbSession
) -> ProjectResponse:
    try:
        project = await ProjectService(db).update(project_id, user_id, payload)
    except AppError as exc:
        _map_error(exc)
    return ProjectResponse.model_validate(project)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: UUID, user_id: CurrentUserId, db: DbSession
) -> None:
    try:
        await ProjectService(db).delete(project_id, user_id)
    except AppError as exc:
        _map_error(exc)
