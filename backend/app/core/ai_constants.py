from enum import StrEnum


class AIProcessingStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class NotificationType(StrEnum):
    INFO = "info"
    SHARE = "share"
    AI_COMPLETE = "ai_complete"
    SYSTEM = "system"
