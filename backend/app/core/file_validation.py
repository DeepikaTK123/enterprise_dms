import mimetypes
from dataclasses import dataclass

from fastapi import UploadFile

from app.core.config import get_settings
from app.core.exceptions import ValidationError

ALLOWED_MIME_TYPES = frozenset(
    {
        "application/pdf",
        "application/msword",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/vnd.ms-excel",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/vnd.ms-powerpoint",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        "text/plain",
        "text/csv",
        "image/jpeg",
        "image/png",
        "image/gif",
        "image/webp",
        "image/tiff",
    }
)

ALLOWED_EXTENSIONS = frozenset(
    {
        ".pdf",
        ".doc",
        ".docx",
        ".xls",
        ".xlsx",
        ".ppt",
        ".pptx",
        ".txt",
        ".csv",
        ".jpg",
        ".jpeg",
        ".png",
        ".gif",
        ".webp",
        ".tiff",
        ".tif",
    }
)

PREVIEWABLE_MIME_TYPES = frozenset(
    {
        "application/pdf",
        "image/jpeg",
        "image/png",
        "image/gif",
        "image/webp",
        "text/plain",
    }
)


@dataclass(frozen=True)
class ValidatedFile:
    filename: str
    mime_type: str
    size_bytes: int
    extension: str


def _resolve_extension(filename: str) -> str:
    if "." not in filename:
        return ""
    return f".{filename.rsplit('.', 1)[-1].lower()}"


def _resolve_mime_type(filename: str, declared: str | None) -> str:
    if declared and declared != "application/octet-stream":
        return declared
    guessed, _ = mimetypes.guess_type(filename)
    return guessed or "application/octet-stream"


async def validate_upload(file: UploadFile) -> ValidatedFile:
    settings = get_settings()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024

    if not file.filename:
        raise ValidationError("Filename is required")

    filename = file.filename.strip()
    extension = _resolve_extension(filename)
    if extension not in ALLOWED_EXTENSIONS:
        raise ValidationError(f"File type '{extension}' is not allowed")

    content = await file.read()
    size_bytes = len(content)
    await file.seek(0)

    if size_bytes == 0:
        raise ValidationError("Empty files are not allowed")

    if size_bytes > max_bytes:
        raise ValidationError(f"File exceeds maximum size of {settings.max_upload_size_mb} MB")

    mime_type = _resolve_mime_type(filename, file.content_type)
    if mime_type not in ALLOWED_MIME_TYPES:
        raise ValidationError(f"MIME type '{mime_type}' is not allowed")

    return ValidatedFile(
        filename=filename,
        mime_type=mime_type,
        size_bytes=size_bytes,
        extension=extension,
    )


def is_previewable(mime_type: str) -> bool:
    return mime_type in PREVIEWABLE_MIME_TYPES
