import hashlib
import re
from uuid import UUID

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.document_constants import DocumentStatus
from app.core.phase3_constants import AuditAction, ResourceType
from app.core.exceptions import NotFoundError, ValidationError
from app.core.file_validation import is_previewable, validate_upload
from app.models.document import Document
from app.models.document_version import DocumentVersion
from app.models.user import User
from app.repositories.document import DocumentRepository, DocumentVersionRepository
from app.repositories.folder import FolderRepository
from app.repositories.share import ShareRepository
from app.schemas.document import (
    DocumentListResponse,
    DocumentResponse,
    DocumentUpdate,
    DocumentUploadResponse,
    DocumentVersionResponse,
    PresignedUrlResponse,
)
from app.services.access import (
    get_accessible_document,
    get_owner_filter,
    is_admin,
    require_document_download,
    require_document_edit,
)
from app.services.audit import AuditService
from app.services.folder import FolderService
from app.services.search import SearchService
from app.storage.base import StorageBackend
from app.storage.factory import get_storage_backend


def _sanitize_filename(filename: str) -> str:
    name = filename.rsplit("/", 1)[-1]
    name = re.sub(r"[^\w.\- ]", "_", name).strip()
    return name or "document"


def _build_s3_key(user_id: UUID, document_id: UUID, version_number: int, filename: str) -> str:
    safe_name = _sanitize_filename(filename)
    return f"users/{user_id}/documents/{document_id}/v{version_number}/{safe_name}"


