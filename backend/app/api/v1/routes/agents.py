"""AI employee routes."""

from uuid import UUID

from fastapi import APIRouter, Query, status

from app.core.deps import CurrentUserId, DbSession
from app.core.exceptions import AppError, http_error
from app.domain.schemas import AgentCreate, AgentResponse, AgentUpdate
from app.services import AgentService

router = APIRouter()


def _err(exc: AppError) -> None:
    code = 403 if exc.code == "forbidden" else 404 if exc.code == "not_found" else 400
    raise http_error(code, exc.message) from exc


@router.get("", response_model=list[AgentResponse])
async def list_agents(
    workspace_id: UUID = Query(...),
    user_id: CurrentUserId = None,  # type: ignore[assignment]
    db: DbSession = None,  # type: ignore[assignment]
) -> list[AgentResponse]:
    try:
        items = await AgentService(db).list(workspace_id, user_id)
    except AppError as exc:
        _err(exc)
    return [AgentResponse.model_validate(a) for a in items]


@router.post("", response_model=AgentResponse, status_code=status.HTTP_201_CREATED)
async def create_agent(
    payload: AgentCreate,
    workspace_id: UUID = Query(...),
    user_id: CurrentUserId = None,  # type: ignore[assignment]
    db: DbSession = None,  # type: ignore[assignment]
) -> AgentResponse:
    try:
        agent = await AgentService(db).create(workspace_id, user_id, payload)
    except AppError as exc:
        _err(exc)
    return AgentResponse.model_validate(agent)


@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(
    agent_id: UUID, user_id: CurrentUserId, db: DbSession
) -> AgentResponse:
    try:
        agent = await AgentService(db).get(agent_id, user_id)
    except AppError as exc:
        _err(exc)
    return AgentResponse.model_validate(agent)


@router.patch("/{agent_id}", response_model=AgentResponse)
async def update_agent(
    agent_id: UUID, payload: AgentUpdate, user_id: CurrentUserId, db: DbSession
) -> AgentResponse:
    try:
        agent = await AgentService(db).update(agent_id, user_id, payload)
    except AppError as exc:
        _err(exc)
    return AgentResponse.model_validate(agent)
