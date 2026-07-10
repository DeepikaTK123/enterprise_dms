from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.models.folder import Folder
from app.models.user import User
from app.repositories.document import DocumentRepository
from app.repositories.folder import FolderRepository
from app.schemas.folder import FolderContentsResponse, FolderCreate, FolderResponse, FolderUpdate
from app.services.access import is_admin, require_folder_access


class FolderService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.folder_repo = FolderRepository(session)
        self.document_repo = DocumentRepository(session)

    async def create_folder(self, user: User, data: FolderCreate) -> FolderResponse:
        if data.parent_id:
            parent = await self.folder_repo.get_by_id(data.parent_id)
            if not parent:
                raise NotFoundError("Parent folder")
            require_folder_access(user, parent)

        existing = await self.folder_repo.find_by_name(user.id, data.name, data.parent_id)
        if existing:
            raise ConflictError("A folder with this name already exists in the target location")

        folder = Folder(
            name=data.name.strip(),
            description=data.description,
            parent_id=data.parent_id,
            owner_id=user.id,
        )
        created = await self.folder_repo.create(folder)
        return FolderResponse.model_validate(created)

    async def list_folders(
        self,
        user: User,
        *,
        parent_id: UUID | None = None,
    ) -> list[FolderResponse]:
        owner_id = user.id if not is_admin(user) else user.id
        if is_admin(user) and parent_id:
            parent = await self.folder_repo.get_by_id(parent_id)
            if parent:
                owner_id = parent.owner_id

        folders = await self.folder_repo.list_by_owner(owner_id, parent_id=parent_id)
        if not is_admin(user):
            folders = [folder for folder in folders if folder.owner_id == user.id]
        return [FolderResponse.model_validate(folder) for folder in folders]

    async def get_folder(self, user: User, folder_id: UUID) -> FolderResponse:
        folder = await self._get_accessible_folder(user, folder_id)
        return FolderResponse.model_validate(folder)

    async def get_folder_contents(self, user: User, folder_id: UUID) -> FolderContentsResponse:
        folder = await self._get_accessible_folder(user, folder_id)
        subfolders = await self.folder_repo.list_by_owner(folder.owner_id, parent_id=folder.id)
        document_count = await self.folder_repo.count_documents_in_folder(folder.id)
        return FolderContentsResponse(
            folder=FolderResponse.model_validate(folder),
            subfolders=[FolderResponse.model_validate(item) for item in subfolders],
            document_count=document_count,
        )

    async def update_folder(self, user: User, folder_id: UUID, data: FolderUpdate) -> FolderResponse:
        folder = await self._get_accessible_folder(user, folder_id)

        if data.parent_id is not None:
            if data.parent_id == folder.id:
                raise ValidationError("A folder cannot be its own parent")
            if data.parent_id:
                parent = await self.folder_repo.get_by_id(data.parent_id)
                if not parent:
                    raise NotFoundError("Parent folder")
                require_folder_access(user, parent)
                if await self._is_descendant(folder.id, data.parent_id):
                    raise ValidationError("Cannot move folder into its own descendant")

        new_name = data.name.strip() if data.name else folder.name
        new_parent = data.parent_id if data.parent_id is not None else folder.parent_id
        if new_name != folder.name or new_parent != folder.parent_id:
            existing = await self.folder_repo.find_by_name(folder.owner_id, new_name, new_parent)
            if existing and existing.id != folder.id:
                raise ConflictError("A folder with this name already exists in the target location")

        if data.name is not None:
            folder.name = data.name.strip()
        if data.description is not None:
            folder.description = data.description
        if data.parent_id is not None:
            folder.parent_id = data.parent_id

        updated = await self.folder_repo.update(folder)
        return FolderResponse.model_validate(updated)

    async def delete_folder(self, user: User, folder_id: UUID) -> None:
        folder = await self._get_accessible_folder(user, folder_id)
        subfolders = await self.folder_repo.list_by_owner(folder.owner_id, parent_id=folder.id)
        if subfolders:
            raise ValidationError("Folder is not empty. Delete or move subfolders first.")
        document_count = await self.folder_repo.count_documents_in_folder(folder.id)
        if document_count > 0:
            raise ValidationError("Folder contains documents. Move or delete them first.")
        await self.folder_repo.soft_delete(folder)

    async def _get_accessible_folder(self, user: User, folder_id: UUID) -> Folder:
        folder = await self.folder_repo.get_by_id(folder_id)
        if not folder:
            raise NotFoundError("Folder")
        require_folder_access(user, folder)
        return folder

    async def _is_descendant(self, folder_id: UUID, potential_descendant_id: UUID) -> bool:
        current = await self.folder_repo.get_by_id(potential_descendant_id)
        while current and current.parent_id:
            if current.parent_id == folder_id:
                return True
            current = await self.folder_repo.get_by_id(current.parent_id)
        return False

    async def validate_folder_for_user(self, user: User, folder_id: UUID | None) -> None:
        if folder_id is None:
            return
        await self._get_accessible_folder(user, folder_id)
