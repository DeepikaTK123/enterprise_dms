import io

import pytest
from httpx import AsyncClient

from app.models.user import User


@pytest.mark.asyncio
async def test_create_and_list_folders(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    create_response = await client.post(
        "/api/v1/folders",
        headers=auth_headers,
        json={"name": "Contracts", "description": "Legal contracts"},
    )
    assert create_response.status_code == 201
    folder = create_response.json()
    assert folder["name"] == "Contracts"

    list_response = await client.get("/api/v1/folders", headers=auth_headers)
    assert list_response.status_code == 200
    assert len(list_response.json()) == 1


@pytest.mark.asyncio
async def test_upload_download_and_version_document(
    client: AsyncClient,
    auth_headers: dict[str, str],
) -> None:
    file_content = b"%PDF-1.4 test document content"
    upload_response = await client.post(
        "/api/v1/documents/upload",
        headers=auth_headers,
        data={"title": "Test PDF", "description": "A test document"},
        files={"file": ("test.pdf", io.BytesIO(file_content), "application/pdf")},
    )
    assert upload_response.status_code == 201
    payload = upload_response.json()
    document_id = payload["document"]["id"]
    assert payload["version"]["version_number"] == 1
    assert payload["document"]["title"] == "Test PDF"

    list_response = await client.get("/api/v1/documents", headers=auth_headers)
    assert list_response.status_code == 200
    assert list_response.json()["total"] == 1

    content_response = await client.get(
        f"/api/v1/documents/{document_id}/content",
        headers=auth_headers,
    )
    assert content_response.status_code == 200
    assert content_response.content == file_content

    version_response = await client.post(
        f"/api/v1/documents/{document_id}/versions",
        headers=auth_headers,
        data={"change_notes": "Updated content"},
        files={"file": ("test-v2.pdf", io.BytesIO(b"%PDF-1.4 version 2"), "application/pdf")},
    )
    assert version_response.status_code == 201
    assert version_response.json()["version"]["version_number"] == 2

    versions_response = await client.get(
        f"/api/v1/documents/{document_id}/versions",
        headers=auth_headers,
    )
    assert versions_response.status_code == 200
    assert len(versions_response.json()) == 2


@pytest.mark.asyncio
async def test_delete_and_restore_document(
    client: AsyncClient,
    auth_headers: dict[str, str],
) -> None:
    upload_response = await client.post(
        "/api/v1/documents/upload",
        headers=auth_headers,
        files={"file": ("delete-me.txt", io.BytesIO(b"hello"), "text/plain")},
    )
    document_id = upload_response.json()["document"]["id"]

    delete_response = await client.delete(
        f"/api/v1/documents/{document_id}",
        headers=auth_headers,
    )
    assert delete_response.status_code == 204

    get_response = await client.get(
        f"/api/v1/documents/{document_id}",
        headers=auth_headers,
    )
    assert get_response.status_code == 404

    restore_response = await client.post(
        f"/api/v1/documents/{document_id}/restore",
        headers=auth_headers,
    )
    assert restore_response.status_code == 200
    assert restore_response.json()["title"] == "delete-me.txt"


@pytest.mark.asyncio
async def test_upload_document_in_folder(
    client: AsyncClient,
    auth_headers: dict[str, str],
) -> None:
    folder_response = await client.post(
        "/api/v1/folders",
        headers=auth_headers,
        json={"name": "Finance"},
    )
    folder_id = folder_response.json()["id"]

    upload_response = await client.post(
        "/api/v1/documents/upload",
        headers=auth_headers,
        data={"folder_id": folder_id},
        files={"file": ("report.pdf", io.BytesIO(b"%PDF-1.4 report"), "application/pdf")},
    )
    assert upload_response.status_code == 201
    assert upload_response.json()["document"]["folder_id"] == folder_id

    contents_response = await client.get(
        f"/api/v1/folders/{folder_id}/contents",
        headers=auth_headers,
    )
    assert contents_response.status_code == 200
    assert contents_response.json()["document_count"] == 1


@pytest.mark.asyncio
async def test_reject_invalid_file_type(
    client: AsyncClient,
    auth_headers: dict[str, str],
) -> None:
    response = await client.post(
        "/api/v1/documents/upload",
        headers=auth_headers,
        files={"file": ("malware.exe", io.BytesIO(b"bad"), "application/octet-stream")},
    )
    assert response.status_code == 422
