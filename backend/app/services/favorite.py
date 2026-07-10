from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.core.phase3_constants import AuditAction, ResourceType
from app.models.favorite import Favorite
from app.models.user import User
from app.repositories.favorite import FavoriteRepository
from app.schemas.document import DocumentResponse
from app.schemas.share import FavoriteListResponse, FavoriteResponse
from app.services.access import get_accessible_document
from app.services.audit import AuditService


class FavoriteService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.favorite_repo = FavoriteRepository(session)
        self.audit_service = AuditService(session)

    async def add_favorite(
        self,
        user: User,
        document_id: UUID,
        *,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> FavoriteResponse:
        await get_accessible_document(self.session, user, document_id)

        existing = await self.favorite_repo.get(user.id, document_id)
        if existing:
            raise ConflictError("Document is already in favorites")

        favorite = Favorite(user_id=user.id, document_id=document_id)
        created = await self.favorite_repo.create(favorite)

        await self.audit_service.log(
            action=AuditAction.FAVORITE_ADD,
            resource_type=ResourceType.FAVORITE,
            resource_id=created.id,
            user=user,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={"document_id": str(document_id)},
        )

        return FavoriteResponse(
            id=created.id,
            user_id=created.user_id,
            document_id=created.document_id,
            created_at=created.created_at,
        )

    async def remove_favorite(
        self,
        user: User,
        document_id: UUID,
        *,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> None:
        favorite = await self.favorite_repo.get(user.id, document_id)
        if not favorite:
            raise NotFoundError("Favorite")

        await self.favorite_repo.delete(favorite)

        await self.audit_service.log(
            action=AuditAction.FAVORITE_REMOVE,
            resource_type=ResourceType.FAVORITE,
            resource_id=favorite.id,
            user=user,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={"document_id": str(document_id)},
        )

    async def list_favorites(
        self,
        user: User,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> FavoriteListResponse:
        favorites, total = await self.favorite_repo.list_for_user(
            user.id,
            page=page,
            page_size=page_size,
        )
        items = []
        for favorite in favorites:
            response = FavoriteResponse.model_validate(favorite)
            if favorite.document:
                response.document = DocumentResponse.model_validate(favorite.document)
            items.append(response)

        return FavoriteListResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
        )
