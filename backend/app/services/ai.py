import math
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.factory import get_embedding_provider, get_llm_provider
from app.ai.llm import parse_json_response
from app.ai.text_processing import chunk_text, extract_text_for_ocr
from app.core.ai_constants import AIProcessingStatus, NotificationType
from app.core.exceptions import NotFoundError
from app.models.ai import ChatConversation, ChatMessage, DocumentAIResult
from app.models.user import User
from app.repositories.ai import AIRepository
from app.repositories.document import DocumentRepository, DocumentVersionRepository
from app.repositories.notification import NotificationRepository
from app.schemas.ai import (
    AIResultResponse,
    ChatMessageResponse,
    ChatResponse,
    DuplicateDocumentResponse,
    TagResponse,
)
from app.schemas.document import DocumentResponse
from app.services.access import get_accessible_document
from app.storage.factory import get_storage_backend


class AIService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.ai_repo = AIRepository(session)
        self.document_repo = DocumentRepository(session)
        self.version_repo = DocumentVersionRepository(session)
        self.notification_repo = NotificationRepository(session)
        self.storage = get_storage_backend()
        self.llm = get_llm_provider()
        self.embeddings = get_embedding_provider()

    async def get_ai_result(self, user: User, document_id: UUID) -> AIResultResponse:
        await get_accessible_document(self.session, user, document_id)
        ai_result = await self.ai_repo.get_ai_result(document_id)
        tags = await self.ai_repo.get_tags(document_id)
        if not ai_result:
            return AIResultResponse(
                document_id=document_id,
                version_id=None,
                ocr_text=None,
                summary=None,
                classification=None,
                entities=None,
                status=AIProcessingStatus.PENDING,
                error_message=None,
                tags=[TagResponse.model_validate(t) for t in tags],
            )
        response = AIResultResponse.model_validate(ai_result)
        response.tags = [TagResponse.model_validate(t) for t in tags]
        return response

    async def find_duplicates(
        self,
        user: User,
        document_id: UUID,
    ) -> list[DuplicateDocumentResponse]:
        document = await get_accessible_document(self.session, user, document_id)
        if not document.current_version:
            return []
        duplicates = await self.ai_repo.find_duplicates(
            document.current_version.checksum_sha256,
            document.id,
        )
        return [
            DuplicateDocumentResponse(id=d.id, title=d.title, owner_id=d.owner_id)
            for d in duplicates
        ]

    async def process_document(self, document_id: UUID) -> None:
        document = await self.document_repo.get_by_id(document_id)
        if not document or not document.current_version:
            return

        version = document.current_version
        ai_result = await self.ai_repo.get_or_create_ai_result(document_id)
        ai_result.status = AIProcessingStatus.PROCESSING
        ai_result.version_id = version.id
        ai_result.error_message = None
        await self.ai_repo.upsert_ai_result(ai_result)

        try:
            content = await self.storage.download(version.s3_key)
            ocr_text = extract_text_for_ocr(content, version.mime_type)
            if not ocr_text.strip():
                ocr_text = f"{document.title}\n{document.description or ''}"

            classify_raw = await self.llm.complete(
                "Classify the document. Respond JSON: {\"classification\": \"...\", \"confidence\": 0.0}",
                ocr_text[:4000],
            )
            classification = parse_json_response(classify_raw).get("classification", "general")

            summary_raw = await self.llm.complete(
                "Summarize the document. Respond JSON: {\"summary\": \"...\"}",
                ocr_text[:6000],
            )
            summary = parse_json_response(summary_raw).get("summary", "")

            tags_raw = await self.llm.complete(
                "Generate up to 5 tags. Respond JSON: {\"tags\": [\"...\"]}",
                ocr_text[:4000],
            )
            tag_names = parse_json_response(tags_raw).get("tags", [])

            entities_raw = await self.llm.complete(
                "Extract key entities. Respond JSON: {\"entities\": [{\"type\":\"...\",\"value\":\"...\"}]}",
                ocr_text[:4000],
            )
            entities = parse_json_response(entities_raw)

            chunks = chunk_text(ocr_text)
            chunk_records = []
            for index, chunk in enumerate(chunks):
                embedding = await self.embeddings.embed_text(chunk)
                chunk_records.append((index, chunk, embedding))
            await self.ai_repo.replace_chunks(document_id, version.id, chunk_records)
            await self.ai_repo.replace_ai_tags(document_id, tag_names)

            ai_result.ocr_text = ocr_text
            ai_result.summary = summary
            ai_result.classification = classification
            ai_result.entities = entities
            ai_result.status = AIProcessingStatus.COMPLETED
            await self.ai_repo.upsert_ai_result(ai_result)

            await self.notification_repo.create(
                __import__("app.models.ai", fromlist=["Notification"]).Notification(
                    user_id=document.owner_id,
                    title="AI processing complete",
                    message=f"AI analysis finished for '{document.title}'",
                    notification_type=NotificationType.AI_COMPLETE,
                    resource_type="document",
                    resource_id=document.id,
                )
            )
        except Exception as exc:
            ai_result.status = AIProcessingStatus.FAILED
            ai_result.error_message = str(exc)[:500]
            await self.ai_repo.upsert_ai_result(ai_result)
            raise

    async def chat_with_document(
        self,
        user: User,
        document_id: UUID,
        message: str,
    ) -> ChatResponse:
        document = await get_accessible_document(self.session, user, document_id)
        chunks = await self.ai_repo.get_chunks(document_id)
        if not chunks:
            raise NotFoundError("Document has no indexed content. Trigger AI processing first.")

        query_embedding = await self.embeddings.embed_text(message)

        def score_chunk(chunk_embedding: list[float]) -> float:
            dot = sum(a * b for a, b in zip(query_embedding, chunk_embedding, strict=True))
            left = math.sqrt(sum(a * a for a in query_embedding)) or 1
            right = math.sqrt(sum(b * b for b in chunk_embedding)) or 1
            return dot / (left * right)

        ranked = sorted(chunks, key=lambda c: score_chunk(c.embedding), reverse=True)[:5]
        context = "\n\n".join(chunk.content for chunk in ranked)

        conversation = await self.ai_repo.get_conversation(user.id, document_id)
        if not conversation:
            conversation = ChatConversation(
                user_id=user.id,
                document_id=document_id,
                title=document.title,
            )
            await self.ai_repo.create_conversation(conversation)

        await self.ai_repo.add_message(
            ChatMessage(conversation_id=conversation.id, role="user", content=message)
        )

        answer_raw = await self.llm.complete(
            "Answer based only on the provided context. Respond JSON: {\"answer\": \"...\"}",
            f"Context:\n{context}\n\nQuestion: {message}",
        )
        answer = parse_json_response(answer_raw).get("answer", answer_raw)
        await self.ai_repo.add_message(
            ChatMessage(conversation_id=conversation.id, role="assistant", content=answer)
        )

        messages = await self.ai_repo.list_messages(conversation.id)
        return ChatResponse(
            answer=answer,
            messages=[ChatMessageResponse.model_validate(m) for m in messages],
        )
