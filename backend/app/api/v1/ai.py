from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.ai import (
    AIResultResponse,
    ChatRequest,
    ChatResponse,
    DuplicateDocumentResponse,
    ProcessAIResponse,
)
from app.schemas.notification import (
    NotificationListResponse,
    NotificationResponse,
    RecentDocumentsResponse,
)
from app.services.ai import AIService
from app.services.notification import NotificationService
from app.tasks.document_ai import process_document_ai_task

router = APIRouter()


@router.get("/documents/{document_id}/ai", response_model=AIResultResponse)
async def get_document_ai(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AIResultResponse:
    return await AIService(db).get_ai_result(current_user, document_id)


@router.post("/documents/{document_id}/ai/process", response_model=ProcessAIResponse)
async def process_document_ai(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProcessAIResponse:
    await AIService(db).get_ai_result(current_user, document_id)
    task = process_document_ai_task.delay(str(document_id))
    return ProcessAIResponse(message="AI processing started", task_id=task.id)


@router.get("/documents/{document_id}/duplicates", response_model=list[DuplicateDocumentResponse])
async def find_duplicate_documents(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[DuplicateDocumentResponse]:
    return await AIService(db).find_duplicates(current_user, document_id)


@router.post("/documents/{document_id}/chat", response_model=ChatResponse)
async def chat_with_document(
    document_id: UUID,
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ChatResponse:
    return await AIService(db).chat_with_document(current_user, document_id, payload.message)


@router.get("/notifications", response_model=NotificationListResponse)
async def list_notifications(
    unread_only: bool = False,
    page: int = 1,
    page_size: int = 20,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> NotificationListResponse:
    return await NotificationService(db).list_notifications(
        current_user,
        unread_only=unread_only,
        page=page,
        page_size=page_size,
    )


@router.patch("/notifications/{notification_id}/read", response_model=NotificationResponse)
async def mark_notification_read(
    notification_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> NotificationResponse:
    return await NotificationService(db).mark_read(current_user, notification_id)


@router.post("/notifications/read-all", status_code=204)
async def mark_all_notifications_read(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    await NotificationService(db).mark_all_read(current_user)


@router.get("/recent-documents", response_model=RecentDocumentsResponse)
async def list_recent_documents(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RecentDocumentsResponse:
    return await NotificationService(db).list_recent(current_user)


@router.post("/documents/{document_id}/recent", status_code=204)
async def record_recent_document(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    await NotificationService(db).record_recent(current_user, document_id)