class DocumentService:
    def __init__(
        self,
        session: AsyncSession,
        storage: StorageBackend | None = None,
    ) -> None:
        self.session = session
        self.document_repo = DocumentRepository(session)
        self.version_repo = DocumentVersionRepository(session)
        self.folder_repo = FolderRepository(session)
        self.folder_service = FolderService(session)
        self.share_repo = ShareRepository(session)
        self.audit_service = AuditService(session)
        self.search_service = SearchService(session)
        self.storage = storage or get_storage_backend()
        self.settings = get_settings()

    async def upload_document(
        self,
        user: User,
        file: UploadFile,
        *,
        title: str | None = None,
        description: str | None = None,
        folder_id: UUID | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> DocumentUploadResponse:
        validated = await validate_upload(file)
        await self.folder_service.validate_folder_for_user(user, folder_id)

        document = Document(
            title=(title or validated.filename).strip(),
            description=description,
            folder_id=folder_id,
            owner_id=user.id,
            status=DocumentStatus.ACTIVE,
        )
        await self.document_repo.create(document)

        content = await file.read()
        checksum = hashlib.sha256(content).hexdigest()
        version_number = 1
        s3_key = _build_s3_key(user.id, document.id, version_number, validated.filename)

        await self.storage.upload(s3_key, content, validated.mime_type)

        version = DocumentVersion(
            document_id=document.id,
            version_number=version_number,
            s3_key=s3_key,
            file_name=_sanitize_filename(validated.filename),
            original_file_name=validated.filename,
            mime_type=validated.mime_type,
            file_size_bytes=validated.size_bytes,
            checksum_sha256=checksum,
            uploaded_by=user.id,
        )
        created_version = await self.version_repo.create(version)

        document.current_version_id = created_version.id
        await self.document_repo.update(document)

        refreshed = await self.document_repo.get_by_id(document.id)
        if not refreshed:
            raise NotFoundError("Document")

        await self.search_service.index_document(
            document_id=refreshed.id,
            version_id=created_version.id,
            title=refreshed.title,
            description=refreshed.description,
        )
        await self.audit_service.log(
            action=AuditAction.DOCUMENT_UPLOAD,
            resource_type=ResourceType.DOCUMENT,
            resource_id=refreshed.id,
            user=user,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={"file_name": validated.filename, "mime_type": validated.mime_type},
        )

        from app.tasks.enqueue import enqueue_document_ai_processing

        await enqueue_document_ai_processing(str(refreshed.id))

        return DocumentUploadResponse(
            document=DocumentResponse.model_validate(refreshed),
            version=DocumentVersionResponse.model_validate(created_version),
        )

    async def upload_new_version(
        self,
        user: User,
        document_id: UUID,
        file: UploadFile,
        *,
        change_notes: str | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> DocumentUploadResponse:
        document = await get_accessible_document(self.session, user, document_id)
        await require_document_edit(self.session, user, document)
        validated = await validate_upload(file)

        content = await file.read()
        checksum = hashlib.sha256(content).hexdigest()
        version_number = await self.version_repo.get_latest_version_number(document.id) + 1
        s3_key = _build_s3_key(document.owner_id, document.id, version_number, validated.filename)

        await self.storage.upload(s3_key, content, validated.mime_type)

        version = DocumentVersion(
            document_id=document.id,
            version_number=version_number,
            s3_key=s3_key,
            file_name=_sanitize_filename(validated.filename),
            original_file_name=validated.filename,
            mime_type=validated.mime_type,
            file_size_bytes=validated.size_bytes,
            checksum_sha256=checksum,
            change_notes=change_notes,
            uploaded_by=user.id,
        )
        created_version = await self.version_repo.create(version)

        document.current_version_id = created_version.id
        await self.document_repo.update(document)

        refreshed = await self.document_repo.get_by_id(document.id)
        if not refreshed:
            raise NotFoundError("Document")

        await self.search_service.index_document(
            document_id=refreshed.id,
            version_id=created_version.id,
            title=refreshed.title,
            description=refreshed.description,
        )
        await self.audit_service.log(
            action=AuditAction.DOCUMENT_VERSION_UPLOAD,
            resource_type=ResourceType.DOCUMENT,
            resource_id=refreshed.id,
            user=user,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={"version_number": version_number},
        )

        return DocumentUploadResponse(
            document=DocumentResponse.model_validate(refreshed),
            version=DocumentVersionResponse.model_validate(created_version),
        )

    async def list_documents(
        self,
        user: User,
        *,
        folder_id: UUID | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> DocumentListResponse:
        if folder_id:
            await self.folder_service.validate_folder_for_user(user, folder_id)

        shared_ids = []
        if not is_admin(user):
            shared_ids = await self.share_repo.get_shared_document_ids(user.id)

        documents, total = await self.document_repo.list_documents(
            owner_id=get_owner_filter(user) or user.id if not is_admin(user) else None,
            shared_document_ids=shared_ids if not is_admin(user) else None,
            folder_id=folder_id,
            search=search,
            page=page,
            page_size=page_size,
        )
        return DocumentListResponse(
            items=[DocumentResponse.model_validate(doc) for doc in documents],
            total=total,
            page=page,
            page_size=page_size,
        )

    async def list_trash(
        self,
        user: User,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> DocumentListResponse:
        owner_id = None if is_admin(user) else user.id
        documents, total = await self.document_repo.list_documents(
            owner_id=owner_id,
            page=page,
            page_size=page_size,
            include_deleted=True,
            deleted_only=True,
        )
        return DocumentListResponse(
            items=[DocumentResponse.model_validate(doc) for doc in documents],
            total=total,
            page=page,
            page_size=page_size,
        )

    async def get_document(self, user: User, document_id: UUID) -> DocumentResponse:
        document = await get_accessible_document(self.session, user, document_id)
        return DocumentResponse.model_validate(document)

    async def update_document(
        self,
        user: User,
        document_id: UUID,
        data: DocumentUpdate,
        *,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> DocumentResponse:
        document = await get_accessible_document(self.session, user, document_id)
        await require_document_edit(self.session, user, document)

        if data.folder_id is not None:
            await self.folder_service.validate_folder_for_user(user, data.folder_id)

        if data.title is not None:
            document.title = data.title.strip()
        if data.description is not None:
            document.description = data.description
        if data.folder_id is not None:
            document.folder_id = data.folder_id

        updated = await self.document_repo.update(document)

        await self.audit_service.log(
            action=AuditAction.DOCUMENT_UPDATE,
            resource_type=ResourceType.DOCUMENT,
            resource_id=document.id,
            user=user,
            ip_address=ip_address,
            user_agent=user_agent,
        )

        return DocumentResponse.model_validate(updated)

    async def delete_document(
        self,
        user: User,
        document_id: UUID,
        *,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> None:
        document = await get_accessible_document(self.session, user, document_id)
        await require_document_edit(self.session, user, document)
        await self.document_repo.soft_delete(document)

        await self.audit_service.log(
            action=AuditAction.DOCUMENT_DELETE,
            resource_type=ResourceType.DOCUMENT,
            resource_id=document.id,
            user=user,
            ip_address=ip_address,
            user_agent=user_agent,
        )

    async def restore_document(
        self,
        user: User,
        document_id: UUID,
        *,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> DocumentResponse:
        document = await self.document_repo.get_by_id(document_id, include_deleted=True)
        if not document or not document.is_deleted:
            raise NotFoundError("Deleted document")
        await require_document_edit(self.session, user, document)
        restored = await self.document_repo.restore(document)
        refreshed = await self.document_repo.get_by_id(restored.id)
        if not refreshed:
            raise NotFoundError("Document")

        await self.audit_service.log(
            action=AuditAction.DOCUMENT_RESTORE,
            resource_type=ResourceType.DOCUMENT,
            resource_id=document.id,
            user=user,
            ip_address=ip_address,
            user_agent=user_agent,
        )

        return DocumentResponse.model_validate(refreshed)

    async def list_versions(self, user: User, document_id: UUID) -> list[DocumentVersionResponse]:
        await get_accessible_document(self.session, user, document_id)
        versions = await self.version_repo.list_by_document(document_id)
        return [DocumentVersionResponse.model_validate(version) for version in versions]

    async def get_download_url(
        self,
        user: User,
        document_id: UUID,
        *,
        version_id: UUID | None = None,
    ) -> PresignedUrlResponse:
        document = await get_accessible_document(self.session, user, document_id)
        await require_document_download(self.session, user, document)
        version = await self._resolve_version(document, version_id)
        filename = version.original_file_name
        url = await self.storage.generate_presigned_url(
            version.s3_key,
            expires_in=self.settings.presigned_url_expire_seconds,
            response_content_disposition=f'attachment; filename="{filename}"',
            response_content_type=version.mime_type,
        )
        return PresignedUrlResponse(url=url, expires_in=self.settings.presigned_url_expire_seconds)

    async def get_preview_url(
        self,
        user: User,
        document_id: UUID,
        *,
        version_id: UUID | None = None,
    ) -> PresignedUrlResponse:
        document = await get_accessible_document(self.session, user, document_id)
        version = await self._resolve_version(document, version_id)
        if not is_previewable(version.mime_type):
            raise ValidationError(f"Preview is not supported for MIME type '{version.mime_type}'")

        filename = version.original_file_name
        url = await self.storage.generate_presigned_url(
            version.s3_key,
            expires_in=self.settings.presigned_url_expire_seconds,
            response_content_disposition=f'inline; filename="{filename}"',
            response_content_type=version.mime_type,
        )
        return PresignedUrlResponse(url=url, expires_in=self.settings.presigned_url_expire_seconds)

    async def download_bytes(
        self,
        user: User,
        document_id: UUID,
        *,
        version_id: UUID | None = None,
    ) -> tuple[bytes, DocumentVersion]:
        document = await get_accessible_document(self.session, user, document_id)
        await require_document_download(self.session, user, document)
        version = await self._resolve_version(document, version_id)
        content = await self.storage.download(version.s3_key)
        return content, version

    async def _resolve_version(
        self,
        document: Document,
        version_id: UUID | None,
    ) -> DocumentVersion:
        if version_id is None:
            if not document.current_version:
                raise NotFoundError("Document version")
            return document.current_version

        version = await self.version_repo.get_by_id(version_id)
        if not version or version.document_id != document.id:
            raise NotFoundError("Document version")
        return version
