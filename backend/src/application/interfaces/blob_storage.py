from abc import ABC, abstractmethod
from typing import AsyncIterator


class BlobStorageClient(ABC):
    """Port over Azure Blob Storage — see infrastructure/azure/blob_storage_client.py."""

    @abstractmethod
    async def upload(self, container: str, blob_name: str, data: bytes, content_type: str) -> str:
        """Returns the blob URI."""
        ...

    @abstractmethod
    async def download_stream(self, container: str, blob_name: str) -> AsyncIterator[bytes]: ...

    @abstractmethod
    async def generate_read_sas_url(self, container: str, blob_name: str, expiry_minutes: int = 15) -> str: ...
