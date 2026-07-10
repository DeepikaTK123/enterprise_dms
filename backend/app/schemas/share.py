from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime

from app.schemas.document import DocumentResponse


class ShareCreate(BaseModel):
    user_id: UUID
    permission: str = Field(default="view", pattern="^(view|download|edit)$")
    expires_at: datetime | None = None


class ShareResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_id: UUID
    shared_by: UUID
    shared_with_user_id: UUID
    permission: str
    expires_at: datetime | None
    created_at: datetime
    document: DocumentResponse | None = None


class FavoriteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    document_id: UUID
    created_at: datetime
    document: DocumentResponse | None = None


class FavoriteListResponse(BaseModel):
    items: list[FavoriteResponse]
    total: int
    page: int
    page_size: int
