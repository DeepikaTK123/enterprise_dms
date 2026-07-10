from enum import StrEnum


class SharePermission(StrEnum):
    VIEW = "view"
    DOWNLOAD = "download"
    EDIT = "edit"


class SearchMode(StrEnum):
    KEYWORD = "keyword"
    FULLTEXT = "fulltext"
    SEMANTIC = "semantic"


class AuditAction(StrEnum):
    DOCUMENT_UPLOAD = "document.upload"
    DOCUMENT_UPDATE = "document.update"
    DOCUMENT_DELETE = "document.delete"
    DOCUMENT_RESTORE = "document.restore"
    DOCUMENT_DOWNLOAD = "document.download"
    DOCUMENT_PREVIEW = "document.preview"
    DOCUMENT_VERSION_UPLOAD = "document.version_upload"
    DOCUMENT_SHARE = "document.share"
    DOCUMENT_SHARE_REVOKE = "document.share_revoke"
    FOLDER_CREATE = "folder.create"
    FOLDER_UPDATE = "folder.update"
    FOLDER_DELETE = "folder.delete"
    FAVORITE_ADD = "favorite.add"
    FAVORITE_REMOVE = "favorite.remove"
    DOCUMENT_SEARCH = "document.search"
    USER_LOGIN = "user.login"
    USER_CREATE = "user.create"


class ResourceType(StrEnum):
    DOCUMENT = "document"
    FOLDER = "folder"
    USER = "user"
    SHARE = "share"
    FAVORITE = "favorite"
