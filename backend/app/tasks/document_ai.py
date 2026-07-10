import asyncio
from uuid import UUID

from app.celery_app.worker import celery_app


@celery_app.task(name="process_document_ai", bind=True, max_retries=2)
def process_document_ai_task(self, document_id: str) -> dict:
    async def _run() -> dict:
        from app.db.session import AsyncSessionLocal
        from app.services.ai import AIService

        async with AsyncSessionLocal() as session:
            try:
                await AIService(session).process_document(UUID(document_id))
                await session.commit()
                return {"status": "completed", "document_id": document_id}
            except Exception as exc:
                await session.rollback()
                raise exc

    try:
        return asyncio.run(_run())
    except Exception as exc:
        raise self.retry(exc=exc, countdown=30) from exc
