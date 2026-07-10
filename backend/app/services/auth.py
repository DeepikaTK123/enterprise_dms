from datetime import timedelta
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.datetime_utils import ensure_utc, utcnow

from app.core.config import get_settings
from app.core.constants import RoleName
from app.core.phase3_constants import AuditAction, ResourceType
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token_value,
    hash_password,
    hash_token,
    verify_password,
)
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.repositories.refresh_token import RefreshTokenRepository
from app.repositories.role import RoleRepository
from app.repositories.user import UserRepository
from app.services.audit import AuditService
from app.schemas.auth import TokenResponse
from app.schemas.user import UserCreate, UserListResponse, UserResponse, UserUpdate


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.user_repo = UserRepository(session)
        self.role_repo = RoleRepository(session)
        self.refresh_token_repo = RefreshTokenRepository(session)
        self.settings = get_settings()

    async def login(
        self,
        email: str,
        password: str,
        *,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> TokenResponse:
        user = await self.user_repo.get_by_email(email)
        if not user or not verify_password(password, user.hashed_password):
            raise UnauthorizedError("Invalid email or password")

        if not user.is_active:
            raise ForbiddenError("Account is inactive")

        if user.is_deleted:
            raise ForbiddenError("Account has been deleted")

        await AuditService(self.session).log(
            action=AuditAction.USER_LOGIN,
            resource_type=ResourceType.USER,
            resource_id=user.id,
            user=user,
            ip_address=ip_address,
            user_agent=user_agent,
        )

        return await self._issue_tokens(user, user_agent=user_agent, ip_address=ip_address)

    async def refresh(
        self,
        refresh_token: str,
        *,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> TokenResponse:
        token_hash = hash_token(refresh_token)
        stored_token = await self.refresh_token_repo.get_by_hash(token_hash)

        if not stored_token or stored_token.is_revoked:
            raise UnauthorizedError("Invalid refresh token")

        if ensure_utc(stored_token.expires_at) < utcnow():
            raise UnauthorizedError("Refresh token has expired")

        user = await self.user_repo.get_by_id(stored_token.user_id)
        if not user or not user.is_active or user.is_deleted:
            raise UnauthorizedError("User account is not available")

        await self.refresh_token_repo.revoke(stored_token)
        return await self._issue_tokens(user, user_agent=user_agent, ip_address=ip_address)

    async def logout(self, refresh_token: str) -> None:
        token_hash = hash_token(refresh_token)
        stored_token = await self.refresh_token_repo.get_by_hash(token_hash)
        if stored_token and not stored_token.is_revoked:
            await self.refresh_token_repo.revoke(stored_token)

    async def register_initial_admin(self, user_data: UserCreate) -> UserResponse:
        """Bootstrap the first admin user when no users exist."""
        user_count = await self.user_repo.count_active()
        if user_count > 0:
            raise ForbiddenError("Initial admin registration is disabled")

        admin_role = await self.role_repo.get_by_name(RoleName.ADMIN)
        if not admin_role:
            raise NotFoundError("Admin role")

        if user_data.role_id != admin_role.id:
            raise ForbiddenError("Initial user must be assigned the admin role")

        return await self._create_user(user_data, is_verified=True)

    async def _issue_tokens(
        self,
        user: User,
        *,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> TokenResponse:
        access_token = create_access_token(user.id, user.role.name)
        refresh_token_value = create_refresh_token_value()
        expires_at = utcnow() + timedelta(days=self.settings.refresh_token_expire_days)

        refresh_token = RefreshToken(
            user_id=user.id,
            token_hash=hash_token(refresh_token_value),
            expires_at=expires_at,
            user_agent=user_agent,
            ip_address=ip_address,
        )
        await self.refresh_token_repo.create(refresh_token)

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token_value,
        )

    async def _create_user(self, user_data: UserCreate, *, is_verified: bool = False) -> UserResponse:
        existing = await self.user_repo.get_by_email(user_data.email)
        if existing:
            raise ConflictError("Email already registered")

        role = await self.role_repo.get_by_id(user_data.role_id)
        if not role:
            raise NotFoundError("Role")

        user = User(
            email=user_data.email.lower(),
            full_name=user_data.full_name,
            hashed_password=hash_password(user_data.password),
            role_id=user_data.role_id,
            is_verified=is_verified,
        )
        created = await self.user_repo.create(user)
        return UserResponse.model_validate(created)


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.user_repo = UserRepository(session)
        self.role_repo = RoleRepository(session)

    async def create_user(self, user_data: UserCreate) -> UserResponse:
        existing = await self.user_repo.get_by_email(user_data.email)
        if existing:
            raise ConflictError("Email already registered")

        role = await self.role_repo.get_by_id(user_data.role_id)
        if not role:
            raise NotFoundError("Role")

        user = User(
            email=user_data.email.lower(),
            full_name=user_data.full_name,
            hashed_password=hash_password(user_data.password),
            role_id=user_data.role_id,
            is_verified=True,
        )
        created = await self.user_repo.create(user)
        return UserResponse.model_validate(created)

    async def get_user(self, user_id: UUID) -> UserResponse:
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise NotFoundError("User")
        return UserResponse.model_validate(user)

    async def list_users(self, *, page: int = 1, page_size: int = 20) -> UserListResponse:
        users, total = await self.user_repo.list_users(page=page, page_size=page_size)
        return UserListResponse(
            items=[UserResponse.model_validate(user) for user in users],
            total=total,
            page=page,
            page_size=page_size,
        )

    async def update_user(self, user_id: UUID, user_data: UserUpdate) -> UserResponse:
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise NotFoundError("User")

        if user_data.full_name is not None:
            user.full_name = user_data.full_name
        if user_data.is_active is not None:
            user.is_active = user_data.is_active
        if user_data.is_verified is not None:
            user.is_verified = user_data.is_verified
        if user_data.role_id is not None:
            role = await self.role_repo.get_by_id(user_data.role_id)
            if not role:
                raise NotFoundError("Role")
            user.role_id = user_data.role_id

        updated = await self.user_repo.update(user)
        return UserResponse.model_validate(updated)

    async def delete_user(self, user_id: UUID, current_user_id: UUID) -> None:
        if user_id == current_user_id:
            raise ForbiddenError("Cannot delete your own account")

        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise NotFoundError("User")

        await self.user_repo.soft_delete(user)
