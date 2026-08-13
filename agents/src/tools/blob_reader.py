from azure.storage.blob.aio import BlobServiceClient

from infrastructure.credential import get_credential


class BlobReader:
    def __init__(self, account_url: str, client_id: str | None) -> None:
        self._client = BlobServiceClient(account_url=account_url, credential=get_credential(client_id))

    async def read_blob_uri(self, blob_uri: str) -> bytes:
        # blob_uri is the full https://<account>.blob.core.windows.net/<container>/<name> URL
        # returned by the backend's AzureBlobStorageClient.upload(); parse container/name out of it.
        parts = blob_uri.split("/", 4)
        container_name, blob_name = parts[3], parts[4]
        blob_client = self._client.get_container_client(container_name).get_blob_client(blob_name)
        stream = await blob_client.download_blob()
        return await stream.readall()

    async def close(self) -> None:
        await self._client.close()
