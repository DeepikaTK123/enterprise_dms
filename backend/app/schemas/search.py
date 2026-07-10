from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.document import DocumentResponse


class SearchRequest(BaseModel):
    q: str = Field(min_length=1, max_length=500)
    mode: str = Field(default="keyword", pattern="^(keyword|fulltext|semantic)$")
    folder_id: UUID | None = None
    mime_type: str | None = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    sort_by: str = Field(default="relevance", pattern="^(relevance|created_at|updated_at|title)$")
    sort_order: str = Field(default="desc", pattern="^(asc|desc)$")


class SearchResultItem(BaseModel):
    document: DocumentResponse
    score: float | None = None
    match_type: str


class SearchResponse(BaseModel):
    items: list[SearchResultItem]
    total: int
    page: int
    page_size: int
    mode: str
    query: str
