"""Supabase Storage adapter with local filesystem fallback."""

from __future__ import annotations

import uuid
from pathlib import Path

import httpx
import structlog

from app.core.config import settings

logger = structlog.get_logger(__name__)

LOCAL_UPLOAD_ROOT = Path(__file__).resolve().parents[3] / "uploads"


class StorageService:
    def __init__(self) -> None:
        self.bucket = settings.SUPABASE_STORAGE_BUCKET
        LOCAL_UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)

    @property
    def supabase_configured(self) -> bool:
        return bool(
            settings.SUPABASE_URL and settings.SUPABASE_SERVICE_ROLE_KEY
        )

    async def upload(
        self,
        *,
        data: bytes,
        filename: str,
        content_type: str,
        folder: str = "projects",
    ) -> str:
        object_path = f"{folder}/{uuid.uuid4().hex}_{filename}"
        if self.supabase_configured:
            url = (
                f"{settings.SUPABASE_URL.rstrip('/')}/storage/v1/object/"
                f"{self.bucket}/{object_path}"
            )
            headers = {
                "Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}",
                "Content-Type": content_type or "application/octet-stream",
                "x-upsert": "true",
            }
            async with httpx.AsyncClient(timeout=60) as client:
                response = await client.post(url, content=data, headers=headers)
                response.raise_for_status()
            return object_path

        dest = LOCAL_UPLOAD_ROOT / object_path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        logger.info("stored_locally", path=str(dest))
        return object_path

    async def download(self, storage_path: str) -> bytes:
        if self.supabase_configured:
            url = (
                f"{settings.SUPABASE_URL.rstrip('/')}/storage/v1/object/"
                f"{self.bucket}/{storage_path}"
            )
            headers = {
                "Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}",
            }
            async with httpx.AsyncClient(timeout=60) as client:
                response = await client.get(url, headers=headers)
                response.raise_for_status()
                return response.content

        path = LOCAL_UPLOAD_ROOT / storage_path
        return path.read_bytes()

    def public_url(self, storage_path: str) -> str:
        if self.supabase_configured:
            return (
                f"{settings.SUPABASE_URL.rstrip('/')}/storage/v1/object/public/"
                f"{self.bucket}/{storage_path}"
            )
        return f"/local-uploads/{storage_path}"
