from calendar import month_abbr
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.core.ai_constants import AIProcessingStatus
from app.core.phase3_constants import AuditAction
from app.models.ai import DocumentAIResult, DocumentTag, Tag
from app.models.audit_log import AuditLog
from app.models.document import Document
from app.models.document_version import DocumentVersion
from app.models.folder import Folder
from app.models.user import User
from app.repositories.share import ShareRepository
from app.schemas.dashboard import (
    DashboardActivityItem,
    DashboardAIInsights,
    DashboardCategoryItem,
    DashboardContributor,
    DashboardRecentDocument,
    DashboardStatsResponse,
    DashboardStorageMonth,
)
from app.schemas.document import DocumentResponse
from app.services.access import is_admin
from app.services.notification import NotificationService


LARGE_FILE_BYTES = 5 * 1024 * 1024


class DashboardService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_stats(self, user: User) -> DashboardStatsResponse:
        doc_ids = await self._accessible_document_ids(user)
        folder_filter = None if is_admin(user) else user.id

        total_documents = await self._count_documents(doc_ids)
        total_folders = await self._count_folders(folder_filter)
        total_tags = await self._count_tags(doc_ids)
        storage_bytes = await self._sum_storage(doc_ids)
        documents_added_this_month = await self._count_documents_added_this_month(doc_ids)
        folders_added_this_month = await self._count_folders_added_this_month(folder_filter)

        categories = await self._category_breakdown(doc_ids)
        ai_insights = await self._ai_insights(doc_ids)
        storage_by_month = await self._storage_by_month(doc_ids)
        top_contributors = await self._top_contributors(doc_ids)
        recent_documents = await self._recent_documents(user)
        recent_activity = await self._recent_activity(user)

        return DashboardStatsResponse(
            total_documents=total_documents,
            total_folders=total_folders,
            total_tags=total_tags,
            storage_bytes=storage_bytes,
            documents_added_this_month=documents_added_this_month,
            folders_added_this_month=folders_added_this_month,
            categories=categories,
            ai_insights=ai_insights,
            storage_by_month=storage_by_month,
            top_contributors=top_contributors,
            recent_documents=recent_documents,
            recent_activity=recent_activity,
        )

    async def _accessible_document_ids(self, user: User) -> list[UUID] | None:
        if is_admin(user):
            return None

        shared_ids = await ShareRepository(self.session).get_shared_document_ids(user.id)
        query = select(Document.id).where(Document.deleted_at.is_(None))
        if shared_ids:
            query = query.where(or_(Document.owner_id == user.id, Document.id.in_(shared_ids)))
        else:
            query = query.where(Document.owner_id == user.id)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    def _document_filter(self, doc_ids: list[UUID] | None):
        filters = [Document.deleted_at.is_(None)]
        if doc_ids is not None:
            filters.append(Document.id.in_(doc_ids) if doc_ids else Document.id.is_(None))
        return filters

    async def _count_documents(self, doc_ids: list[UUID] | None) -> int:
        query = select(func.count()).select_from(Document).where(*self._document_filter(doc_ids))
        return (await self.session.execute(query)).scalar_one()

    async def _count_folders(self, owner_id: UUID | None) -> int:
        query = select(func.count()).select_from(Folder).where(Folder.deleted_at.is_(None))
        if owner_id is not None:
            query = query.where(Folder.owner_id == owner_id)
        return (await self.session.execute(query)).scalar_one()

    async def _count_tags(self, doc_ids: list[UUID] | None) -> int:
        query = select(func.count(func.distinct(Tag.id))).select_from(Tag).join(DocumentTag)
        if doc_ids is not None:
            if not doc_ids:
                return 0
            query = query.where(DocumentTag.document_id.in_(doc_ids))
        return (await self.session.execute(query)).scalar_one()

    async def _sum_storage(self, doc_ids: list[UUID] | None) -> int:
        query = (
            select(func.coalesce(func.sum(DocumentVersion.file_size_bytes), 0))
            .select_from(Document)
            .join(DocumentVersion, Document.current_version_id == DocumentVersion.id)
            .where(*self._document_filter(doc_ids))
        )
        return int((await self.session.execute(query)).scalar_one())

    async def _count_documents_added_this_month(self, doc_ids: list[UUID] | None) -> int:
        start = datetime.now(tz=UTC).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        query = select(func.count()).select_from(Document).where(
            *self._document_filter(doc_ids),
            Document.created_at >= start,
        )
        return (await self.session.execute(query)).scalar_one()

    async def _count_folders_added_this_month(self, owner_id: UUID | None) -> int:
        start = datetime.now(tz=UTC).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        query = select(func.count()).select_from(Folder).where(
            Folder.deleted_at.is_(None),
            Folder.created_at >= start,
        )
        if owner_id is not None:
            query = query.where(Folder.owner_id == owner_id)
        return (await self.session.execute(query)).scalar_one()

    async def _category_breakdown(self, doc_ids: list[UUID] | None) -> list[DashboardCategoryItem]:
        query = (
            select(
                func.coalesce(DocumentAIResult.classification, "Unclassified").label("name"),
                func.count().label("count"),
            )
            .select_from(Document)
            .outerjoin(DocumentAIResult, DocumentAIResult.document_id == Document.id)
            .where(*self._document_filter(doc_ids))
            .group_by("name")
            .order_by(func.count().desc())
        )
        rows = (await self.session.execute(query)).all()
        return [
            DashboardCategoryItem(name=str(name).title(), count=int(count))
            for name, count in rows
        ]

    async def _ai_insights(self, doc_ids: list[UUID] | None) -> DashboardAIInsights:
        doc_filter = self._document_filter(doc_ids)

        unclassified_query = (
            select(func.count())
            .select_from(Document)
            .outerjoin(DocumentAIResult, DocumentAIResult.document_id == Document.id)
            .where(*doc_filter, or_(DocumentAIResult.classification.is_(None), DocumentAIResult.classification == ""))
        )
        unclassified = (await self.session.execute(unclassified_query)).scalar_one()

        pending_query = (
            select(func.count())
            .select_from(Document)
            .join(DocumentAIResult, DocumentAIResult.document_id == Document.id)
            .where(
                *doc_filter,
                DocumentAIResult.status.in_(
                    [AIProcessingStatus.PENDING, AIProcessingStatus.PROCESSING, AIProcessingStatus.FAILED]
                ),
            )
        )
        pending_ai = (await self.session.execute(pending_query)).scalar_one()

        large_query = (
            select(func.count())
            .select_from(Document)
            .join(DocumentVersion, Document.current_version_id == DocumentVersion.id)
            .where(*doc_filter, DocumentVersion.file_size_bytes >= LARGE_FILE_BYTES)
        )
        large_documents = (await self.session.execute(large_query)).scalar_one()

        duplicates = await self._count_duplicate_documents(doc_ids)

        return DashboardAIInsights(
            duplicates=duplicates,
            unclassified=unclassified,
            large_documents=large_documents,
            pending_ai=pending_ai,
        )

    async def _count_duplicate_documents(self, doc_ids: list[UUID] | None) -> int:
        checksum_query = (
            select(DocumentVersion.checksum_sha256, func.count().label("cnt"))
            .select_from(Document)
            .join(DocumentVersion, Document.current_version_id == DocumentVersion.id)
            .where(*self._document_filter(doc_ids))
            .group_by(DocumentVersion.checksum_sha256)
            .having(func.count() > 1)
        )
        duplicate_groups = (await self.session.execute(checksum_query)).all()
        return sum(int(count) for _, count in duplicate_groups)

    async def _storage_by_month(self, doc_ids: list[UUID] | None) -> list[DashboardStorageMonth]:
        now = datetime.now(tz=UTC)
        months: list[DashboardStorageMonth] = []
        for months_ago in range(5, -1, -1):
            month_start = self._subtract_months(now, months_ago).replace(
                day=1, hour=0, minute=0, second=0, microsecond=0
            )
            month_end = self._subtract_months(now, months_ago - 1).replace(
                day=1, hour=0, minute=0, second=0, microsecond=0
            )

            query = (
                select(func.coalesce(func.sum(DocumentVersion.file_size_bytes), 0))
                .select_from(Document)
                .join(DocumentVersion, Document.current_version_id == DocumentVersion.id)
                .where(
                    *self._document_filter(doc_ids),
                    Document.created_at >= month_start,
                    Document.created_at < month_end,
                )
            )
            total = int((await self.session.execute(query)).scalar_one())
            months.append(DashboardStorageMonth(month=month_abbr[month_start.month], bytes=total))
        return months

    @staticmethod
    def _subtract_months(value: datetime, months: int) -> datetime:
        month_index = value.month - 1 - months
        year = value.year + month_index // 12
        month = month_index % 12 + 1
        return value.replace(year=year, month=month)

    async def _top_contributors(self, doc_ids: list[UUID] | None) -> list[DashboardContributor]:
        query = (
            select(
                User.full_name,
                func.coalesce(func.sum(DocumentVersion.file_size_bytes), 0).label("bytes"),
            )
            .select_from(Document)
            .join(User, Document.owner_id == User.id)
            .join(DocumentVersion, Document.current_version_id == DocumentVersion.id)
            .where(*self._document_filter(doc_ids))
            .group_by(User.full_name)
            .order_by(func.sum(DocumentVersion.file_size_bytes).desc())
            .limit(5)
        )
        rows = (await self.session.execute(query)).all()
        if not rows:
            return []

        return [
            DashboardContributor(name=row.full_name, bytes=int(row.bytes))
            for row in rows
        ]

    async def _recent_documents(self, user: User) -> list[DashboardRecentDocument]:
        recent = await NotificationService(self.session).list_recent(user, limit=5)
        if recent.items:
            return await self._enrich_documents(recent.items)

        query = (
            select(Document)
            .options(
                joinedload(Document.current_version),
                joinedload(Document.owner),
            )
            .where(*self._document_filter(await self._accessible_document_ids(user)))
            .order_by(Document.updated_at.desc())
            .limit(5)
        )
        documents = list((await self.session.execute(query)).unique().scalars().all())
        return await self._enrich_documents([DocumentResponse.model_validate(doc) for doc in documents])

    async def _enrich_documents(self, documents: list[DocumentResponse]) -> list[DashboardRecentDocument]:
        if not documents:
            return []

        doc_ids = [doc.id for doc in documents]
        owners = await self.session.execute(
            select(Document.id, User.full_name)
            .join(User, Document.owner_id == User.id)
            .where(Document.id.in_(doc_ids))
        )
        owner_map = {row[0]: row[1] for row in owners.all()}

        ai_rows = await self.session.execute(
            select(DocumentAIResult.document_id, DocumentAIResult.classification).where(
                DocumentAIResult.document_id.in_(doc_ids)
            )
        )
        classification_map = {row[0]: row[1] for row in ai_rows.all()}

        return [
            DashboardRecentDocument(
                document=doc,
                owner_name=owner_map.get(doc.id, "Unknown"),
                classification=classification_map.get(doc.id),
            )
            for doc in documents
        ]

    async def _recent_activity(self, user: User) -> list[DashboardActivityItem]:
        query = select(AuditLog).order_by(AuditLog.created_at.desc()).limit(8)
        if not is_admin(user):
            query = query.where(AuditLog.user_id == user.id)

        logs = list((await self.session.execute(query)).scalars().all())
        user_names: dict[UUID, str] = {}
        user_ids = {log.user_id for log in logs if log.user_id}
        if user_ids:
            result = await self.session.execute(
                select(User.id, User.full_name).where(User.id.in_(user_ids))
            )
            user_names = {row[0]: row[1] for row in result.all()}

        return [
            DashboardActivityItem(
                id=log.id,
                action=log.action,
                text=self._format_activity(log, user_names.get(log.user_id, "Someone")),
                created_at=log.created_at,
            )
            for log in logs
        ]

    def _format_activity(self, log: AuditLog, actor: str) -> str:
        metadata = log.metadata_json or {}
        file_name = metadata.get("file_name") or metadata.get("title") or "a document"
        action_map = {
            AuditAction.DOCUMENT_UPLOAD: f"{actor} uploaded {file_name}",
            AuditAction.DOCUMENT_UPDATE: f"{actor} updated {file_name}",
            AuditAction.DOCUMENT_DELETE: f"{actor} deleted a document",
            AuditAction.DOCUMENT_RESTORE: f"{actor} restored a document",
            AuditAction.DOCUMENT_SHARE: f"{actor} shared a document",
            AuditAction.DOCUMENT_SHARE_REVOKE: f"{actor} revoked a document share",
            AuditAction.FOLDER_CREATE: f"{actor} created a folder",
            AuditAction.FAVORITE_ADD: f"{actor} added a favorite",
            AuditAction.DOCUMENT_SEARCH: f"{actor} searched documents",
            AuditAction.USER_LOGIN: f"{actor} signed in",
            AuditAction.USER_CREATE: f"{actor} created a user",
        }
        return action_map.get(log.action, f"{actor} performed {log.action.replace('.', ' ')}")
