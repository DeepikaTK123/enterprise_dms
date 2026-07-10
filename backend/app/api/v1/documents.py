from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.document import (
    DocumentListResponse,
    DocumentResponse,
    DocumentUpdate,
    DocumentUploadResponse,
    DocumentVersionResponse,
    PresignedUrlResponse,
)
from app.schemas.folder import FolderContentsResponse, FolderCreate, FolderResponse, FolderUpdate
from app.services.document import DocumentService
from app.services.folder import FolderService

router = APIRouter()


def _client_meta(request: Request) -> dict[str, str | None]:
    return {
        "ip_address": request.client.host if request.client else None,
        "user_agent": request.headers.get("user-agent"),
    }


# --- Folders ---


@router.post("/folders", response_model=FolderResponse, status_code=201)
async def create_folder(
    payload: FolderCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FolderResponse:
    return await FolderService(db).create_folder(current_user, payload)


@router.get("/folders", response_model=list[FolderResponse])
async def list_folders(
    parent_id: UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[FolderResponse]:
    return await FolderService(db).list_folders(current_user, parent_id=parent_id)


@router.get("/folders/{folder_id}", response_model=FolderResponse)
async def get_folder(
    folder_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FolderResponse:
    return await FolderService(db).get_folder(current_user, folder_id)


@router.get("/folders/{folder_id}/contents", response_model=FolderContentsResponse)
async def get_folder_contents(
    folder_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FolderContentsResponse:
    return await FolderService(db).get_folder_contents(current_user, folder_id)


@router.patch("/folders/{folder_id}", response_model=FolderResponse)
async def update_folder(
    folder_id: UUID,
    payload: FolderUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FolderResponse:
    return await FolderService(db).update_folder(current_user, folder_id, payload)


@router.delete("/folders/{folder_id}", status_code=204)
async def delete_folder(
    folder_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    await FolderService(db).delete_folder(current_user, folder_id)


# --- Documents ---


@router.post("/documents/upload", response_model=DocumentUploadResponse, status_code=201)
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    title: str | None = Form(default=None),
    description: str | None = Form(default=None),
    folder_id: UUID | None = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DocumentUploadResponse:
    return await DocumentService(db).upload_document(
        current_user,
        file,
        title=title,
        description=description,
        folder_id=folder_id,
        **_client_meta(request),
    )


@router.get("/documents", response_model=DocumentListResponse)
async def list_documents(
    folder_id: UUID | None = Query(default=None),
    search: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DocumentListResponse:
    return await DocumentService(db).list_documents(
        current_user,
        folder_id=folder_id,
        search=search,
        page=page,
        page_size=page_size,
    )


@router.get("/documents/trash", response_model=DocumentListResponse)
async def list_trash_documents(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DocumentListResponse:
    return await DocumentService(db).list_trash(
        current_user,
        page=page,
        page_size=page_size,
    )


@router.get("/documents/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    return await DocumentService(db).get_document(current_user, document_id)


@router.patch("/documents/{document_id}", response_model=DocumentResponse)
async def update_document(
    document_id: UUID,
    payload: DocumentUpdate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    return await DocumentService(db).update_document(
        current_user,
        document_id,
        payload,
        **_client_meta(request),
    )


@router.delete("/documents/{document_id}", status_code=204)
async def delete_document(
    document_id: UUID,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    await DocumentService(db).delete_document(current_user, document_id, **_client_meta(request))


@router.post("/documents/{document_id}/restore", response_model=DocumentResponse)
async def restore_document(
    document_id: UUID,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    return await DocumentService(db).restore_document(
        current_user,
        document_id,
        **_client_meta(request),
    )


@router.post("/documents/{document_id}/versions", response_model=DocumentUploadResponse, status_code=201)
async def upload_document_version(
    document_id: UUID,
    request: Request,
    file: UploadFile = File(...),
    change_notes: str | None = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DocumentUploadResponse:
    return await DocumentService(db).upload_new_version(
        current_user,
        document_id,
        file,
        change_notes=change_notes,
        **_client_meta(request),
    )


@router.get("/documents/{document_id}/versions", response_model=list[DocumentVersionResponse])
async def list_document_versions(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[DocumentVersionResponse]:
    return await DocumentService(db).list_versions(current_user, document_id)


@router.get("/documents/{document_id}/download", response_model=PresignedUrlResponse)
async def get_download_url(
    document_id: UUID,
    version_id: UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PresignedUrlResponse:
    return await DocumentService(db).get_download_url(
        current_user,
        document_id,
        version_id=version_id,
    )


@router.get("/documents/{document_id}/preview", response_model=PresignedUrlResponse)
async def get_preview_url(
    document_id: UUID,
    version_id: UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PresignedUrlResponse:
    return await DocumentService(db).get_preview_url(
        current_user,
        document_id,
        version_id=version_id,
    )


@router.get("/documents/{document_id}/content")
async def download_document_content(
    document_id: UUID,
    version_id: UUID | None = Query(default=None),
    inline: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    content, version = await DocumentService(db).download_bytes(
        current_user,
        document_id,
        version_id=version_id,
    )
    disposition = "inline" if inline else "attachment"
    return StreamingResponse(
        iter([content]),
        media_type=version.mime_type,
        headers={
            "Content-Disposition": f'{disposition}; filename="{version.original_file_name}"',
            "Content-Length": str(version.file_size_bytes),
        },
    )
