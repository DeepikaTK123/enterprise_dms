import pytest
from httpx import AsyncClient

from app.models.user import User


@pytest.mark.asyncio
async def test_dashboard_stats(client: AsyncClient, auth_headers: dict[str, str], admin_user: User) -> None:
    response = await client.get("/api/v1/dashboard/stats", headers=auth_headers)
    assert response.status_code == 200
    payload = response.json()
    assert "total_documents" in payload
    assert "total_folders" in payload
    assert "recent_activity" in payload
    assert "categories" in payload
