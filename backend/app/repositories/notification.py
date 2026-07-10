from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.core.datetime_utils import utcnow
from app.models.ai import Notification, RecentDocument
from app.models.document import Document


class NotificationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, notification: Notification) -> Notification:
        self.session.add(notification)
        await self.session.flush()
        await self.session.refresh(notification)
        return notification

    async def list_for_user(
        self,
        user_id: UUID,
        *,
        unread_only: bool = False,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Notification], int]:
        query = select(Notification).where(Notification.user_id == user_id)
        count = select(func.count()).select_from(Notification).where(Notification.user_id == user_id)
        if unread_only:
            query = query.where(Notification.is_read.is_(False))
            count = count.where(Notification.is_read.is_(False))
        total = (await self.session.execute(count)).scalar_one()
        offset = (page - 1) * page_size
        result = await self.session.execute(
            query.order_by(Notification.created_at.desc()).offset(offset).limit(page_size)
        )
        return list(result.scalars().all()), total

    async def mark_read(self, notification_id: UUID, user_id: UUID) -> Notification | None:
        result = await self.session.execute(
            select(Notification).where(
                Notification.id == notification_id,
                Notification.user_id == user_id,
            )
        )
        notification = result.scalar_one_or_none()
        if notification:
            notification.is_read = True
            await self.session.flush()
        return notification

    async def mark_all_read(self, user_id: UUID) -> None:
        await self.session.execute(
            update(Notification)
            .where(Notification.user_id == user_id, Notification.is_read.is_(False))
            .values(is_read=True)
        )


class RecentDocumentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def record_access(self, user_id: UUID, document_id: UUID) -> None:
        result = await self.session.execute(
            select(RecentDocument).where(
                RecentDocument.user_id == user_id,
                RecentDocument.document_id == document_id,
            )
        )
        recent = result.scalar_one_or_none()
        now = utcnow()
        if recent:
            recent.accessed_at = now
        else:
            self.session.add(
                RecentDocument(user_id=user_id, document_id=document_id, accessed_at=now)
            )
        await self.session.flush()

    async def list_for_user(self, user_id: UUID, *, limit: int = 20) -> list[Document]:
        result = await self.session.execute(
            select(Document)
            .join(RecentDocument, RecentDocument.document_id == Document.id)
            .options(joinedload(Document.current_version))
            .where(
                RecentDocument.user_id == user_id,
                Document.deleted_at.is_(None),
            )
            .order_by(RecentDocument.accessed_at.desc())
            .limit(limit)
        )
        return list(result.unique().scalars().all())
