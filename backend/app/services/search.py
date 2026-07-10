from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.factory import get_embedding_provider
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.core.phase3_constants import AuditAction, ResourceType, SearchMode
from app.models.user import User
from app.repositories.search import SearchRepository
from app.repositories.share import ShareRepository
from app.schemas.document import DocumentResponse
from app.schemas.search import SearchResponse, SearchResultItem
from app.services.access import is_admin
from app.services.audit import AuditService


class SearchService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.search_repo = SearchRepository(session)
        self.share_repo = ShareRepository(session)
        self.audit_service = AuditService(session)

    async def search_documents(
        self,
        user: User,
        *,
        query: str,
        mode: str = SearchMode.KEYWORD,
        folder_id: UUID | None = None,
        mime_type: str | None = None,
        page: int = 1,
        page_size: int = 20,
        sort_by: str = "relevance",
        sort_order: str = "desc",
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> SearchResponse:
        shared_ids = await self.share_repo.get_shared_document_ids(user.id)
        admin = is_admin(user)

        if mode == SearchMode.FULLTEXT:
            results, total = await self.search_repo.fulltext_search(
                query,
                user_id=user.id,
                is_admin=admin,
                shared_document_ids=shared_ids,
                folder_id=folder_id,
                page=page,
                page_size=page_size,
            )
        elif mode == SearchMode.SEMANTIC:
            provider = get_embedding_provider()
            query_embedding = await provider.embed_text(query)
            results, total = await self.search_repo.semantic_search(
                query_embedding,
                user_id=user.id,
                is_admin=admin,
                shared_document_ids=shared_ids,
                folder_id=folder_id,
                page=page,
                page_size=page_size,
            )
        else:
            results, total = await self.search_repo.keyword_search(
                query,
                user_id=user.id,
                is_admin=admin,
                shared_document_ids=shared_ids,
                folder_id=folder_id,
                mime_type=mime_type,
                page=page,
                page_size=page_size,
            )

        if sort_by in {"created_at", "updated_at", "title"} and mode == SearchMode.KEYWORD:
            reverse = sort_order == "desc"
            results.sort(key=lambda item: getattr(item[0], sort_by), reverse=reverse)

        await self.audit_service.log(
            action=AuditAction.DOCUMENT_SEARCH,
            resource_type=ResourceType.DOCUMENT,
            user=user,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={"query": query, "mode": mode, "result_count": total},
        )

        return SearchResponse(
            items=[
                SearchResultItem(
                    document=DocumentResponse.model_validate(document),
                    score=score,
                    match_type=mode,
                )
                for document, score in results
            ],
            total=total,
            page=page,
            page_size=page_size,
            mode=mode,
            query=query,
        )

    async def index_document(
        self,
        *,
        document_id: UUID,
        version_id: UUID,
        title: str,
        description: str | None,
    ) -> None:
        provider = get_embedding_provider()
        text = f"{title}\n{description or ''}".strip()
        embedding = await provider.embed_text(text)
        await self.search_repo.upsert_embedding(
            document_id=document_id,
            version_id=version_id,
            embedding=embedding,
            chunk_text=text,
        )
