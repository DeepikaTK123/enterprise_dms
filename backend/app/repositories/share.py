from datetime import datetime
from uuid import UUID

from sqlalchemy import and_, func, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.core.datetime_utils import ensure_utc, utcnow
from app.core.phase3_constants import SharePermission
from app.models.document import Document
from app.models.document_share import DocumentShare


class ShareRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, share_id: UUID) -> DocumentShare | None:
        result = await self.session.execute(
            select(DocumentShare).where(DocumentShare.id == share_id)
        )
        return result.scalar_one_or_none()

    async def get_active_share(self, document_id: UUID, user_id: UUID) -> DocumentShare | None:
        now = utcnow()
        result = await self.session.execute(
            select(DocumentShare).where(
                DocumentShare.document_id == document_id,
                DocumentShare.shared_with_user_id == user_id,
                or_(DocumentShare.expires_at.is_(None), DocumentShare.expires_at > now),
            )
        )
        return result.scalar_one_or_none()

    async def list_for_document(self, document_id: UUID) -> list[DocumentShare]:
        result = await self.session.execute(
            select(DocumentShare)
            .where(DocumentShare.document_id == document_id)
            .order_by(DocumentShare.created_at.desc())
        )
        return list(result.scalars().all())

    async def list_shared_with_user(self, user_id: UUID) -> list[DocumentShare]:
        now = utcnow()
        result = await self.session.execute(
            select(DocumentShare)
            .options(joinedload(DocumentShare.document).joinedload(Document.current_version))
            .where(
                DocumentShare.shared_with_user_id == user_id,
                or_(DocumentShare.expires_at.is_(None), DocumentShare.expires_at > now),
            )
            .order_by(DocumentShare.created_at.desc())
        )
        return list(result.unique().scalars().all())

    async def create(self, share: DocumentShare) -> DocumentShare:
        self.session.add(share)
        await self.session.flush()
        await self.session.refresh(share)
        return share

    async def delete(self, share: DocumentShare) -> None:
        await self.session.delete(share)
        await self.session.flush()

    async def get_shared_document_ids(self, user_id: UUID) -> list[UUID]:
        now = utcnow()
        result = await self.session.execute(
            select(DocumentShare.document_id).where(
                DocumentShare.shared_with_user_id == user_id,
                or_(DocumentShare.expires_at.is_(None), DocumentShare.expires_at > now),
            )
        )
        return list(result.scalars().all())

    def permission_allows(self, share: DocumentShare, required: SharePermission) -> bool:
        hierarchy = {
            SharePermission.VIEW: 1,
            SharePermission.DOWNLOAD: 2,
            SharePermission.EDIT: 3,
        }
        return hierarchy.get(SharePermission(share.permission), 0) >= hierarchy.get(required, 0)
