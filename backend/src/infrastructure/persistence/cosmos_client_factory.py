from azure.cosmos.aio import ContainerProxy, CosmosClient

from infrastructure.azure.credential import get_credential


class CosmosClientFactory:
    """Owns a single CosmosClient (AAD-authenticated, no primary keys — the
    account has disableLocalAuth: true) and hands out container proxies."""

    def __init__(self, endpoint: str, database_name: str, client_id: str | None) -> None:
        self._client = CosmosClient(url=endpoint, credential=get_credential(client_id))
        self._database_name = database_name

    def container(self, name: str) -> ContainerProxy:
        return self._client.get_database_client(self._database_name).get_container_client(name)

    async def close(self) -> None:
        await self._client.close()
