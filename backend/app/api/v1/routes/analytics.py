"""Analytics routes."""

from uuid import UUID

from fastapi import APIRouter, Query

from app.core.deps import CurrentUserId, DbSession
from app.core.exceptions import AppError, http_error
from app.domain.schemas import AnalyticsSummary
from app.services import AnalyticsService

router = APIRouter()


@router.get("/summary", response_model=AnalyticsSummary)
async def analytics_summary(
    workspace_id: UUID = Query(...),
    user_id: CurrentUserId = None,  # type: ignore[assignment]
    db: DbSession = None,  # type: ignore[assignment]
) -> AnalyticsSummary:
    try:
        return await AnalyticsService(db).summary(workspace_id, user_id)
    except AppError as exc:
        code = 403 if exc.code == "forbidden" else 404
        raise http_error(code, exc.message) from exc
