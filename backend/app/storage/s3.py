import asyncio
from functools import lru_cache

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError

from app.core.config import get_settings
from app.core.logging import get_logger
from app.storage.base import StorageBackend, StoredObject

logger = get_logger(__name__)


@lru_cache
def _get_s3_client():
    settings = get_settings()
    kwargs: dict = {
        "service_name": "s3",
        "region_name": settings.aws_region,
        "config": Config(signature_version="s3v4"),
    }
    if settings.s3_endpoint_url:
        kwargs["endpoint_url"] = settings.s3_endpoint_url
    if settings.aws_access_key_id and settings.aws_secret_access_key:
        kwargs["aws_access_key_id"] = settings.aws_access_key_id
        kwargs["aws_secret_access_key"] = settings.aws_secret_access_key
    return boto3.client(**kwargs)


class S3StorageBackend(StorageBackend):
    def __init__(self) -> None:
        self.settings = get_settings()
        self.client = _get_s3_client()
        self.bucket = self.settings.s3_bucket_name

    async def _run(self, func, *args, **kwargs):
        return await asyncio.to_thread(func, *args, **kwargs)

    async def ensure_bucket(self) -> None:
        try:
            await self._run(self.client.head_bucket, Bucket=self.bucket)
        except ClientError:
            logger.info("creating_s3_bucket", bucket=self.bucket)
            create_kwargs: dict = {"Bucket": self.bucket}
            if self.settings.aws_region != "us-east-1":
                create_kwargs["CreateBucketConfiguration"] = {
                    "LocationConstraint": self.settings.aws_region
                }
            await self._run(self.client.create_bucket, **create_kwargs)

    async def upload(self, key: str, data: bytes, mime_type: str) -> StoredObject:
        await self._run(
            self.client.put_object,
            Bucket=self.bucket,
            Key=key,
            Body=data,
            ContentType=mime_type,
        )
        return StoredObject(key=key, size_bytes=len(data), mime_type=mime_type)

    async def download(self, key: str) -> bytes:
        response = await self._run(self.client.get_object, Bucket=self.bucket, Key=key)
        return await asyncio.to_thread(response["Body"].read)

    async def delete(self, key: str) -> None:
        await self._run(self.client.delete_object, Bucket=self.bucket, Key=key)

    async def generate_presigned_url(
        self,
        key: str,
        *,
        expires_in: int = 300,
        response_content_disposition: str | None = None,
        response_content_type: str | None = None,
    ) -> str:
        params: dict = {"Bucket": self.bucket, "Key": key}
        if response_content_disposition:
            params["ResponseContentDisposition"] = response_content_disposition
        if response_content_type:
            params["ResponseContentType"] = response_content_type

        return await self._run(
            self.client.generate_presigned_url,
            "get_object",
            Params=params,
            ExpiresIn=expires_in,
        )

    async def exists(self, key: str) -> bool:
        try:
            await self._run(self.client.head_object, Bucket=self.bucket, Key=key)
            return True
        except ClientError:
            return False
