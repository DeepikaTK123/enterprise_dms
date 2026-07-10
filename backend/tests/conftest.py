import os

os.environ.setdefault("SECRET_KEY", "test-secret-key-for-local-development-only-32chars")
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("CELERY_BROKER_URL", "memory://")
os.environ.setdefault("CELERY_RESULT_BACKEND", "cache+memory://")
os.environ.setdefault("STORAGE_BACKEND", "local")
os.environ.setdefault("LOCAL_STORAGE_PATH", "/tmp/dms-test-storage")

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.constants import DEFAULT_ROLES
from app.core.security import hash_password
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.ai.factory import get_embedding_provider
from app.storage.factory import get_storage_backend
from app.models.role import Role
from app.models.user import User


@pytest_asyncio.fixture
async def db_engine():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(db_engine):
    session_factory = async_sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        yield session


@pytest_asyncio.fixture
async def seeded_roles(db_session: AsyncSession) -> dict[str, Role]:
    roles: dict[str, Role] = {}
    for role_data in DEFAULT_ROLES:
        role = Role(name=role_data["name"], description=role_data["description"])
        db_session.add(role)
        roles[role_data["name"]] = role
    await db_session.commit()
    for role in roles.values():
        await db_session.refresh(role)
    return roles


@pytest_asyncio.fixture
async def admin_user(db_session: AsyncSession, seeded_roles: dict[str, Role]) -> User:
    user = User(
        email="admin@example.com",
        full_name="System Admin",
        hashed_password=hash_password("AdminPass123!"),
        role_id=seeded_roles["admin"].id,
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def auth_headers(client: AsyncClient, admin_user: User) -> dict[str, str]:
    login_response = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass123!"},
    )
    token = login_response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture(autouse=True)
def clear_caches():
    get_storage_backend.cache_clear()
    get_embedding_provider.cache_clear()
    yield
    get_storage_backend.cache_clear()
    get_embedding_provider.cache_clear()


@pytest_asyncio.fixture
async def employee_user(db_session: AsyncSession, seeded_roles: dict[str, Role]) -> User:
    user = User(
        email="employee@example.com",
        full_name="Employee User",
        hashed_password=hash_password("EmployeePass123!"),
        role_id=seeded_roles["employee"].id,
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def employee_auth_headers(client: AsyncClient, employee_user: User) -> dict[str, str]:
    login_response = await client.post(
        "/api/v1/auth/login",
        json={"email": "employee@example.com", "password": "EmployeePass123!"},
    )
    token = login_response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def client(db_engine, db_session: AsyncSession):
    session_factory = async_sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False)

    async def override_get_db():
        async with session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()
