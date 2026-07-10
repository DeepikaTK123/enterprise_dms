from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_admin
from app.db.session import get_db
from app.models.user import User
from app.schemas.audit_log import AuditLogListResponse
from app.schemas.search import SearchResponse
from app.schemas.share import FavoriteListResponse, FavoriteResponse, ShareCreate, ShareResponse
from app.services.audit import AuditService
from app.services.favorite import FavoriteService
from app.services.search import SearchService
from app.services.share import ShareService

router = APIRouter()


def _client_meta(request: Request) -> dict[str, str | None]:
    return {
        "ip_address": request.client.host if request.client else None,
        "user_agent": request.headers.get("user-agent"),
    }


# --- Search ---


@router.get("/search/documents", response_model=SearchResponse)
async def search_documents(
    request: Request,
    q: str = Query(min_length=1, max_length=500),
    mode: str = Query(default="keyword", pattern="^(keyword|fulltext|semantic)$"),
    folder_id: UUID | None = Query(default=None),
    mime_type: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    sort_by: str = Query(default="relevance", pattern="^(relevance|created_at|updated_at|title)$"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SearchResponse:
    return await SearchService(db).search_documents(
        current_user,
        query=q,
        mode=mode,
        folder_id=folder_id,
        mime_type=mime_type,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
        **_client_meta(request),
    )


# --- Sharing ---


@router.post("/documents/{document_id}/shares", response_model=ShareResponse, status_code=201)
async def share_document(
    document_id: UUID,
    payload: ShareCreate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ShareResponse:
    return await ShareService(db).share_document(
        current_user,
        document_id,
        payload,
        **_client_meta(request),
    )


@router.get("/documents/{document_id}/shares", response_model=list[ShareResponse])
async def list_document_shares(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ShareResponse]:
    return await ShareService(db).list_document_shares(current_user, document_id)


@router.delete("/shares/{share_id}", status_code=204)
async def revoke_share(
    share_id: UUID,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    await ShareService(db).revoke_share(current_user, share_id, **_client_meta(request))


@router.get("/shared-with-me", response_model=list[ShareResponse])
async def list_shared_with_me(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ShareResponse]:
    return await ShareService(db).list_shared_with_me(current_user)


# --- Favorites ---


@router.post("/documents/{document_id}/favorite", response_model=FavoriteResponse, status_code=201)
async def add_favorite(
    document_id: UUID,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FavoriteResponse:
    return await FavoriteService(db).add_favorite(
        current_user,
        document_id,
        **_client_meta(request),
    )


@router.delete("/documents/{document_id}/favorite", status_code=204)
async def remove_favorite(
    document_id: UUID,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    await FavoriteService(db).remove_favorite(
        current_user,
        document_id,
        **_client_meta(request),
    )


@router.get("/favorites", response_model=FavoriteListResponse)
async def list_favorites(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FavoriteListResponse:
    return await FavoriteService(db).list_favorites(
        current_user,
        page=page,
        page_size=page_size,
    )


# --- Audit Logs ---


@router.get("/audit-logs", response_model=AuditLogListResponse)
async def list_audit_logs(
    user_id: UUID | None = Query(default=None),
    action: str | None = Query(default=None),
    resource_type: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> AuditLogListResponse:
    return await AuditService(db).list_logs(
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        page=page,
        page_size=page_size,
    )


@router.get("/audit-logs/me", response_model=AuditLogListResponse)
async def list_my_audit_logs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AuditLogListResponse:
    return await AuditService(db).list_logs(
        user_id=current_user.id,
        page=page,
        page_size=page_size,
    )
