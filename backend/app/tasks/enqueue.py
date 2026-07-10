import asyncio
import logging

logger = logging.getLogger(__name__)

_ENQUEUE_TIMEOUT_SECONDS = 2.0


def _dispatch_document_ai_task(document_id: str) -> None:
    from app.tasks.document_ai import process_document_ai_task

    process_document_ai_task.delay(document_id)


async def enqueue_document_ai_processing(document_id: str) -> None:
    """Queue AI processing without blocking the upload response if the broker is down."""
    try:
        await asyncio.wait_for(
            asyncio.to_thread(_dispatch_document_ai_task, document_id),
            timeout=_ENQUEUE_TIMEOUT_SECONDS,
        )
    except Exception:
        logger.debug("Skipped AI task enqueue for document %s", document_id, exc_info=True)
