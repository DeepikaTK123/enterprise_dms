"""Seed default development data when the database is empty."""

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.constants import RoleName
from app.core.security import hash_password
from app.models.user import User
from app.repositories.role import RoleRepository
from app.repositories.user import UserRepository

logger = structlog.get_logger(__name__)

DEFAULT_ADMIN = {
    "email": "admin@example.com",
    "password": "AdminPass123!",
    "full_name": "Deepika TK",
}


async def seed_default_admin(session: AsyncSession) -> None:
    settings = get_settings()
    if settings.app_env != "development":
        return

    user_repo = UserRepository(session)
    if await user_repo.count_active() > 0:
        return

    role_repo = RoleRepository(session)
    admin_role = await role_repo.get_by_name(RoleName.ADMIN)
    if not admin_role:
        logger.warning("seed_skipped", reason="admin role not found")
        return

    user = User(
        email=DEFAULT_ADMIN["email"],
        full_name=DEFAULT_ADMIN["full_name"],
        hashed_password=hash_password(DEFAULT_ADMIN["password"]),
        role_id=admin_role.id,
        is_verified=True,
    )
    await user_repo.create(user)
    await session.commit()
    logger.info(
        "seed_default_admin_created",
        email=DEFAULT_ADMIN["email"],
        full_name=DEFAULT_ADMIN["full_name"],
    )
