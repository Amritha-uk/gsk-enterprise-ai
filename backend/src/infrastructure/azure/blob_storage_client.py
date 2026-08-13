from datetime import datetime, timedelta, timezone
from typing import AsyncIterator

from azure.storage.blob import generate_blob_sas
from azure.storage.blob.aio import BlobServiceClient

from application.interfaces.blob_storage import BlobStorageClient as BlobStorageClientPort
from infrastructure.azure.credential import get_credential


class AzureBlobStorageClient(BlobStorageClientPort):
    def __init__(self, account_url: str, client_id: str | None) -> None:
        self._credential = get_credential(client_id)
        self._service_client = BlobServiceClient(account_url=account_url, credential=self._credential)
        self._account_url = account_url

    async def upload(self, container: str, blob_name: str, data: bytes, content_type: str) -> str:
        container_client = self._service_client.get_container_client(container)
        blob_client = container_client.get_blob_client(blob_name)
        await blob_client.upload_blob(
            data,
            overwrite=True,
            content_settings={"content_type": content_type},  # type: ignore[arg-type]
        )
        return blob_client.url

    async def download_stream(self, container: str, blob_name: str) -> AsyncIterator[bytes]:
        blob_client = self._service_client.get_container_client(container).get_blob_client(blob_name)
        stream = await blob_client.download_blob()
        async for chunk in stream.chunks():
            yield chunk

    async def generate_read_sas_url(self, container: str, blob_name: str, expiry_minutes: int = 15) -> str:
        # User-delegation SAS: signed with an Entra ID token, not an account key
        # (Zero Trust — no shared-key auth exists on this storage account).
        delegation_key = await self._service_client.get_user_delegation_key(
            key_start_time=datetime.now(timezone.utc),
            key_expiry_time=datetime.now(timezone.utc) + timedelta(minutes=expiry_minutes),
        )
        account_name = self._service_client.account_name
        sas_token = generate_blob_sas(
            account_name=account_name,
            container_name=container,
            blob_name=blob_name,
            user_delegation_key=delegation_key,
            permission="r",
            expiry=datetime.now(timezone.utc) + timedelta(minutes=expiry_minutes),
        )
        return f"{self._account_url}/{container}/{blob_name}?{sas_token}"

    async def close(self) -> None:
        await self._service_client.close()
