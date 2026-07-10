from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class StoredObject:
    key: str
    size_bytes: int
    mime_type: str


class StorageBackend(ABC):
    @abstractmethod
    async def upload(self, key: str, data: bytes, mime_type: str) -> StoredObject:
        raise NotImplementedError

    @abstractmethod
    async def download(self, key: str) -> bytes:
        raise NotImplementedError

    @abstractmethod
    async def delete(self, key: str) -> None:
        raise NotImplementedError

    @abstractmethod
    async def generate_presigned_url(
        self,
        key: str,
        *,
        expires_in: int = 300,
        response_content_disposition: str | None = None,
        response_content_type: str | None = None,
    ) -> str:
        raise NotImplementedError

    @abstractmethod
    async def exists(self, key: str) -> bool:
        raise NotImplementedError
