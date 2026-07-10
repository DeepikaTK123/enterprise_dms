from abc import ABC, abstractmethod
import hashlib
import json
import math


class EmbeddingProvider(ABC):
    @abstractmethod
    async def embed_text(self, text: str) -> list[float]:
        raise NotImplementedError

    @property
    @abstractmethod
    def dimensions(self) -> int:
        raise NotImplementedError


class MockEmbeddingProvider(EmbeddingProvider):
    """Deterministic embeddings for tests and offline development."""

    def __init__(self, dimensions: int = 1536) -> None:
        self._dimensions = dimensions

    @property
    def dimensions(self) -> int:
        return self._dimensions

    async def embed_text(self, text: str) -> list[float]:
        digest = hashlib.sha256(text.encode()).digest()
        values: list[float] = []
        seed = int.from_bytes(digest[:8], "big")
        for index in range(self._dimensions):
            seed = (seed * 1_103_515_245 + 12_345 + index) & 0xFFFFFFFFFFFFFFFF
            values.append((seed / 0xFFFFFFFFFFFFFFFF) * 2 - 1)
        magnitude = math.sqrt(sum(value * value for value in values)) or 1.0
        return [value / magnitude for value in values]


class OpenAIEmbeddingProvider(EmbeddingProvider):
    def __init__(self, api_key: str, model: str) -> None:
        self.api_key = api_key
        self.model = model
        self._dimensions = 1536

    @property
    def dimensions(self) -> int:
        return self._dimensions

    async def embed_text(self, text: str) -> list[float]:
        import httpx

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                "https://api.openai.com/v1/embeddings",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={"input": text, "model": self.model},
            )
            response.raise_for_status()
            payload = response.json()
            return payload["data"][0]["embedding"]


def embedding_to_json(values: list[float]) -> str:
    return json.dumps(values)


def embedding_from_json(raw: str) -> list[float]:
    return json.loads(raw)
