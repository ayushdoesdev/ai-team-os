"""Document upload routes."""

from uuid import UUID

from fastapi import APIRouter, File, Query, UploadFile, status

from app.core.deps import CurrentUserId, DbSession
from app.core.exceptions import AppError, http_error
from app.domain.schemas import DocumentResponse
from app.services import DocumentService

router = APIRouter()


def _err(exc: AppError) -> None:
    code = 403 if exc.code == "forbidden" else 404 if exc.code == "not_found" else 400
    raise http_error(code, exc.message) from exc


@router.get("", response_model=list[DocumentResponse])
async def list_documents(
    project_id: UUID = Query(...),
    user_id: CurrentUserId = None,  # type: ignore[assignment]
    db: DbSession = None,  # type: ignore[assignment]
) -> list[DocumentResponse]:
    try:
        items = await DocumentService(db).list(project_id, user_id)
    except AppError as exc:
        _err(exc)
    return [DocumentResponse.model_validate(d) for d in items]


@router.post("", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    project_id: UUID = Query(...),
    file: UploadFile = File(...),
    user_id: CurrentUserId = None,  # type: ignore[assignment]
    db: DbSession = None,  # type: ignore[assignment]
) -> DocumentResponse:
    data = await file.read()
    try:
        document = await DocumentService(db).upload(
            project_id,
            user_id,
            filename=file.filename or "upload.bin",
            content_type=file.content_type or "application/octet-stream",
            data=data,
        )
    except AppError as exc:
        _err(exc)
    return DocumentResponse.model_validate(document)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: UUID, user_id: CurrentUserId, db: DbSession
) -> None:
    try:
        await DocumentService(db).delete(document_id, user_id)
    except AppError as exc:
        _err(exc)
