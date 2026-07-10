from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.schemas.document import DocumentResponse


class DashboardCategoryItem(BaseModel):
    name: str
    count: int


class DashboardContributor(BaseModel):
    name: str
    bytes: int


class DashboardStorageMonth(BaseModel):
    month: str
    bytes: int


class DashboardActivityItem(BaseModel):
    id: UUID
    action: str
    text: str
    created_at: datetime


class DashboardAIInsights(BaseModel):
    duplicates: int
    unclassified: int
    large_documents: int
    pending_ai: int


class DashboardRecentDocument(BaseModel):
    document: DocumentResponse
    owner_name: str
    classification: str | None = None


class DashboardStatsResponse(BaseModel):
    total_documents: int
    total_folders: int
    total_tags: int
    storage_bytes: int
    documents_added_this_month: int
    folders_added_this_month: int
    categories: list[DashboardCategoryItem]
    ai_insights: DashboardAIInsights
    storage_by_month: list[DashboardStorageMonth]
    top_contributors: list[DashboardContributor]
    recent_documents: list[DashboardRecentDocument]
    recent_activity: list[DashboardActivityItem]
