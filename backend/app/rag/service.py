"""RAG pipeline: parse, chunk, embed, retrieve."""

from __future__ import annotations

import io
import re
from dataclasses import dataclass
from typing import Any, Optional
from uuid import UUID

import structlog
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.runtime import OpenAIClient
from app.core.config import settings
from app.domain.enums import DocumentStatus
from app.infrastructure.database.models import Document, DocumentChunk
from app.infrastructure.repositories.task_repository import ChunkRepository, DocumentRepository

logger = structlog.get_logger(__name__)


@dataclass
class RetrievedChunk:
    chunk_id: UUID
    document_id: UUID
    filename: str
    content: str
    score: float
    chunk_index: int


class DocumentParser:
    """Extract plain text from uploaded files."""

    def parse(self, data: bytes, filename: str, content_type: str = "") -> str:
        name = filename.lower()
        if name.endswith(".pdf") or "pdf" in content_type:
            return self._parse_pdf(data)
        if name.endswith(".docx") or "wordprocessingml" in content_type:
            return self._parse_docx(data)
        if name.endswith((".md", ".markdown", ".txt", ".text", ".csv", ".json", ".yml", ".yaml")):
            return data.decode("utf-8", errors="replace")
        # Fallback: try utf-8
        try:
            return data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError(f"Unsupported file type: {filename}") from exc

    def _parse_pdf(self, data: bytes) -> str:
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n\n".join(pages)

    def _parse_docx(self, data: bytes) -> str:
        from docx import Document as DocxDocument

        doc = DocxDocument(io.BytesIO(data))
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


class TextChunker:
    def __init__(
        self,
        chunk_size: int | None = None,
        overlap: int | None = None,
    ) -> None:
        self.chunk_size = chunk_size or settings.CHUNK_SIZE
        self.overlap = overlap or settings.CHUNK_OVERLAP

    def chunk(self, text: str) -> list[str]:
        cleaned = re.sub(r"\n{3,}", "\n\n", text.strip())
        if not cleaned:
            return []
        # Prefer paragraph splits, then window
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", cleaned) if p.strip()]
        chunks: list[str] = []
        current = ""
        for para in paragraphs:
            if len(current) + len(para) + 1 <= self.chunk_size:
                current = f"{current}\n\n{para}".strip()
            else:
                if current:
                    chunks.append(current)
                if len(para) <= self.chunk_size:
                    current = para
                else:
                    chunks.extend(self._window(para))
                    current = ""
        if current:
            chunks.append(current)
        return chunks or self._window(cleaned)

    def _window(self, text: str) -> list[str]:
        chunks: list[str] = []
        start = 0
        while start < len(text):
            end = min(start + self.chunk_size, len(text))
            chunks.append(text[start:end].strip())
            if end >= len(text):
                break
            start = max(end - self.overlap, start + 1)
        return [c for c in chunks if c]


class RAGService:
    def __init__(
        self,
        session: AsyncSession,
        openai: OpenAIClient | None = None,
    ) -> None:
        self.session = session
        self.openai = openai or OpenAIClient()
        self.parser = DocumentParser()
        self.chunker = TextChunker()
        self.documents = DocumentRepository(session)
        self.chunks = ChunkRepository(session)

    async def ingest_bytes(
        self,
        document: Document,
        data: bytes,
    ) -> Document:
        document.status = DocumentStatus.PROCESSING
        await self.session.flush()
        try:
            text_content = self.parser.parse(data, document.filename, document.content_type)
            pieces = self.chunker.chunk(text_content)
            embeddings = await self.openai.embed(pieces)
            await self.chunks.delete_by_document(document.id)
            for idx, (piece, embedding) in enumerate(zip(pieces, embeddings, strict=True)):
                chunk = DocumentChunk(
                    document_id=document.id,
                    project_id=document.project_id,
                    chunk_index=idx,
                    content=piece,
                    token_count=max(1, len(piece.split())),
                    embedding=embedding,
                    meta={"filename": document.filename},
                )
                self.session.add(chunk)
            document.status = DocumentStatus.READY
            document.error_message = None
            document.meta = {
                **(document.meta or {}),
                "chunk_count": len(pieces),
                "char_count": len(text_content),
            }
        except Exception as exc:  # noqa: BLE001
            logger.exception("rag_ingest_failed", document_id=str(document.id))
            document.status = DocumentStatus.FAILED
            document.error_message = str(exc)
        await self.session.flush()
        await self.session.refresh(document)
        return document

    async def ingest_text(
        self,
        document: Document,
        text_content: str,
    ) -> Document:
        return await self.ingest_bytes(
            document,
            text_content.encode("utf-8"),
        )

    async def retrieve(
        self,
        project_id: UUID,
        query: str,
        *,
        top_k: int | None = None,
    ) -> list[RetrievedChunk]:
        top_k = top_k or settings.RAG_TOP_K
        query_embedding = (await self.openai.embed([query]))[0]

        # Cosine distance with pgvector; fall back to recent chunks if extension unavailable
        try:
            embedding_literal = "[" + ",".join(str(float(x)) for x in query_embedding) + "]"
            sql = text(
                """
                SELECT
                    c.id,
                    c.document_id,
                    c.content,
                    c.chunk_index,
                    d.filename,
                    1 - (c.embedding <=> CAST(:embedding AS vector)) AS score
                FROM document_chunks c
                JOIN documents d ON d.id = c.document_id
                WHERE c.project_id = :project_id
                  AND c.embedding IS NOT NULL
                  AND d.status = 'ready'
                ORDER BY c.embedding <=> CAST(:embedding AS vector)
                LIMIT :top_k
                """
            )
            result = await self.session.execute(
                sql,
                {
                    "embedding": embedding_literal,
                    "project_id": str(project_id),
                    "top_k": top_k,
                },
            )
            rows = result.fetchall()
            return [
                RetrievedChunk(
                    chunk_id=row.id,
                    document_id=row.document_id,
                    filename=row.filename,
                    content=row.content,
                    score=float(row.score or 0),
                    chunk_index=row.chunk_index,
                )
                for row in rows
            ]
        except Exception as exc:  # noqa: BLE001
            logger.warning("pgvector_retrieve_failed", error=str(exc))
            result = await self.session.execute(
                select(DocumentChunk, Document.filename)
                .join(Document, Document.id == DocumentChunk.document_id)
                .where(DocumentChunk.project_id == project_id)
                .order_by(DocumentChunk.created_at.desc())
                .limit(top_k)
            )
            return [
                RetrievedChunk(
                    chunk_id=chunk.id,
                    document_id=chunk.document_id,
                    filename=filename,
                    content=chunk.content,
                    score=0.0,
                    chunk_index=chunk.chunk_index,
                )
                for chunk, filename in result.all()
            ]

    def format_context(self, chunks: list[RetrievedChunk]) -> str:
        if not chunks:
            return ""
        blocks: list[str] = []
        for i, chunk in enumerate(chunks, start=1):
            blocks.append(
                f"[{i}] ({chunk.filename} #{chunk.chunk_index}, score={chunk.score:.3f})\n"
                f"{chunk.content}"
            )
        return "\n\n".join(blocks)

    def citations(self, chunks: list[RetrievedChunk]) -> list[dict[str, Any]]:
        return [
            {
                "chunk_id": str(c.chunk_id),
                "document_id": str(c.document_id),
                "filename": c.filename,
                "chunk_index": c.chunk_index,
                "score": c.score,
                "snippet": c.content[:240],
            }
            for c in chunks
        ]
