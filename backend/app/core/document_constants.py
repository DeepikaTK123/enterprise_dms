from enum import StrEnum


class DocumentStatus(StrEnum):
    ACTIVE = "active"
    PROCESSING = "processing"
    ARCHIVED = "archived"
