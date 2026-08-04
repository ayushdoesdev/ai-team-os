"""Task routes."""

from uuid import UUID

from fastapi import APIRouter, Query, status

from app.core.deps import CurrentUserId, DbSession
from app.core.exceptions import AppError, http_error
from app.domain.schemas import TaskCreate, TaskMove, TaskResponse, TaskUpdate
from app.services import TaskService

router = APIRouter()


def _err(exc: AppError) -> None:
    code = 403 if exc.code == "forbidden" else 404 if exc.code == "not_found" else 400
    raise http_error(code, exc.message) from exc


@router.get("", response_model=list[TaskResponse])
async def list_tasks(
    project_id: UUID = Query(...),
    user_id: CurrentUserId = None,  # type: ignore[assignment]
    db: DbSession = None,  # type: ignore[assignment]
) -> list[TaskResponse]:
    try:
        items = await TaskService(db).list(project_id, user_id)
    except AppError as exc:
        _err(exc)
    return [TaskResponse.model_validate(t) for t in items]


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    payload: TaskCreate,
    project_id: UUID = Query(...),
    user_id: CurrentUserId = None,  # type: ignore[assignment]
    db: DbSession = None,  # type: ignore[assignment]
) -> TaskResponse:
    try:
        task = await TaskService(db).create(project_id, user_id, payload)
    except AppError as exc:
        _err(exc)
    return TaskResponse.model_validate(task)


@router.patch("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: UUID, payload: TaskUpdate, user_id: CurrentUserId, db: DbSession
) -> TaskResponse:
    try:
        task = await TaskService(db).update(task_id, user_id, payload)
    except AppError as exc:
        _err(exc)
    return TaskResponse.model_validate(task)


@router.post("/{task_id}/move", response_model=TaskResponse)
async def move_task(
    task_id: UUID, payload: TaskMove, user_id: CurrentUserId, db: DbSession
) -> TaskResponse:
    try:
        task = await TaskService(db).move(task_id, user_id, payload)
    except AppError as exc:
        _err(exc)
    return TaskResponse.model_validate(task)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: UUID, user_id: CurrentUserId, db: DbSession
) -> None:
    try:
        await TaskService(db).delete(task_id, user_id)
    except AppError as exc:
        _err(exc)
