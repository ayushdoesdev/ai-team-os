"""Chat routes."""

from uuid import UUID

from fastapi import APIRouter, Query, status

from app.core.deps import CurrentUserId, DbSession
from app.core.exceptions import AppError, http_error
from app.domain.schemas import (
    ChatResponse,
    ConversationCreate,
    ConversationResponse,
    MessageCreate,
    MessageResponse,
)
from app.services import ChatService

router = APIRouter()


def _err(exc: AppError) -> None:
    code = 403 if exc.code == "forbidden" else 404 if exc.code == "not_found" else 400
    raise http_error(code, exc.message) from exc


@router.get("/conversations", response_model=list[ConversationResponse])
async def list_conversations(
    workspace_id: UUID = Query(...),
    user_id: CurrentUserId = None,  # type: ignore[assignment]
    db: DbSession = None,  # type: ignore[assignment]
) -> list[ConversationResponse]:
    try:
        items = await ChatService(db).list_conversations(workspace_id, user_id)
    except AppError as exc:
        _err(exc)
    return [ConversationResponse.model_validate(c) for c in items]


@router.post(
    "/conversations",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_conversation(
    payload: ConversationCreate,
    workspace_id: UUID = Query(...),
    user_id: CurrentUserId = None,  # type: ignore[assignment]
    db: DbSession = None,  # type: ignore[assignment]
) -> ConversationResponse:
    try:
        conversation = await ChatService(db).create_conversation(
            workspace_id, user_id, payload
        )
    except AppError as exc:
        _err(exc)
    return ConversationResponse.model_validate(conversation)


@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=list[MessageResponse],
)
async def list_messages(
    conversation_id: UUID, user_id: CurrentUserId, db: DbSession
) -> list[MessageResponse]:
    try:
        items = await ChatService(db).get_messages(conversation_id, user_id)
    except AppError as exc:
        _err(exc)
    return [MessageResponse.model_validate(m) for m in items]


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=ChatResponse,
)
async def send_message(
    conversation_id: UUID,
    payload: MessageCreate,
    user_id: CurrentUserId,
    db: DbSession,
) -> ChatResponse:
    try:
        result = await ChatService(db).send_message(conversation_id, user_id, payload)
    except AppError as exc:
        _err(exc)
    return ChatResponse(
        user_message=MessageResponse.model_validate(result["user_message"]),
        assistant_messages=[
            MessageResponse.model_validate(m) for m in result["assistant_messages"]
        ],
        citations=result["citations"],
    )
