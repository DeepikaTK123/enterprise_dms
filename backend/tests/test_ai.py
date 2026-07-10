import io

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.ai import AIService


@pytest.mark.asyncio
async def test_get_ai_result_pending(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    upload = await client.post(
        "/api/v1/documents/upload",
        headers=auth_headers,
        files={"file": ("ai-test.txt", io.BytesIO(b"Sample content for AI"), "text/plain")},
    )
    document_id = upload.json()["document"]["id"]

    response = await client.get(f"/api/v1/documents/{document_id}/ai", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["status"] in {"pending", "processing", "completed"}


@pytest.mark.asyncio
async def test_process_ai_and_chat(
    client: AsyncClient,
    auth_headers: dict[str, str],
    db_session: AsyncSession,
) -> None:
    upload = await client.post(
        "/api/v1/documents/upload",
        headers=auth_headers,
        data={"title": "AI Chat Doc", "description": "Policies and procedures"},
        files={"file": ("chat.txt", io.BytesIO(b"Company policies document"), "text/plain")},
    )
    document_id = upload.json()["document"]["id"]

    from uuid import UUID

    await AIService(db_session).process_document(UUID(document_id))
    await db_session.commit()

    ai_response = await client.get(f"/api/v1/documents/{document_id}/ai", headers=auth_headers)
    assert ai_response.status_code == 200
    assert ai_response.json()["status"] == "completed"

    chat_response = await client.post(
        f"/api/v1/documents/{document_id}/chat",
        headers=auth_headers,
        json={"message": "What is this document about?"},
    )
    assert chat_response.status_code == 200
    assert chat_response.json()["answer"]


@pytest.mark.asyncio
async def test_recent_documents(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    upload = await client.post(
        "/api/v1/documents/upload",
        headers=auth_headers,
        files={"file": ("recent.txt", io.BytesIO(b"recent doc"), "text/plain")},
    )
    document_id = upload.json()["document"]["id"]

    await client.post(f"/api/v1/documents/{document_id}/recent", headers=auth_headers)
    response = await client.get("/api/v1/recent-documents", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["items"]
