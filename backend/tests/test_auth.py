import pytest
from httpx import AsyncClient

from app.models.user import User


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient) -> None:
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_register_initial_admin(client: AsyncClient, seeded_roles) -> None:
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "admin@example.com",
            "full_name": "System Admin",
            "password": "AdminPass123!",
            "role_id": str(seeded_roles["admin"].id),
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "admin@example.com"
    assert data["role"]["name"] == "admin"


@pytest.mark.asyncio
async def test_register_disabled_after_first_user(
    client: AsyncClient,
    seeded_roles,
    admin_user: User,
) -> None:
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "other@example.com",
            "full_name": "Other User",
            "password": "AdminPass123!",
            "role_id": str(seeded_roles["admin"].id),
        },
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_login_and_me(client: AsyncClient, seeded_roles, admin_user: User) -> None:
    login_response = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass123!"},
    )
    assert login_response.status_code == 200
    tokens = login_response.json()
    assert "access_token" in tokens
    assert "refresh_token" in tokens

    me_response = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert me_response.status_code == 200
    assert me_response.json()["email"] == "admin@example.com"


@pytest.mark.asyncio
async def test_refresh_token(client: AsyncClient, admin_user: User) -> None:
    login_response = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass123!"},
    )
    refresh_token = login_response.json()["refresh_token"]

    refresh_response = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refresh_response.status_code == 200
    assert refresh_response.json()["access_token"]


@pytest.mark.asyncio
async def test_admin_create_user(client: AsyncClient, seeded_roles, admin_user: User) -> None:
    login_response = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass123!"},
    )
    token = login_response.json()["access_token"]

    create_response = await client.post(
        "/api/v1/users",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "email": "employee@example.com",
            "full_name": "Employee User",
            "password": "EmployeePass123!",
            "role_id": str(seeded_roles["employee"].id),
        },
    )
    assert create_response.status_code == 201
    assert create_response.json()["role"]["name"] == "employee"
