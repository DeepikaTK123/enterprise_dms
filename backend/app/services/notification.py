from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.ai_constants import NotificationType
from app.models.ai import Notification
from app.models.user import User
from app.repositories.notification import NotificationRepository, RecentDocumentRepository
from app.schemas.document import DocumentResponse
from app.schemas.notification import NotificationListResponse, NotificationResponse, RecentDocumentsResponse
from app.services.access import get_accessible_document


class NotificationService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.notification_repo = NotificationRepository(session)
        self.recent_repo = RecentDocumentRepository(session)

    async def create_notification(
        self,
        *,
        user_id: UUID,
        title: str,
        message: str,
        notification_type: NotificationType = NotificationType.INFO,
        resource_type: str | None = None,
        resource_id: UUID | None = None,
    ) -> Notification:
        return await self.notification_repo.create(
            Notification(
                user_id=user_id,
                title=title,
                message=message,
                notification_type=str(notification_type),
                resource_type=resource_type,
                resource_id=resource_id,
            )
        )

    async def list_notifications(
        self,
        user: User,
        *,
        unread_only: bool = False,
        page: int = 1,
        page_size: int = 20,
    ) -> NotificationListResponse:
        items, total = await self.notification_repo.list_for_user(
            user.id,
            unread_only=unread_only,
            page=page,
            page_size=page_size,
        )
        unread_items, unread_total = await self.notification_repo.list_for_user(
            user.id,
            unread_only=True,
            page=1,
            page_size=1,
        )
        _ = unread_items
        return NotificationListResponse(
            items=[NotificationResponse.model_validate(n) for n in items],
            total=total,
            page=page,
            page_size=page_size,
            unread_count=unread_total,
        )

    async def mark_read(self, user: User, notification_id: UUID) -> NotificationResponse:
        notification = await self.notification_repo.mark_read(notification_id, user.id)
        if not notification:
            from app.core.exceptions import NotFoundError

            raise NotFoundError("Notification")
        return NotificationResponse.model_validate(notification)

    async def mark_all_read(self, user: User) -> None:
        await self.notification_repo.mark_all_read(user.id)

    async def record_recent(self, user: User, document_id: UUID) -> None:
        await get_accessible_document(self.session, user, document_id)
        await self.recent_repo.record_access(user.id, document_id)

    async def list_recent(self, user: User, *, limit: int = 20) -> RecentDocumentsResponse:
        documents = await self.recent_repo.list_for_user(user.id, limit=limit)
        return RecentDocumentsResponse(
            items=[DocumentResponse.model_validate(doc) for doc in documents],
        )
