from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import RoleName
from app.core.exceptions import ForbiddenError, NotFoundError
from app.core.phase3_constants import SharePermission
from app.models.document import Document
from app.models.folder import Folder
from app.models.user import User
from app.repositories.document import DocumentRepository
from app.repositories.share import ShareRepository


def is_admin(user: User) -> bool:
    return user.role.name == RoleName.ADMIN


async def user_can_access_document(
    session: AsyncSession,
    user: User,
    document: Document,
) -> bool:
    if is_admin(user) or document.owner_id == user.id:
        return True
    share = await ShareRepository(session).get_active_share(document.id, user.id)
    return share is not None


async def user_can_download_document(
    session: AsyncSession,
    user: User,
    document: Document,
) -> bool:
    if is_admin(user) or document.owner_id == user.id:
        return True
    share = await ShareRepository(session).get_active_share(document.id, user.id)
    if not share:
        return False
    repo = ShareRepository(session)
    return repo.permission_allows(share, SharePermission.DOWNLOAD) or repo.permission_allows(
        share, SharePermission.EDIT
    )


async def user_can_edit_document(
    session: AsyncSession,
    user: User,
    document: Document,
) -> bool:
    if is_admin(user) or document.owner_id == user.id:
        return True
    share = await ShareRepository(session).get_active_share(document.id, user.id)
    if not share:
        return False
    return ShareRepository(session).permission_allows(share, SharePermission.EDIT)


def can_access_folder(user: User, folder: Folder) -> bool:
    return is_admin(user) or folder.owner_id == user.id


def require_folder_access(user: User, folder: Folder) -> None:
    if not can_access_folder(user, folder):
        raise ForbiddenError("You do not have access to this folder")


async def require_document_access(
    session: AsyncSession,
    user: User,
    document: Document,
) -> None:
    if not await user_can_access_document(session, user, document):
        raise ForbiddenError("You do not have access to this document")


async def require_document_download(
    session: AsyncSession,
    user: User,
    document: Document,
) -> None:
    if not await user_can_download_document(session, user, document):
        raise ForbiddenError("You do not have permission to download this document")


async def require_document_edit(
    session: AsyncSession,
    user: User,
    document: Document,
) -> None:
    if not await user_can_edit_document(session, user, document):
        raise ForbiddenError("You do not have permission to edit this document")


async def get_accessible_document(
    session: AsyncSession,
    user: User,
    document_id: UUID,
    *,
    include_deleted: bool = False,
) -> Document:
    document = await DocumentRepository(session).get_by_id(
        document_id,
        include_deleted=include_deleted,
    )
    if not document:
        raise NotFoundError("Document")
    await require_document_access(session, user, document)
    return document


def get_owner_filter(user: User) -> UUID | None:
    if is_admin(user):
        return None
    return user.id
