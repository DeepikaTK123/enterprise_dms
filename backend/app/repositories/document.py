from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.document import Document
from app.models.document_version import DocumentVersion


class DocumentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def _base_query(self, *, include_deleted: bool = False):
        query = select(Document).options(
            joinedload(Document.current_version),
            joinedload(Document.folder),
        )
        if not include_deleted:
            query = query.where(Document.deleted_at.is_(None))
        return query

    async def get_by_id(self, document_id: UUID, *, include_deleted: bool = False) -> Document | None:
        query = self._base_query(include_deleted=include_deleted).where(Document.id == document_id)
        result = await self.session.execute(query)
        return result.unique().scalar_one_or_none()

    async def list_documents(
        self,
        *,
        owner_id: UUID | None = None,
        shared_document_ids: list[UUID] | None = None,
        folder_id: UUID | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
        include_deleted: bool = False,
        deleted_only: bool = False,
    ) -> tuple[list[Document], int]:
        base = self._base_query(include_deleted=include_deleted or deleted_only)
        count_query = select(func.count()).select_from(Document)

        if deleted_only:
            base = base.where(Document.deleted_at.is_not(None))
            count_query = count_query.where(Document.deleted_at.is_not(None))
        if owner_id is not None:
            if shared_document_ids:
                access_filter = or_(
                    Document.owner_id == owner_id,
                    Document.id.in_(shared_document_ids),
                )
            else:
                access_filter = Document.owner_id == owner_id
            base = base.where(access_filter)
            count_query = count_query.where(access_filter)
        if folder_id is not None:
            base = base.where(Document.folder_id == folder_id)
            count_query = count_query.where(Document.folder_id == folder_id)
        if not include_deleted:
            count_query = count_query.where(Document.deleted_at.is_(None))
        if search:
            pattern = f"%{search}%"
            search_filter = or_(Document.title.ilike(pattern), Document.description.ilike(pattern))
            base = base.where(search_filter)
            count_query = count_query.where(search_filter)

        total_result = await self.session.execute(count_query)
        total = total_result.scalar_one()

        offset = (page - 1) * page_size
        result = await self.session.execute(
            base.order_by(Document.updated_at.desc()).offset(offset).limit(page_size)
        )
        return list(result.unique().scalars().all()), total

    async def create(self, document: Document) -> Document:
        self.session.add(document)
        await self.session.flush()
        return document

    async def update(self, document: Document) -> Document:
        await self.session.flush()
        await self.session.refresh(document, attribute_names=["current_version", "folder"])
        return document

    async def soft_delete(self, document: Document) -> Document:
        document.soft_delete()
        await self.session.flush()
        return document

    async def restore(self, document: Document) -> Document:
        document.deleted_at = None
        await self.session.flush()
        return document


class DocumentVersionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, version_id: UUID) -> DocumentVersion | None:
        result = await self.session.execute(
            select(DocumentVersion).where(DocumentVersion.id == version_id)
        )
        return result.scalar_one_or_none()

    async def list_by_document(self, document_id: UUID) -> list[DocumentVersion]:
        result = await self.session.execute(
            select(DocumentVersion)
            .where(DocumentVersion.document_id == document_id)
            .order_by(DocumentVersion.version_number.desc())
        )
        return list(result.scalars().all())

    async def get_latest_version_number(self, document_id: UUID) -> int:
        result = await self.session.execute(
            select(func.max(DocumentVersion.version_number)).where(
                DocumentVersion.document_id == document_id
            )
        )
        latest = result.scalar_one()
        return latest or 0

    async def create(self, version: DocumentVersion) -> DocumentVersion:
        self.session.add(version)
        await self.session.flush()
        await self.session.refresh(version)
        return version
