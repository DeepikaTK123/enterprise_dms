from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.folder import Folder


class FolderRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, folder_id: UUID, *, include_deleted: bool = False) -> Folder | None:
        query = select(Folder).where(Folder.id == folder_id)
        if not include_deleted:
            query = query.where(Folder.deleted_at.is_(None))
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def list_by_owner(
        self,
        owner_id: UUID,
        *,
        parent_id: UUID | None = None,
        include_deleted: bool = False,
    ) -> list[Folder]:
        query = select(Folder).where(Folder.owner_id == owner_id)
        if parent_id is None:
            query = query.where(Folder.parent_id.is_(None))
        else:
            query = query.where(Folder.parent_id == parent_id)
        if not include_deleted:
            query = query.where(Folder.deleted_at.is_(None))
        result = await self.session.execute(query.order_by(Folder.name))
        return list(result.scalars().all())

    async def find_by_name(
        self,
        owner_id: UUID,
        name: str,
        parent_id: UUID | None,
    ) -> Folder | None:
        query = select(Folder).where(
            Folder.owner_id == owner_id,
            Folder.name == name,
            Folder.deleted_at.is_(None),
        )
        if parent_id is None:
            query = query.where(Folder.parent_id.is_(None))
        else:
            query = query.where(Folder.parent_id == parent_id)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def create(self, folder: Folder) -> Folder:
        self.session.add(folder)
        await self.session.flush()
        await self.session.refresh(folder)
        return folder

    async def update(self, folder: Folder) -> Folder:
        await self.session.flush()
        await self.session.refresh(folder)
        return folder

    async def soft_delete(self, folder: Folder) -> Folder:
        folder.soft_delete()
        await self.session.flush()
        return folder

    async def count_documents_in_folder(self, folder_id: UUID) -> int:
        from app.models.document import Document

        result = await self.session.execute(
            select(func.count())
            .select_from(Document)
            .where(Document.folder_id == folder_id, Document.deleted_at.is_(None))
        )
        return result.scalar_one()
