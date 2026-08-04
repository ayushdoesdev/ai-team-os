"""Search routes."""

from uuid import UUID

from fastapi import APIRouter, Query

from app.core.deps import CurrentUserId, DbSession
from app.core.exceptions import AppError, http_error
from app.domain.schemas import SearchResponse
from app.services import SearchService

router = APIRouter()


@router.get("", response_model=SearchResponse)
async def search(
    q: str = Query(..., min_length=1),
    workspace_id: UUID = Query(...),
    user_id: CurrentUserId = None,  # type: ignore[assignment]
    db: DbSession = None,  # type: ignore[assignment]
) -> SearchResponse:
    try:
        results = await SearchService(db).search(workspace_id, user_id, q)
    except AppError as exc:
        code = 403 if exc.code == "forbidden" else 404
        raise http_error(code, exc.message) from exc
    return SearchResponse(results=results, query=q, total=len(results))
