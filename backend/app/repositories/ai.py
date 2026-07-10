from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.ai import (
    ChatConversation,
    ChatMessage,
    DocumentAIResult,
    DocumentChunk,
    DocumentTag,
    Tag,
)
from app.models.document import Document
from app.models.document_version import DocumentVersion


class AIRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_ai_result(self, document_id: UUID) -> DocumentAIResult | None:
        result = await self.session.execute(
            select(DocumentAIResult).where(DocumentAIResult.document_id == document_id)
        )
        return result.scalar_one_or_none()

    async def upsert_ai_result(self, ai_result: DocumentAIResult) -> DocumentAIResult:
        self.session.add(ai_result)
        await self.session.flush()
        await self.session.refresh(ai_result)
        return ai_result

    async def get_or_create_ai_result(self, document_id: UUID) -> DocumentAIResult:
        existing = await self.get_ai_result(document_id)
        if existing:
            return existing
        ai_result = DocumentAIResult(document_id=document_id)
        return await self.upsert_ai_result(ai_result)

    async def get_tags(self, document_id: UUID) -> list[Tag]:
        result = await self.session.execute(
            select(Tag)
            .join(DocumentTag, DocumentTag.tag_id == Tag.id)
            .where(DocumentTag.document_id == document_id)
        )
        return list(result.scalars().all())

    async def add_tag(self, document_id: UUID, tag_name: str, *, is_ai: bool = False) -> Tag:
        tag_result = await self.session.execute(select(Tag).where(Tag.name == tag_name.lower()))
        tag = tag_result.scalar_one_or_none()
        if not tag:
            tag = Tag(name=tag_name.lower(), is_ai_generated=is_ai)
            self.session.add(tag)
            await self.session.flush()

        link = await self.session.execute(
            select(DocumentTag).where(
                DocumentTag.document_id == document_id,
                DocumentTag.tag_id == tag.id,
            )
        )
        if not link.scalar_one_or_none():
            self.session.add(
                DocumentTag(document_id=document_id, tag_id=tag.id, is_ai_generated=is_ai)
            )
            await self.session.flush()
        return tag

    async def replace_ai_tags(self, document_id: UUID, tag_names: list[str]) -> list[Tag]:
        await self.session.execute(
            delete(DocumentTag).where(
                DocumentTag.document_id == document_id,
                DocumentTag.is_ai_generated.is_(True),
            )
        )
        tags = []
        for name in tag_names:
            tags.append(await self.add_tag(document_id, name, is_ai=True))
        return tags

    async def replace_chunks(
        self,
        document_id: UUID,
        version_id: UUID,
        chunks: list[tuple[int, str, list[float]]],
    ) -> None:
        await self.session.execute(
            delete(DocumentChunk).where(
                DocumentChunk.document_id == document_id,
                DocumentChunk.version_id == version_id,
            )
        )
        for index, content, embedding in chunks:
            self.session.add(
                DocumentChunk(
                    document_id=document_id,
                    version_id=version_id,
                    chunk_index=index,
                    content=content,
                    embedding=embedding,
                )
            )
        await self.session.flush()

    async def get_chunks(self, document_id: UUID) -> list[DocumentChunk]:
        result = await self.session.execute(
            select(DocumentChunk)
            .where(DocumentChunk.document_id == document_id)
            .order_by(DocumentChunk.chunk_index)
        )
        return list(result.scalars().all())

    async def find_duplicates(self, checksum: str, exclude_id: UUID) -> list[Document]:
        result = await self.session.execute(
            select(Document)
            .join(DocumentVersion, Document.current_version_id == DocumentVersion.id)
            .options(joinedload(Document.current_version))
            .where(
                DocumentVersion.checksum_sha256 == checksum,
                Document.id != exclude_id,
                Document.deleted_at.is_(None),
            )
        )
        return list(result.unique().scalars().all())

    async def get_conversation(
        self,
        user_id: UUID,
        document_id: UUID,
    ) -> ChatConversation | None:
        result = await self.session.execute(
            select(ChatConversation)
            .options(joinedload(ChatConversation.messages))
            .where(
                ChatConversation.user_id == user_id,
                ChatConversation.document_id == document_id,
            )
        )
        return result.unique().scalar_one_or_none()

    async def create_conversation(self, conversation: ChatConversation) -> ChatConversation:
        self.session.add(conversation)
        await self.session.flush()
        return conversation

    async def add_message(self, message: ChatMessage) -> ChatMessage:
        self.session.add(message)
        await self.session.flush()
        return message

    async def list_messages(self, conversation_id: UUID) -> list[ChatMessage]:
        result = await self.session.execute(
            select(ChatMessage)
            .where(ChatMessage.conversation_id == conversation_id)
            .order_by(ChatMessage.created_at)
        )
        return list(result.scalars().all())
