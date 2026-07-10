from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class TagResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    is_ai_generated: bool


class AIResultResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    document_id: UUID
    version_id: UUID | None
    ocr_text: str | None
    summary: str | None
    classification: str | None
    entities: dict | None
    status: str
    error_message: str | None
    tags: list[TagResponse] = []


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class ChatMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    role: str
    content: str


class ChatResponse(BaseModel):
    answer: str
    messages: list[ChatMessageResponse]


class DuplicateDocumentResponse(BaseModel):
    id: UUID
    title: str
    owner_id: UUID


class ProcessAIResponse(BaseModel):
    message: str
    task_id: str | None = None
