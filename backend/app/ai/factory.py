from functools import lru_cache

from app.ai.embeddings import EmbeddingProvider, MockEmbeddingProvider, OpenAIEmbeddingProvider
from app.ai.llm import LLMProvider, MockLLMProvider, OpenAILLMProvider
from app.core.config import get_settings


@lru_cache
def get_embedding_provider() -> EmbeddingProvider:
    settings = get_settings()
    if settings.openai_api_key:
        return OpenAIEmbeddingProvider(settings.openai_api_key, settings.embedding_model)
    return MockEmbeddingProvider()


@lru_cache
def get_llm_provider() -> LLMProvider:
    settings = get_settings()
    if settings.openai_api_key:
        return OpenAILLMProvider(settings.openai_api_key, settings.ai_model)
    return MockLLMProvider()
