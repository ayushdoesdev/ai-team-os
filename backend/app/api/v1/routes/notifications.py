"""Notification routes."""

from uuid import UUID

from fastapi import APIRouter, Query

from app.core.deps import CurrentUserId, DbSession
from app.core.exceptions import AppError, http_error
from app.domain.schemas import MessageOut, NotificationResponse
from app.services import NotificationService

router = APIRouter()


@router.get("", response_model=list[NotificationResponse])
async def list_notifications(
    unread_only: bool = Query(False),
    user_id: CurrentUserId = None,  # type: ignore[assignment]
    db: DbSession = None,  # type: ignore[assignment]
) -> list[NotificationResponse]:
    items = await NotificationService(db).list(user_id, unread_only=unread_only)
    return [NotificationResponse.model_validate(n) for n in items]


@router.post("/{notification_id}/read", response_model=NotificationResponse)
async def mark_read(
    notification_id: UUID, user_id: CurrentUserId, db: DbSession
) -> NotificationResponse:
    try:
        note = await NotificationService(db).mark_read(notification_id, user_id)
    except AppError as exc:
        raise http_error(404, exc.message) from exc
    return NotificationResponse.model_validate(note)


@router.post("/read-all", response_model=MessageOut)
async def mark_all_read(user_id: CurrentUserId, db: DbSession) -> MessageOut:
    count = await NotificationService(db).mark_all_read(user_id)
    return MessageOut(message=f"Marked {count} notifications as read.")
