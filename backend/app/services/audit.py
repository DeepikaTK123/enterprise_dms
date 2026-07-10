from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.core.phase3_constants import AuditAction, ResourceType
from app.models.audit_log import AuditLog
from app.models.user import User
from app.repositories.audit_log import AuditLogRepository
from app.schemas.audit_log import AuditLogListResponse, AuditLogResponse

logger = get_logger(__name__)


class AuditService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.audit_repo = AuditLogRepository(session)

    async def log(
        self,
        *,
        action: AuditAction | str,
        resource_type: ResourceType | str,
        resource_id: UUID | None = None,
        user: User | None = None,
        user_id: UUID | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
        metadata: dict | None = None,
    ) -> None:
        try:
            audit_log = AuditLog(
                user_id=user.id if user else user_id,
                action=str(action),
                resource_type=str(resource_type),
                resource_id=resource_id,
                ip_address=ip_address,
                user_agent=user_agent,
                metadata_json=metadata,
            )
            await self.audit_repo.create(audit_log)
        except Exception:
            logger.exception("audit_log_failed", action=str(action), resource_type=str(resource_type))

    async def list_logs(
        self,
        *,
        user_id: UUID | None = None,
        action: str | None = None,
        resource_type: str | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> AuditLogListResponse:
        logs, total = await self.audit_repo.list_logs(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            page=page,
            page_size=page_size,
        )
        return AuditLogListResponse(
            items=[AuditLogResponse.model_validate(log) for log in logs],
            total=total,
            page=page,
            page_size=page_size,
        )
