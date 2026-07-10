from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DocumentVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_id: UUID
    version_number: int
    file_name: str
    original_file_name: str
    mime_type: str
    file_size_bytes: int
    checksum_sha256: str
    change_notes: str | None
    uploaded_by: UUID
    created_at: datetime


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    description: str | None
    status: str
    folder_id: UUID | None
    owner_id: UUID
    current_version: DocumentVersionResponse | None
    created_at: datetime
    updated_at: datetime


class DocumentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    folder_id: UUID | None = None


class DocumentListResponse(BaseModel):
    items: list[DocumentResponse]
    total: int
    page: int
    page_size: int


class DocumentUploadResponse(BaseModel):
    document: DocumentResponse
    version: DocumentVersionResponse


class PresignedUrlResponse(BaseModel):
    url: str
    expires_in: int
