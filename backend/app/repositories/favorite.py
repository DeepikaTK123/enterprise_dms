from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.document import Document
from app.models.favorite import Favorite


class FavoriteRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, user_id: UUID, document_id: UUID) -> Favorite | None:
        result = await self.session.execute(
            select(Favorite).where(
                Favorite.user_id == user_id,
                Favorite.document_id == document_id,
            )
        )
        return result.scalar_one_or_none()

    async def list_for_user(
        self,
        user_id: UUID,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Favorite], int]:
        base = (
            select(Favorite)
            .options(joinedload(Favorite.document).joinedload(Document.current_version))
            .where(Favorite.user_id == user_id)
        )
        count_query = select(func.count()).select_from(Favorite).where(Favorite.user_id == user_id)

        total = (await self.session.execute(count_query)).scalar_one()
        offset = (page - 1) * page_size
        result = await self.session.execute(
            base.order_by(Favorite.created_at.desc()).offset(offset).limit(page_size)
        )
        return list(result.unique().scalars().all()), total

    async def create(self, favorite: Favorite) -> Favorite:
        self.session.add(favorite)
        await self.session.flush()
        await self.session.refresh(favorite)
        return favorite

    async def delete(self, favorite: Favorite) -> None:
        await self.session.delete(favorite)
        await self.session.flush()
