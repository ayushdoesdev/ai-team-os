"""GitHub integration routes."""

from uuid import UUID, uuid4

from fastapi import APIRouter, Query
from sqlalchemy import select

from app.core.deps import CurrentUserId, DbSession
from app.core.exceptions import http_error
from app.domain.schemas import GitHubConnectResponse, GitHubRepoImport, MessageOut
from app.infrastructure.database.models import GitHubConnection
from app.infrastructure.github.client import GitHubService
from app.services import DocumentService

router = APIRouter()


@router.get("/connect", response_model=GitHubConnectResponse)
async def connect_github(
    redirect_uri: str = Query(...),
    user_id: CurrentUserId = None,  # type: ignore[assignment]
) -> GitHubConnectResponse:
    _ = user_id
    service = GitHubService()
    if not service.is_configured:
        raise http_error(
            400,
            "GitHub OAuth is not configured. Set GITHUB_CLIENT_ID and GITHUB_CLIENT_SECRET.",
        )
    state = str(uuid4())
    return GitHubConnectResponse(
        authorize_url=service.authorize_url(state, redirect_uri)
    )


@router.post("/callback")
async def github_callback(
    code: str = Query(...),
    redirect_uri: str = Query(...),
    user_id: CurrentUserId = None,  # type: ignore[assignment]
    db: DbSession = None,  # type: ignore[assignment]
) -> dict:
    service = GitHubService()
    data = await service.exchange_code(code, redirect_uri)
    result = await db.execute(
        select(GitHubConnection).where(GitHubConnection.user_id == user_id)
    )
    existing = result.scalar_one_or_none()
    if existing:
        existing.access_token = data["access_token"]
        existing.username = data["username"]
        existing.github_user_id = data["github_user_id"]
        existing.avatar_url = data.get("avatar_url")
        existing.scopes = data.get("scopes") or []
    else:
        db.add(
            GitHubConnection(
                user_id=user_id,
                access_token=data["access_token"],
                username=data["username"],
                github_user_id=data["github_user_id"],
                avatar_url=data.get("avatar_url"),
                scopes=data.get("scopes") or [],
            )
        )
    await db.flush()
    return {"username": data["username"], "avatar_url": data.get("avatar_url")}


@router.get("/repos")
async def list_repos(user_id: CurrentUserId, db: DbSession) -> list[dict]:
    result = await db.execute(
        select(GitHubConnection).where(GitHubConnection.user_id == user_id)
    )
    conn = result.scalar_one_or_none()
    if not conn:
        raise http_error(400, "GitHub is not connected for this user.")
    return await GitHubService().list_repos(conn.access_token)


@router.post("/import-docs", response_model=MessageOut)
async def import_docs(
    payload: GitHubRepoImport, user_id: CurrentUserId, db: DbSession
) -> MessageOut:
    result = await db.execute(
        select(GitHubConnection).where(GitHubConnection.user_id == user_id)
    )
    conn = result.scalar_one_or_none()
    if not conn:
        raise http_error(400, "GitHub is not connected for this user.")
    docs = await GitHubService().fetch_docs(
        conn.access_token,
        payload.owner,
        payload.repo,
        path=payload.path,
        branch=payload.branch,
    )
    service = DocumentService(db)
    imported = 0
    for doc in docs:
        content = doc["content"].encode("utf-8")
        await service.upload(
            payload.project_id,
            user_id,
            filename=doc["filename"],
            content_type="text/markdown",
            data=content,
            source=f"github:{payload.owner}/{payload.repo}",
        )
        imported += 1
    return MessageOut(message=f"Imported {imported} documentation files into RAG.")
