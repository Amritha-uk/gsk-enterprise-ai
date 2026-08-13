from azure.storage.blob.aio import BlobServiceClient

from infrastructure.credential import get_credential


class BlobClient:
    def __init__(self, account_url: str, client_id: str) -> None:
        self._service_client = BlobServiceClient(account_url=account_url, credential=get_credential(client_id))

    async def upload(self, container: str, blob_name: str, data: bytes, content_type: str) -> str:
        blob_client = self._service_client.get_container_client(container).get_blob_client(blob_name)
        await blob_client.upload_blob(
            data, overwrite=True, content_settings={"content_type": content_type}  # type: ignore[arg-type]
        )
        return blob_client.url

    async def download(self, container: str, blob_name: str) -> bytes:
        blob_client = self._service_client.get_container_client(container).get_blob_client(blob_name)
        stream = await blob_client.download_blob()
        return await stream.readall()

    async def close(self) -> None:
        await self._service_client.close()
