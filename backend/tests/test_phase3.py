import io

import pytest
from httpx import AsyncClient

from app.models.user import User


@pytest.mark.asyncio
async def test_keyword_search(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    await client.post(
        "/api/v1/documents/upload",
        headers=auth_headers,
        data={"title": "Quarterly Revenue Report"},
        files={"file": ("report.pdf", io.BytesIO(b"%PDF-1.4 revenue"), "application/pdf")},
    )

    response = await client.get(
        "/api/v1/search/documents",
        headers=auth_headers,
        params={"q": "Revenue", "mode": "keyword"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    assert data["items"][0]["match_type"] == "keyword"


@pytest.mark.asyncio
async def test_semantic_search(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    await client.post(
        "/api/v1/documents/upload",
        headers=auth_headers,
        data={"title": "Employee Handbook", "description": "Company policies and procedures"},
        files={"file": ("handbook.pdf", io.BytesIO(b"%PDF-1.4 policies"), "application/pdf")},
    )

    response = await client.get(
        "/api/v1/search/documents",
        headers=auth_headers,
        params={"q": "company policies", "mode": "semantic"},
    )
    assert response.status_code == 200
    assert response.json()["mode"] == "semantic"


@pytest.mark.asyncio
async def test_share_document_with_user(
    client: AsyncClient,
    auth_headers: dict[str, str],
    employee_user: User,
) -> None:
    upload = await client.post(
        "/api/v1/documents/upload",
        headers=auth_headers,
        data={"title": "Shared Contract"},
        files={"file": ("contract.pdf", io.BytesIO(b"%PDF-1.4 contract"), "application/pdf")},
    )
    document_id = upload.json()["document"]["id"]

    share_response = await client.post(
        f"/api/v1/documents/{document_id}/shares",
        headers=auth_headers,
        json={"user_id": str(employee_user.id), "permission": "view"},
    )
    assert share_response.status_code == 201

    employee_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "employee@example.com", "password": "EmployeePass123!"},
    )
    employee_headers = {"Authorization": f"Bearer {employee_login.json()['access_token']}"}

    get_response = await client.get(
        f"/api/v1/documents/{document_id}",
        headers=employee_headers,
    )
    assert get_response.status_code == 200


@pytest.mark.asyncio
async def test_favorites_flow(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    upload = await client.post(
        "/api/v1/documents/upload",
        headers=auth_headers,
        files={"file": ("favorite.txt", io.BytesIO(b"important"), "text/plain")},
    )
    document_id = upload.json()["document"]["id"]

    add_response = await client.post(
        f"/api/v1/documents/{document_id}/favorite",
        headers=auth_headers,
    )
    assert add_response.status_code == 201

    list_response = await client.get("/api/v1/favorites", headers=auth_headers)
    assert list_response.status_code == 200
    assert list_response.json()["total"] == 1

    delete_response = await client.delete(
        f"/api/v1/documents/{document_id}/favorite",
        headers=auth_headers,
    )
    assert delete_response.status_code == 204


@pytest.mark.asyncio
async def test_audit_logs_on_upload(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    await client.post(
        "/api/v1/documents/upload",
        headers=auth_headers,
        files={"file": ("audited.txt", io.BytesIO(b"audit me"), "text/plain")},
    )

    logs_response = await client.get("/api/v1/audit-logs/me", headers=auth_headers)
    assert logs_response.status_code == 200
    actions = [item["action"] for item in logs_response.json()["items"]]
    assert "document.upload" in actions
    assert "user.login" in actions
