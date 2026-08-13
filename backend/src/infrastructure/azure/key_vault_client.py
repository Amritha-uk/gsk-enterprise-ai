from azure.keyvault.secrets.aio import SecretClient

from infrastructure.azure.credential import get_credential


class KeyVaultClient:
    def __init__(self, vault_uri: str, client_id: str | None) -> None:
        self._client = SecretClient(vault_url=vault_uri, credential=get_credential(client_id))

    async def get_secret(self, name: str) -> str:
        secret = await self._client.get_secret(name)
        if secret.value is None:
            raise ValueError(f"Secret '{name}' has no value")
        return secret.value

    async def close(self) -> None:
        await self._client.close()
