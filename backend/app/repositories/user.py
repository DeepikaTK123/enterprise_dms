from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.user import User


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, user_id: UUID, include_deleted: bool = False) -> User | None:
        query = select(User).options(joinedload(User.role)).where(User.id == user_id)
        if not include_deleted:
            query = query.where(User.deleted_at.is_(None))
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str, include_deleted: bool = False) -> User | None:
        query = (
            select(User)
            .options(joinedload(User.role))
            .where(func.lower(User.email) == email.lower())
        )
        if not include_deleted:
            query = query.where(User.deleted_at.is_(None))
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def list_users(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
        include_deleted: bool = False,
    ) -> tuple[list[User], int]:
        base_query = select(User).options(joinedload(User.role))
        count_query = select(func.count()).select_from(User)

        if not include_deleted:
            base_query = base_query.where(User.deleted_at.is_(None))
            count_query = count_query.where(User.deleted_at.is_(None))

        total_result = await self.session.execute(count_query)
        total = total_result.scalar_one()

        offset = (page - 1) * page_size
        result = await self.session.execute(
            base_query.order_by(User.created_at.desc()).offset(offset).limit(page_size)
        )
        return list(result.scalars().unique().all()), total

    async def create(self, user: User) -> User:
        self.session.add(user)
        await self.session.flush()
        await self.session.refresh(user, attribute_names=["role"])
        return user

    async def update(self, user: User) -> User:
        await self.session.flush()
        await self.session.refresh(user, attribute_names=["role"])
        return user

    async def soft_delete(self, user: User) -> User:
        user.soft_delete()
        user.is_active = False
        await self.session.flush()
        return user

    async def count_active(self) -> int:
        result = await self.session.execute(
            select(func.count())
            .select_from(User)
            .where(User.deleted_at.is_(None))
        )
        return result.scalar_one()
