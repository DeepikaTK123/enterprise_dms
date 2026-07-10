import asyncio
from pathlib import Path
from urllib.parse import quote

from app.core.config import get_settings
from app.storage.base import StorageBackend, StoredObject


class LocalStorageBackend(StorageBackend):
    def __init__(self, base_path: str | None = None) -> None:
        settings = get_settings()
        self.base_path = Path(base_path or settings.local_storage_path)
        self.base_path.mkdir(parents=True, exist_ok=True)

    def _resolve(self, key: str) -> Path:
        return self.base_path / key

    async def upload(self, key: str, data: bytes, mime_type: str) -> StoredObject:
        path = self._resolve(key)

        def _write() -> None:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)

        await asyncio.to_thread(_write)
        return StoredObject(key=key, size_bytes=len(data), mime_type=mime_type)

    async def download(self, key: str) -> bytes:
        path = self._resolve(key)
        if not path.exists():
            raise FileNotFoundError(f"Object not found: {key}")
        return await asyncio.to_thread(path.read_bytes)

    async def delete(self, key: str) -> None:
        path = self._resolve(key)
        if path.exists():
            await asyncio.to_thread(path.unlink)

    async def generate_presigned_url(
        self,
        key: str,
        *,
        expires_in: int = 300,
        response_content_disposition: str | None = None,
        response_content_type: str | None = None,
    ) -> str:
        _ = expires_in, response_content_disposition, response_content_type
        return f"file://{quote(str(self._resolve(key)))}"

    async def exists(self, key: str) -> bool:
        return await asyncio.to_thread(self._resolve(key).exists)
