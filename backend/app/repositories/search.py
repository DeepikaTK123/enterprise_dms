import math
from uuid import UUID

from sqlalchemy import func, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.core.phase3_constants import SearchMode
from app.models.document import Document
from app.models.document_embedding import DocumentEmbedding


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    if len(left) != len(right) or not left:
        return 0.0
    dot = sum(a * b for a, b in zip(left, right, strict=True))
    left_mag = math.sqrt(sum(a * a for a in left))
    right_mag = math.sqrt(sum(b * b for b in right))
    if left_mag == 0 or right_mag == 0:
        return 0.0
    return dot / (left_mag * right_mag)


class SearchRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def _accessible_filter(self, user_id: UUID, shared_document_ids: list[UUID], is_admin: bool):
        if is_admin:
            return None
        return or_(
            Document.owner_id == user_id,
            Document.id.in_(shared_document_ids) if shared_document_ids else False,
        )

    async def keyword_search(
        self,
        query_text: str,
        *,
        user_id: UUID,
        is_admin: bool,
        shared_document_ids: list[UUID],
        folder_id: UUID | None = None,
        mime_type: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[tuple[Document, float]], int]:
        pattern = f"%{query_text}%"
        base = (
            select(Document)
            .options(joinedload(Document.current_version), joinedload(Document.folder))
            .where(Document.deleted_at.is_(None))
            .where(
                or_(
                    Document.title.ilike(pattern),
                    Document.description.ilike(pattern),
                )
            )
        )
        count_query = (
            select(func.count())
            .select_from(Document)
            .where(Document.deleted_at.is_(None))
            .where(
                or_(
                    Document.title.ilike(pattern),
                    Document.description.ilike(pattern),
                )
            )
        )

        access_filter = self._accessible_filter(user_id, shared_document_ids, is_admin)
        if access_filter is not None:
            base = base.where(access_filter)
            count_query = count_query.where(access_filter)
        if folder_id:
            base = base.where(Document.folder_id == folder_id)
            count_query = count_query.where(Document.folder_id == folder_id)
        if mime_type:
            base = base.join(Document.current_version).where(
                Document.current_version.has(mime_type=mime_type)
            )

        total = (await self.session.execute(count_query)).scalar_one()
        offset = (page - 1) * page_size
        result = await self.session.execute(
            base.order_by(Document.updated_at.desc()).offset(offset).limit(page_size)
        )
        documents = list(result.unique().scalars().all())
        return [(doc, 1.0) for doc in documents], total

    async def fulltext_search(
        self,
        query_text: str,
        *,
        user_id: UUID,
        is_admin: bool,
        shared_document_ids: list[UUID],
        folder_id: UUID | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[tuple[Document, float]], int]:
        dialect = self.session.bind.dialect.name if self.session.bind else "sqlite"
        if dialect != "postgresql":
            return await self.keyword_search(
                query_text,
                user_id=user_id,
                is_admin=is_admin,
                shared_document_ids=shared_document_ids,
                folder_id=folder_id,
                page=page,
                page_size=page_size,
            )

        access_clause = ""
        params: dict = {"query": query_text, "limit": page_size, "offset": (page - 1) * page_size}
        if not is_admin:
            params["user_id"] = str(user_id)
            if shared_document_ids:
                params["shared_ids"] = [str(doc_id) for doc_id in shared_document_ids]
                access_clause = (
                    "AND (d.owner_id = :user_id OR d.id = ANY(:shared_ids::uuid[]))"
                )
            else:
                access_clause = "AND d.owner_id = :user_id"

        folder_clause = ""
        if folder_id:
            params["folder_id"] = str(folder_id)
            folder_clause = "AND d.folder_id = :folder_id"

        count_sql = text(
            f"""
            SELECT COUNT(*)
            FROM documents d
            WHERE d.deleted_at IS NULL
              AND d.search_vector @@ plainto_tsquery('english', :query)
              {access_clause}
              {folder_clause}
            """
        )
        total = (await self.session.execute(count_sql, params)).scalar_one()

        search_sql = text(
            f"""
            SELECT d.id,
                   ts_rank(d.search_vector, plainto_tsquery('english', :query)) AS score
            FROM documents d
            WHERE d.deleted_at IS NULL
              AND d.search_vector @@ plainto_tsquery('english', :query)
              {access_clause}
              {folder_clause}
            ORDER BY score DESC, d.updated_at DESC
            LIMIT :limit OFFSET :offset
            """
        )
        rows = (await self.session.execute(search_sql, params)).all()
        if not rows:
            return [], total

        doc_ids = [row.id for row in rows]
        scores = {row.id: float(row.score) for row in rows}
        result = await self.session.execute(
            select(Document)
            .options(joinedload(Document.current_version), joinedload(Document.folder))
            .where(Document.id.in_(doc_ids))
        )
        documents = {doc.id: doc for doc in result.unique().scalars().all()}
        ordered = [(documents[doc_id], scores[doc_id]) for doc_id in doc_ids if doc_id in documents]
        return ordered, total

    async def semantic_search(
        self,
        query_embedding: list[float],
        *,
        user_id: UUID,
        is_admin: bool,
        shared_document_ids: list[UUID],
        folder_id: UUID | None = None,
        page: int = 1,
        page_size: int = 20,
        min_score: float = 0.1,
    ) -> tuple[list[tuple[Document, float]], int]:
        query = (
            select(DocumentEmbedding, Document)
            .join(Document, DocumentEmbedding.document_id == Document.id)
            .options(joinedload(Document.current_version), joinedload(Document.folder))
            .where(Document.deleted_at.is_(None))
        )

        if not is_admin:
            if shared_document_ids:
                query = query.where(
                    or_(Document.owner_id == user_id, Document.id.in_(shared_document_ids))
                )
            else:
                query = query.where(Document.owner_id == user_id)
        if folder_id:
            query = query.where(Document.folder_id == folder_id)

        result = await self.session.execute(query)
        scored: list[tuple[Document, float]] = []
        seen: set[UUID] = set()

        for embedding_row, document in result.unique().all():
            if document.id in seen:
                continue
            score = _cosine_similarity(query_embedding, embedding_row.embedding)
            if score >= min_score:
                scored.append((document, score))
                seen.add(document.id)

        scored.sort(key=lambda item: item[1], reverse=True)
        total = len(scored)
        offset = (page - 1) * page_size
        return scored[offset : offset + page_size], total

    async def upsert_embedding(
        self,
        *,
        document_id: UUID,
        version_id: UUID,
        embedding: list[float],
        chunk_text: str | None = None,
    ) -> DocumentEmbedding:
        existing = await self.session.execute(
            select(DocumentEmbedding).where(
                DocumentEmbedding.document_id == document_id,
                DocumentEmbedding.version_id == version_id,
                DocumentEmbedding.chunk_index == 0,
            )
        )
        row = existing.scalar_one_or_none()
        if row:
            row.embedding = embedding
            row.chunk_text = chunk_text
            await self.session.flush()
            return row

        record = DocumentEmbedding(
            document_id=document_id,
            version_id=version_id,
            chunk_index=0,
            chunk_text=chunk_text,
            embedding=embedding,
        )
        self.session.add(record)
        await self.session.flush()
        await self.session.refresh(record)
        return record
