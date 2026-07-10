from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.ai_constants import NotificationType
from app.core.phase3_constants import AuditAction, ResourceType
from app.models.document_share import DocumentShare
from app.models.user import User
from app.repositories.document import DocumentRepository
from app.repositories.share import ShareRepository
from app.repositories.user import UserRepository
from app.schemas.document import DocumentResponse
from app.schemas.share import ShareCreate, ShareResponse
from app.services.access import get_accessible_document, is_admin, require_document_edit
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.services.audit import AuditService
from app.services.notification import NotificationService


class ShareService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.share_repo = ShareRepository(session)
        self.document_repo = DocumentRepository(session)
        self.user_repo = UserRepository(session)
        self.audit_service = AuditService(session)
        self.notification_service = NotificationService(session)

    async def share_document(
        self,
        user: User,
        document_id: UUID,
        data: ShareCreate,
        *,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> ShareResponse:
        document = await get_accessible_document(self.session, user, document_id)
        await require_document_edit(self.session, user, document)

        if data.user_id == user.id:
            raise ConflictError("Cannot share a document with yourself")

        target_user = await self.user_repo.get_by_id(data.user_id)
        if not target_user:
            raise NotFoundError("User")

        existing = await self.share_repo.get_active_share(document_id, data.user_id)
        if existing:
            raise ConflictError("Document is already shared with this user")

        share = DocumentShare(
            document_id=document_id,
            shared_by=user.id,
            shared_with_user_id=data.user_id,
            permission=data.permission,
            expires_at=data.expires_at,
        )
        created = await self.share_repo.create(share)

        await self.audit_service.log(
            action=AuditAction.DOCUMENT_SHARE,
            resource_type=ResourceType.SHARE,
            resource_id=created.id,
            user=user,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={
                "document_id": str(document_id),
                "shared_with_user_id": str(data.user_id),
                "permission": data.permission,
            },
        )

        await self.notification_service.create_notification(
            user_id=data.user_id,
            title="Document shared with you",
            message=f"A document has been shared with {data.permission} permission",
            notification_type=NotificationType.SHARE,
            resource_type="document",
            resource_id=document_id,
        )

        return ShareResponse.model_validate(created)

    async def list_document_shares(self, user: User, document_id: UUID) -> list[ShareResponse]:
        document = await get_accessible_document(self.session, user, document_id)
        if not is_admin(user) and document.owner_id != user.id:
            raise ForbiddenError("Only the document owner can view shares")

        shares = await self.share_repo.list_for_document(document_id)
        return [ShareResponse.model_validate(share) for share in shares]

    async def revoke_share(
        self,
        user: User,
        share_id: UUID,
        *,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> None:
        share = await self.share_repo.get_by_id(share_id)
        if not share:
            raise NotFoundError("Share")

        document = await self.document_repo.get_by_id(share.document_id)
        if not document:
            raise NotFoundError("Document")

        if not is_admin(user) and document.owner_id != user.id and share.shared_by != user.id:
            raise ForbiddenError("You cannot revoke this share")

        await self.share_repo.delete(share)

        await self.audit_service.log(
            action=AuditAction.DOCUMENT_SHARE_REVOKE,
            resource_type=ResourceType.SHARE,
            resource_id=share_id,
            user=user,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={"document_id": str(share.document_id)},
        )

    async def list_shared_with_me(self, user: User) -> list[ShareResponse]:
        shares = await self.share_repo.list_shared_with_user(user.id)
        results: list[ShareResponse] = []
        for share in shares:
            document = await self.document_repo.get_by_id(share.document_id)
            base = ShareResponse.model_validate(share)
            doc_response = DocumentResponse.model_validate(document) if document else None
            results.append(base.model_copy(update={"document": doc_response}))
        return results
